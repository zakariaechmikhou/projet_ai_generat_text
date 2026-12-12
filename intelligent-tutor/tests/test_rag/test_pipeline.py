"""Tests du pipeline RAG avec faux LLM, faux embeddings et Qdrant en mémoire (aucun réseau)."""

import pytest

from app.ai.llm.base import ChatMessage, LLMProvider, LLMResponse
from app.ai.rag.chunker import Chunk
from app.ai.rag.pipeline import RAGPipeline, check_citations
from app.ai.rag.prompts import OFF_DOMAIN_MESSAGE, OUT_OF_SCOPE_PREFIX
from tests.test_rag.fakes import FakeEmbeddingProvider, memory_store


class FakeLLM(LLMProvider):
    """Renvoie une réponse fixée et mémorise les messages reçus."""

    model_name = "fake-llm"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.calls: list[list[ChatMessage]] = []

    def generate(self, messages, temperature=0.2, max_tokens=800) -> LLMResponse:
        self.calls.append(messages)
        return LLMResponse(content=self.reply, model=self.model_name, prompt_tokens=10,
                           completion_tokens=5, latency_s=0.01)


CHUNKS = [
    ("dropout", "deep-learning", "regularisation", "Le dropout désactive aléatoirement des neurones pendant l'entraînement"),
    ("listes", "python", "types-structures", "Une liste python est une séquence modifiable"),
    ("tuples", "python", "types-structures", "Un tuple python est une séquence non modifiable"),
]


@pytest.fixture
def store():
    s, emb = memory_store(), FakeEmbeddingProvider()
    s.ensure_collection()
    chunks = [
        Chunk(id=f"00000000-0000-0000-0000-{i:012d}", text=f"Titre > {section}\n\n{text}", subject=subj,
              chapter=chap, chapter_title="Titre", section=section, chunk_index=i, part=1,
              source_path=f"{subj}/{chap}.md", content_hash="h")
        for i, (section, subj, chap, text) in enumerate(CHUNKS)
    ]
    s.upsert_chunks(chunks, emb.embed_passages([c.text for c in chunks]))
    return s


def pipeline(store, reply: str, min_score: float = 0.3) -> tuple[RAGPipeline, FakeLLM]:
    llm = FakeLLM(reply)
    return RAGPipeline(store, FakeEmbeddingProvider(), llm, top_k=3, min_score=min_score,
                       context_min_score=0.1), llm


def test_grounded_answer_returns_cited_sources(store):
    rag, llm = pipeline(store, "Le dropout désactive des neurones [1].")
    result = rag.answer("Que fait le dropout pendant l'entraînement ?")
    assert result.grounded is True
    assert [s.section for s in result.sources] == ["dropout"]
    assert result.sources[0].number == 1
    user_prompt = llm.calls[0][-1].content
    assert "<contexte>" in user_prompt and "[1] Source : Titre > dropout" in user_prompt


def test_invented_citation_is_removed(store):
    rag, _ = pipeline(store, "Le dropout désactive des neurones [1][7].")
    result = rag.answer("Que fait le dropout pendant l'entraînement ?")
    assert "[7]" not in result.answer and "[1]" in result.answer
    assert result.invalid_citations == [7]


def test_out_of_scope_question_is_flagged_and_has_no_sources(store):
    rag, llm = pipeline(store, "Je suis dédié à l'informatique.")
    result = rag.answer("Quelle est la recette du couscous marocain ?")
    assert result.grounded is False
    assert result.answer.startswith(OUT_OF_SCOPE_PREFIX)        # avertissement ajouté si absent
    assert result.sources == [] and result.context == []
    assert "<contexte>" not in llm.calls[0][-1].content


def test_out_of_scope_answer_cannot_cite_sources(store):
    rag, _ = pipeline(store, f"{OUT_OF_SCOPE_PREFIX} Voir [1].")
    result = rag.answer("recette du couscous marocain")
    assert "[1]" not in result.answer and result.invalid_citations == [1]


def test_subject_filter_restricts_context(store):
    rag, _ = pipeline(store, "Réponse [1].")
    result = rag.answer("séquence modifiable ou non modifiable", subject="python")
    assert result.context and {s.subject for s in result.context} == {"python"}


