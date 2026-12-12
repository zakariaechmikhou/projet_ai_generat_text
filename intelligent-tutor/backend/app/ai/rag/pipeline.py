"""Pipeline RAG complet : question → recherche → contexte → LLM → réponse sourcée.

Étapes (cf. diagramme de séquence de la phase 1) :
1. embedding de la question (input_type="query") ;
2. recherche dans Qdrant, filtrée par matière / chapitre si demandé ;
3. décision : le meilleur passage dépasse-t-il le seuil de pertinence ?
   - oui → contexte numéroté [1]..[n] + prompt « réponds uniquement à partir du contexte » ;
   - non → prompt « hors cours » : le tuteur le signale explicitement ;
4. génération par le LLM ;
5. contrôle des citations : un numéro [n] qui n'existe pas dans le contexte est retiré
   (garde-fou contre les sources inventées) ;
6. réponse + sources réellement citées + mesures (temps, tokens).
"""

import re
import time
from typing import Literal

from pydantic import BaseModel, Field

from app.ai.llm.base import ChatMessage, LLMProvider
from app.ai.rag.embeddings import EmbeddingProvider
from app.ai.rag.prompts import (
    DOMAIN_LINE_RE,
    OFF_DOMAIN_MESSAGE,
    OUT_OF_SCOPE_PREFIX,
    PROMPT_VERSION,
    build_grounded_messages,
    build_out_of_scope_messages,
    build_small_talk_messages,
)
from app.ai.rag.vector_store import QdrantVectorStore, SearchResult
from app.core.config import get_settings

# [1] ou [1, 3] ou [1,2,3]
CITATION_RE = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
# Blocs ```…``` et code en ligne `…` : jamais modifiés (`[1, 2, 3]` ou `notes[0]` sont du code).
CODE_RE = re.compile(r"(```.*?```|`[^`\n]*`)", re.DOTALL)

MAX_HISTORY_MESSAGES = 6  # 3 derniers échanges


class SourceRef(BaseModel):
    number: int  # numéro [n] utilisé dans la réponse
    chunk_id: str
    subject: str
    chapter: str
    chapter_title: str
    section: str
    source_path: str
    score: float


class RAGAnswer(BaseModel):
    answer: str
    grounded: bool  # True : réponse fondée sur les cours ; False : question hors cours
    # grounded : réponse tirée des cours ; out_of_scope : question hors cours (avertissement) ;
    # small_talk : salutation / remerciement / bavardage (intention OTHER sans passage pertinent)
    mode: Literal["grounded", "out_of_scope", "small_talk"] = "grounded"
    off_domain: bool = False  # hors cours ET hors informatique (classé par le LLM) → refus imposé par le code
    sources: list[SourceRef] = Field(default_factory=list)  # passages effectivement cités
    context: list[SourceRef] = Field(default_factory=list)  # passages fournis au LLM
    citations_missing: bool = False  # réponse fondée mais sans aucune citation
    invalid_citations: list[int] = Field(default_factory=list)  # numéros inventés, retirés
    best_score: float | None = None
    model: str
    prompt_version: str = PROMPT_VERSION
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    timings: dict[str, float] = Field(default_factory=dict)


def _ref(number: int, r: SearchResult) -> SourceRef:
    c = r.chunk
    return SourceRef(number=number, chunk_id=c.id, subject=c.subject, chapter=c.chapter,
                     chapter_title=c.chapter_title, section=c.section,
                     source_path=c.source_path, score=round(r.score, 4))


def check_citations(answer: str, n_context: int) -> tuple[str, list[int], list[int]]:
    """Renvoie (réponse nettoyée, numéros valides cités, numéros invalides retirés).

    Seul le texte rédigé est analysé : les blocs de code et le code en ligne sont
    laissés intacts, car `[1, 2, 3]` ou `liste[0]` n'y sont pas des citations.
    """
    valid: list[int] = []
    invalid: list[int] = []

    def replace(match: re.Match) -> str:
        numbers = [int(x) for x in match.group(1).split(",")]
        kept = [n for n in numbers if 1 <= n <= n_context]
        invalid.extend(n for n in numbers if n not in kept)
        valid.extend(n for n in kept if n not in valid)
        return "".join(f"[{n}]" for n in kept)

    parts = CODE_RE.split(answer)  # indices pairs = texte, impairs = code
    for i in range(0, len(parts), 2):
        prose = CITATION_RE.sub(replace, parts[i])
        parts[i] = re.sub(r"[ \t]+([.,;:!?])", r"\1", prose)  # espace laissé avant la ponctuation
    return "".join(parts), sorted(valid), sorted(set(invalid))


