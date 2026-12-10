"""Tests du service exercices : génération → enregistrement → vue publique sans réponses.

PostgreSQL de test (transaction annulée) + Qdrant en mémoire + faux LLM.
"""

import json
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.exercises.generator import ExerciseGenerationError
from app.ai.exercises.schemas import ExerciseRequest, ExerciseType
from app.ai.llm.base import LLMProvider, LLMResponse
from app.ai.rag.chunker import Chunk
from app.models import AnswerKey, LLMUsage, Question
from app.models.enums import LLMFeature
from app.services.exercise_service import (
    ExerciseServiceError,
    generate_exercise,
    get_exercise_public,
    get_questions_with_keys,
)
from scripts.seed import seed
from tests.test_db.test_models import make_user
from tests.test_rag.fakes import FakeEmbeddingProvider, memory_store

CONCEPT = "Classes et objets"  # notion du chapitre python/poo (en-tête du cours, chargée par le seed)


def mcq(i: int) -> dict:
    return {
        "question_type": "mcq",
        "statement": f"Question {i} : qu'est-ce qu'une classe en Python ?",
        "choices": [{"id": "A", "text": "Un modèle d'objets"}, {"id": "B", "text": "Une variable"},
                    {"id": "C", "text": "Un module"}, {"id": "D", "text": "Une boucle"}],
        "correct_choice_ids": ["A"],
        "explanation": "Une classe est un modèle à partir duquel on crée des objets.",
        "skill": CONCEPT,
        "source_numbers": [1],
    }


class JsonLLM(LLMProvider):
    model_name = "fake-json-llm"

    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.prompts: list[str] = []

    def generate(self, messages, temperature=0.2, max_tokens=800):
        self.prompts.append(messages[-1].content)
        return LLMResponse(content=json.dumps(self.payload, ensure_ascii=False), model=self.model_name,
                           prompt_tokens=500, completion_tokens=200, latency_s=0.1)


@pytest.fixture
def env(db: Session):
    seed(db)
    store, emb = memory_store(), FakeEmbeddingProvider()
    store.ensure_collection()
    chunks = [
        Chunk(id=str(uuid.uuid4()), text=f"Programmation orientée objet > {s}\n\nContenu {s}", subject="python",
              chapter="poo", chapter_title="Programmation orientée objet", section=s, chunk_index=i, part=1,
              source_path="python/04-poo.md", content_hash="h")
        for i, s in enumerate(["Classes et objets", "Héritage"])
    ]
    store.upsert_chunks(chunks, emb.embed_passages([c.text for c in chunks]))
    return db, make_user(db), store


REQUEST = ExerciseRequest(subject="python", chapter="poo", exercise_type=ExerciseType.MCQ, n_questions=2)


def test_exercise_is_generated_and_saved_with_separate_answer_keys(env):
    db, user, store = env
    llm = JsonLLM({"title": "QCM POO", "questions": [mcq(1), mcq(2)]})
    exercise, result = generate_exercise(db, user, REQUEST, store, llm)

    assert result.attempts == 1 and len(result.chunks) == 2
    questions = db.scalars(select(Question).where(Question.exercise_id == exercise.id)).all()
    assert len(questions) == 2 and all(q.concept_id is not None for q in questions)
    keys = db.scalars(select(AnswerKey).where(AnswerKey.question_id.in_([q.id for q in questions]))).all()
    assert len(keys) == 2 and keys[0].correct_answer == {"choice_ids": ["A"]}
    assert keys[0].references[0]["section"] == "Classes et objets"
    # le prompt contenait bien les passages du chapitre et la liste des notions
    assert "<contexte>" in llm.prompts[0] and CONCEPT in llm.prompts[0]


def test_public_view_contains_no_answer(env):
    db, user, store = env
    exercise, _ = generate_exercise(db, user, REQUEST, store, JsonLLM({"title": "QCM POO", "questions": [mcq(1), mcq(2)]}))
    exercise_id, user_id = exercise.id, user.id
    db.expunge_all()                                     # comme une nouvelle requête API
    public = get_exercise_public(db, exercise_id, user_id)
    dumped = json.dumps(public.model_dump(mode="json"), ensure_ascii=False)
    for forbidden in ("correct", "choice_ids", "explanation", "rubric", "reference", "modèle à partir duquel"):
        assert forbidden not in dumped, forbidden
    assert public.total_points == 2 and len(public.questions[0].choices) == 4


def test_keys_view_after_submission(env):
    db, user, store = env
    exercise, _ = generate_exercise(db, user, REQUEST, store, JsonLLM({"title": "QCM POO", "questions": [mcq(1), mcq(2)]}))
    keys = get_questions_with_keys(db, exercise.id, user.id)
    assert keys[0].correct_answer == {"choice_ids": ["A"]} and "modèle" in keys[0].explanation


def test_other_student_cannot_see_exercise(env):
    db, user, store = env
    exercise, _ = generate_exercise(db, user, REQUEST, store, JsonLLM({"title": "QCM POO", "questions": [mcq(1), mcq(2)]}))
    intruder = make_user(db, "intrus@test.ma")
    with pytest.raises(ExerciseServiceError, match="introuvable"):
        get_exercise_public(db, exercise.id, intruder.id)


def test_generation_is_logged_with_exercise_feature(env):
    db, user, store = env
    generate_exercise(db, user, REQUEST, store, JsonLLM({"title": "QCM POO", "questions": [mcq(1), mcq(2)]}))
    usage = db.scalars(select(LLMUsage).where(LLMUsage.user_id == user.id)).all()
    assert [u.feature for u in usage] == [LLMFeature.EXERCISE_GENERATION]


def test_unknown_chapter_and_empty_chapter(env):
    db, user, store = env
    with pytest.raises(ExerciseServiceError, match="chapitre inconnu"):
        generate_exercise(db, user, ExerciseRequest(subject="python", chapter="inexistant"), store, JsonLLM({}))
    with pytest.raises(ExerciseGenerationError, match="aucun passage"):
        generate_exercise(db, user, ExerciseRequest(subject="nlp", chapter="transformers"), store, JsonLLM({}))