def test_level_and_history_are_passed_to_llm(store):
    rag, llm = pipeline(store, "Réponse [1].")
    history = [ChatMessage(role="user", content="Bonjour"), ChatMessage(role="assistant", content="Salut")]
    rag.answer("Que fait le dropout pendant l'entraînement ?", level="debutant", history=history)
    messages = llm.calls[0]
    assert "débutant" in messages[0].content
    assert [m.content for m in messages[1:3]] == ["Bonjour", "Salut"]


def test_missing_citations_are_flagged(store):
    rag, _ = pipeline(store, "Le dropout désactive des neurones.")
    result = rag.answer("Que fait le dropout pendant l'entraînement ?")
    assert result.grounded and result.citations_missing and result.sources == []


# ----- Contrôle des citations : régression du bug du 2026-12-11 -----

def test_code_is_never_modified_by_citation_check():
    answer = (
        "Une liste est modifiable [1].\n"
        "```python\nnotes = [12, 15, 9]\nliste = [1, 2, 3]\npoint[0] = 1\n```\n"
        "En ligne : `ma_liste = [1, 2]` et `t[0]` restent intacts [2]."
    )
    cleaned, valid, invalid = check_citations(answer, n_context=2)
    assert "notes = [12, 15, 9]" in cleaned
    assert "liste = [1, 2, 3]" in cleaned
    assert "point[0] = 1" in cleaned
    assert "`ma_liste = [1, 2]`" in cleaned and "`t[0]`" in cleaned
    assert valid == [1, 2] and invalid == []


def test_grouped_citations_are_split_and_filtered():
    cleaned, valid, invalid = check_citations("Voir [1, 3, 9].", n_context=3)
    assert cleaned == "Voir [1][3]."
    assert valid == [1, 3] and invalid == [9]


# ----- Phase 14 : mode « conversation » piloté par l'intention -----

def test_small_talk_has_no_warning_and_no_sources(store):
    rag, llm = pipeline(store, "Salut ! Pose-moi une question de cours quand tu veux.")
    result = rag.answer("bonjour", intent="OTHER")
    assert result.mode == "small_talk" and not result.grounded
    assert not result.answer.startswith(OUT_OF_SCOPE_PREFIX) and result.sources == []
    assert "pas une question de cours" in llm.calls[0][0].content


def test_off_topic_other_guessed_by_ml_keeps_warning(store):
    # OTHER deviné par le ML (pas une salutation reconnue) → avertissement hors cours, pas de bavardage
    rag, _ = pipeline(store, "Je suis dédié à l'informatique.")
    result = rag.answer("recette du couscous marocain", intent="OTHER", intent_method="ml")
    assert result.mode == "out_of_scope" and result.answer.startswith(OUT_OF_SCOPE_PREFIX)


def test_off_topic_without_intent_keeps_warning(store):
    rag, _ = pipeline(store, "Je suis dédié à l'informatique.")
    result = rag.answer("recette du couscous marocain")
    assert result.mode == "out_of_scope" and result.answer.startswith(OUT_OF_SCOPE_PREFIX)


# ----- Phase 16 : hors cours ET hors informatique → refus imposé par le code -----

def test_off_domain_answer_is_replaced_by_code(store):
    # le LLM classe « autre » mais répond quand même sur le fond : le code remplace toute la réponse
    rag, _ = pipeline(store, f"DOMAINE: autre\n{OUT_OF_SCOPE_PREFIX}\n\nLa capitale est Canberra.")
    result = rag.answer("recette du couscous marocain")
    assert result.mode == "out_of_scope" and result.off_domain
    assert result.answer == f"{OUT_OF_SCOPE_PREFIX}\n\n{OFF_DOMAIN_MESSAGE}" and "Canberra" not in result.answer


def test_computing_question_out_of_course_keeps_general_answer(store):
    rag, _ = pipeline(store, f"DOMAINE: informatique\n{OUT_OF_SCOPE_PREFIX}\n\nUn git rebase réécrit l'historique.")
    result = rag.answer("recette du couscous marocain")
    assert not result.off_domain and "DOMAINE" not in result.answer
    assert result.answer.startswith(OUT_OF_SCOPE_PREFIX) and "git rebase" in result.answer