class RAGPipeline:
    def __init__(self, store: QdrantVectorStore, embedder: EmbeddingProvider, llm: LLMProvider,
                 top_k: int | None = None, min_score: float | None = None,
                 context_min_score: float | None = None) -> None:
        s = get_settings()
        self.store, self.embedder, self.llm = store, embedder, llm
        self.top_k = top_k or s.rag_top_k
        self.min_score = min_score if min_score is not None else s.rag_min_score
        self.context_min_score = context_min_score if context_min_score is not None else s.rag_context_min_score

    def retrieve(self, question: str, subject: str | None = None,
                 chapter: str | None = None) -> tuple[list[SearchResult], dict[str, float]]:
        t0 = time.perf_counter()
        vector = self.embedder.embed_query(question)
        t1 = time.perf_counter()
        results = self.store.search(vector, top_k=self.top_k, subject=subject, chapter=chapter,
                                    score_threshold=self.context_min_score)
        t2 = time.perf_counter()
        return results, {"embedding_s": round(t1 - t0, 3), "search_s": round(t2 - t1, 3)}

    def answer(self, question: str, subject: str | None = None, chapter: str | None = None,
               level: str | None = None, history: list[ChatMessage] | None = None,
               intent: str | None = None, intent_method: str | None = None) -> RAGAnswer:
        t_start = time.perf_counter()
        question = question.strip()
        history = (history or [])[-MAX_HISTORY_MESSAGES:]

        results, timings = self.retrieve(question, subject, chapter)
        best = results[0].score if results else None
        grounded = best is not None and best >= self.min_score

        # Conversation seulement si OTHER vient des RÈGLES (salutations, remerciements : précises).
        # OTHER deviné par le ML (« capitale de l'Australie ») → hors cours avec avertissement forcé :
        # mesuré en phase 16, le LLM répondait sur le fond (et faux) malgré la consigne du prompt.
        small_talk = intent == "OTHER" and intent_method != "ml"
        mode = "grounded" if grounded else ("small_talk" if small_talk else "out_of_scope")
        if grounded:
            messages = build_grounded_messages(question, results, level, history)
        elif mode == "small_talk":
            results = []
            messages = build_small_talk_messages(question, history)
        else:
            results = []
            messages = build_out_of_scope_messages(question, history)

        response = self.llm.generate(messages)
        timings["llm_s"] = response.latency_s

        context = [_ref(i, r) for i, r in enumerate(results, start=1)]
        off_domain = False
        if grounded:
            text, cited, invalid = check_citations(response.content, len(results))
            sources = [ref for ref in context if ref.number in cited]
            missing = not cited
        else:
            # Hors cours : aucune citation autorisée, et l'avertissement doit être présent.
            text, _, invalid = check_citations(response.content, 0)
            if mode == "out_of_scope":
                domain = DOMAIN_LINE_RE.match(text)
                if domain:
                    text = text[domain.end():].lstrip()
                    off_domain = domain.group(1).lower() == "autre"
                if off_domain:  # le code remplace TOUTE la réponse : aucune information hors domaine
                    text = f"{OUT_OF_SCOPE_PREFIX}\n\n{OFF_DOMAIN_MESSAGE}"
            if mode == "out_of_scope" and not text.startswith(OUT_OF_SCOPE_PREFIX):
                text = f"{OUT_OF_SCOPE_PREFIX}\n\n{text}"
            sources, missing = [], False

        timings["total_s"] = round(time.perf_counter() - t_start, 3)
        return RAGAnswer(
            answer=text,
            grounded=grounded,
            mode=mode,
            off_domain=off_domain,
            sources=sources,
            context=context,
            citations_missing=missing,
            invalid_citations=invalid,
            best_score=round(best, 4) if best is not None else None,
            model=response.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            timings=timings,
        )
