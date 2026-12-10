"""Tests du découpage en chunks (sans réseau ni base de données)."""

from pathlib import Path

from app.ai.rag.chunker import _split_blocks, chunk_document
from app.ai.rag.loader import load_all_documents, load_document

HEADER = """---
subject: python
chapter: introduction-python
title: Introduction et syntaxe de base
level: debutant
concepts:
  - name: Variables
authoring: assiste-ia
reviewed: false
---

# Titre principal (ignoré)

Introduction avant la première section (ignorée).
"""


def make_doc(tmp_path: Path, body: str):
    p = tmp_path / "doc.md"
    p.write_text(HEADER + body, encoding="utf-8")
    return load_document(p)


def test_one_chunk_per_short_section(tmp_path: Path):
    doc = make_doc(tmp_path, "\n## Variables\nTexte A.\n\n## Boucles\nTexte B.\n")
    chunks = chunk_document(doc)
    assert [c.section for c in chunks] == ["Variables", "Boucles"]
    assert [c.chunk_index for c in chunks] == [0, 1]
    assert all(c.part == 1 for c in chunks)


def test_chunk_text_starts_with_context_header(tmp_path: Path):
    chunk = chunk_document(make_doc(tmp_path, "\n## Variables\nUne variable est un nom.\n"))[0]
    assert chunk.text.startswith("Introduction et syntaxe de base > Variables\n\n")
    assert "Une variable est un nom." in chunk.text
    assert "Titre principal" not in chunk.text


def test_long_section_is_split_with_overlap(tmp_path: Path):
    paragraphs = [f"Paragraphe {i} " + "mot " * 60 for i in range(10)]  # ~10 x 260 caractères
    doc = make_doc(tmp_path, "\n## Longue\n" + "\n\n".join(paragraphs) + "\n")
    chunks = chunk_document(doc, max_chars=800)
    assert len(chunks) > 1
    assert all(len(c.text) <= 800 for c in chunks)
    assert [c.part for c in chunks] == list(range(1, len(chunks) + 1))
    # chevauchement : le dernier paragraphe d'une partie est repris au début de la suivante
    last_par_of_first = chunks[0].text.split("\n\n")[-1]
    assert last_par_of_first in chunks[1].text
    # aucun paragraphe perdu
    joined = "\n".join(c.text for c in chunks)
    assert all(p.strip() in joined for p in paragraphs)


def test_code_block_is_never_split():
    text = "Avant.\n\n```python\nx = 1\n\ny = 2\n```\n\nAprès."
    blocks = _split_blocks(text)
    assert blocks == ["Avant.", "```python\nx = 1\n\ny = 2\n```", "Après."]


def test_chunk_ids_are_deterministic(tmp_path: Path):
    doc = make_doc(tmp_path, "\n## A\nTexte.\n")
    assert chunk_document(doc)[0].id == chunk_document(doc)[0].id


def test_real_corpus_chunks():
    """Sur le vrai corpus : ids uniques, tailles raisonnables, toutes les sections couvertes."""
    docs = load_all_documents()
    chunks = [c for d in docs for c in chunk_document(d)]
    assert len({c.id for c in chunks}) == len(chunks)
    assert all(200 <= len(c.text) <= 2200 for c in chunks)
    for doc in docs:
        sections = {c.section for c in chunks if c.source_path == doc.relative_path}
        assert sections == set(doc.sections), doc.relative_path
