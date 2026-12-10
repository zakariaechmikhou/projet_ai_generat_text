"""Tests du chargeur de documents de cours (sans base de données)."""

from pathlib import Path

import pytest

from app.ai.rag.loader import DocumentError, load_all_documents, load_document
from scripts.validate_docs import validate

VALID_DOC = """---
subject: python
chapter: introduction-python
title: Introduction et syntaxe de base
level: debutant
concepts:
  - name: Variables
    description: affectation
authoring: assiste-ia
reviewed: false
---

# Titre

## Section A
Texte A.

## Résumé
Fin.
"""


def write(tmp_path: Path, content: str) -> Path:
    p = tmp_path / "doc.md"
    p.write_text(content, encoding="utf-8")
    return p


def test_valid_document_is_parsed(tmp_path: Path):
    doc = load_document(write(tmp_path, VALID_DOC))
    assert doc.meta.subject == "python"
    assert doc.meta.concepts[0].name == "Variables"
    assert doc.sections == ["Section A", "Résumé"]
    assert len(doc.content_hash) == 64


def test_hash_changes_when_content_changes(tmp_path: Path):
    h1 = load_document(write(tmp_path, VALID_DOC)).content_hash
    h2 = load_document(write(tmp_path, VALID_DOC + "\nAjout.")).content_hash
    assert h1 != h2


def test_missing_front_matter_is_rejected(tmp_path: Path):
    with pytest.raises(DocumentError, match="en-tête YAML"):
        load_document(write(tmp_path, "# Juste un titre\n"))


@pytest.mark.parametrize(
    "old, new, reason",
    [
        ("level: debutant", "level: expert", "niveau inconnu"),
        ("chapter: introduction-python", "chapter: Intro Python", "slug invalide"),
        ("  - name: Variables\n    description: affectation\n", "", "aucune notion"),
    ],
)
def test_invalid_metadata_is_rejected(tmp_path: Path, old: str, new: str, reason: str):
    with pytest.raises(DocumentError):
        load_document(write(tmp_path, VALID_DOC.replace(old, new)))


def test_real_corpus_is_valid():
    """Le corpus réel de data/ doit passer la validation sans erreur."""
    errors, _warnings, total = validate()
    assert total > 0
    assert errors == []


def test_every_document_declares_concepts():
    for doc in load_all_documents():
        assert len(doc.meta.concepts) >= 3, doc.path.name
