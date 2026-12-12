"""Tests de la détection d'intention (règles, modèle ML, stratégie déployée)."""

from pathlib import Path

import joblib
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

from app.ai.nlp import intent as intent_module
from app.ai.nlp.intent import classify_intent, get_intent_model
from app.ai.nlp.intent_rules import classify_by_rules, match_rules, normalize


def test_normalize_handles_accents_apostrophes_and_punctuation():
    # régression : l'apostrophe empêchait « c'est quoi » de correspondre à la règle « c est quoi »
    assert normalize("C'est quoi l’Overfitting !!") == "c est quoi l overfitting"


@pytest.mark.parametrize("text, expected", [
    ("c'est quoi un tuple", "CONCEPT_DEFINITION"),
    ("pk on normalise les données", "EXPLANATION"),
    ("donne moi un QCM sur les listes", "EXERCISE_GENERATION"),
    ("j'ai répondu B c'est juste ?", "ANSWER_CORRECTION"),
    ("résume le chapitre sur les CNN", "COURSE_SUMMARY"),
])
def test_rules(text, expected):
    assert classify_by_rules(text) == expected


def test_rules_default_to_other_and_match_returns_none():
    assert match_rules("quelle est la capitale du canada") is None
    assert classify_by_rules("quelle est la capitale du canada") == "OTHER"


def tiny_model(tmp_path: Path) -> Path:
    texts = ["bonjour", "salut", "merci beaucoup", "au revoir", "tu vas bien", "bonne journée",
             "les tuples", "le dropout", "un tuple svp", "la softmax", "les cnn", "le k-means"]
    labels = ["OTHER"] * 6 + ["CONCEPT_DEFINITION"] * 6
    path = tmp_path / "model.joblib"
    joblib.dump({"model": make_pipeline(TfidfVectorizer(), LogisticRegression()).fit(texts, labels)}, path)
    return path


def test_rules_first_then_ml(tmp_path, monkeypatch):
    model = get_intent_model.__wrapped__(tiny_model(tmp_path))
    monkeypatch.setattr(intent_module, "get_intent_model", lambda: model)
    r = classify_intent("c'est quoi le dropout")          # mot-clé → règles
    assert r.intent == "CONCEPT_DEFINITION" and r.method == "rules" and r.confidence is None
    r = classify_intent("salutations distinguées à toi")  # aucune règle → modèle
    assert r.intent == "OTHER" and r.method == "ml" and 0 < r.confidence <= 1


def test_without_model_defaults_to_other(monkeypatch):
    monkeypatch.setattr(intent_module, "get_intent_model", lambda: None)
    r = classify_intent("une phrase sans aucun mot-cle connu")
    assert r.intent == "OTHER" and r.method == "default"


def test_missing_or_corrupted_model_file(tmp_path):
    assert get_intent_model.__wrapped__(tmp_path / "absent.joblib") is None
    bad = tmp_path / "bad.joblib"
    bad.write_bytes(b"x")
    assert get_intent_model.__wrapped__(bad) is None


@pytest.mark.parametrize("text", ["bonjour !", "Salut ça va", "merci beaucoup", "ok super merci", "au revoir"])
def test_pure_greetings_are_other(text):
    assert match_rules(text) == "OTHER"


def test_greeting_followed_by_a_question_keeps_the_question_intent():
    assert match_rules("bonjour, c'est quoi un tuple ?") == "CONCEPT_DEFINITION"
    assert match_rules("salut tu peux me donner un QCM sur les CNN") == "EXERCISE_GENERATION"
