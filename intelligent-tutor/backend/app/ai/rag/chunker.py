"""Découpage des cours en chunks (passages) pour le RAG.

Stratégie « structure d'abord » :
1. un chunk par section `##` (les cours sont rédigés pour que chaque section soit autonome) ;
2. une section trop longue est redécoupée par paragraphes, sans jamais couper un bloc de code,
   avec un paragraphe de chevauchement pour ne pas perdre le fil ;
3. chaque chunk reçoit un en-tête de contexte « Matière > Chapitre > Section » : un passage
   isolé (« Elle vaut 1 si… ») devient ainsi compréhensible et mieux retrouvé par la recherche.
"""

import re
import uuid

from pydantic import BaseModel

from app.ai.rag.loader import CourseDocument

# ~1 token ≈ 4 caractères en français : 1800 caractères ≈ 450 tokens.
DEFAULT_MAX_CHARS = 1800
# Chevauchement : on répète le dernier paragraphe du chunk précédent s'il est court.
MAX_OVERLAP_CHARS = 400

# Espace de noms fixe pour des identifiants de chunks déterministes (uuid5).
CHUNK_NAMESPACE = uuid.UUID("6f1c2b8e-3d4a-4f5b-9c7d-2e8a1b0c4d5e")

SECTION_RE = re.compile(r"^## +(.+?)\s*$", re.MULTILINE)


class Chunk(BaseModel):
    """Un passage prêt à être vectorisé puis stocké dans Qdrant."""

    id: str  # uuid5 déterministe : même document + même position → même id
    text: str  # texte vectorisé, avec l'en-tête de contexte
    subject: str
    chapter: str
    chapter_title: str
    section: str
    chunk_index: int  # position du chunk dans le document (0, 1, 2…)
    part: int  # numéro de la partie si la section a été redécoupée (1 si entière)
    source_path: str  # ex. "python/01-introduction-python.md"
    content_hash: str  # empreinte du document d'origine

    @property
    def approx_tokens(self) -> int:
        return len(self.text) // 4


def _split_sections(body: str) -> list[tuple[str, str]]:
    """Renvoie [(titre de section, contenu)], en ignorant ce qui précède le premier `##`."""
    matches = list(SECTION_RE.finditer(body))
    sections = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        content = body[m.end() : end].strip()
        if content:
            sections.append((m.group(1).strip(), content))
    return sections


def _split_blocks(text: str) -> list[str]:
    """Découpe en paragraphes (séparés par une ligne vide), sans couper les blocs ``` ."""
    blocks: list[str] = []
    current: list[str] = []
    in_code = False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        if not line.strip() and not in_code:
            if current:
                blocks.append("\n".join(current).strip())
                current = []
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current).strip())
    return [b for b in blocks if b]


def _pack_blocks(blocks: list[str], max_chars: int) -> list[str]:
    """Regroupe des paragraphes en parties de taille <= max_chars, avec chevauchement.

    Un paragraphe seul plus long que max_chars (gros bloc de code) forme sa propre partie :
    on préfère une partie un peu longue à un code coupé en deux.
    """
    parts: list[list[str]] = []
    current: list[str] = []
    size = 0
    for block in blocks:
        if current and size + len(block) + 2 > max_chars:
            parts.append(current)
            last = current[-1]
            # chevauchement : on reprend le dernier paragraphe s'il est court
            current = [last] if len(last) <= MAX_OVERLAP_CHARS else []
            size = sum(len(b) + 2 for b in current)
        current.append(block)
        size += len(block) + 2
    if current:
        parts.append(current)
    return ["\n\n".join(p) for p in parts]


def chunk_document(doc: CourseDocument, max_chars: int = DEFAULT_MAX_CHARS) -> list[Chunk]:
    meta = doc.meta
    chunks: list[Chunk] = []
    for section, content in _split_sections(doc.body):
        header = f"{meta.title} > {section}"
        budget = max_chars - len(header) - 2
        parts = [content] if len(content) <= budget else _pack_blocks(_split_blocks(content), budget)
        for part_no, part in enumerate(parts, start=1):
            index = len(chunks)
            chunks.append(
                Chunk(
                    id=str(uuid.uuid5(CHUNK_NAMESPACE, f"{doc.relative_path}#{index}")),
                    text=f"{header}\n\n{part}",
                    subject=meta.subject,
                    chapter=meta.chapter,
                    chapter_title=meta.title,
                    section=section,
                    chunk_index=index,
                    part=part_no,
                    source_path=doc.relative_path,
                    content_hash=doc.content_hash,
                )
            )
    return chunks
