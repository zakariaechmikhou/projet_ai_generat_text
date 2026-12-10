"""Tests du schéma dynamique des exercices générés (aucun réseau)."""

import copy

import pytest
from pydantic import ValidationError

from app.ai.exercises.schemas import ExerciseRequest, ExerciseType, build_output_schema

CONCEPTS = ["Listes", "Tuples"]

MCQ = {
    "question_type": "mcq",
    "statement": "Quelle structure Python est modifiable ?",
    "choices": [{"id": "A", "text": "list"}, {"id": "B", "text": "tuple"},
                {"id": "C", "text": "str"}, {"id": "D", "text": "int"}],
    "correct_choice_ids": ["A"],
    "explanation": "Une liste est modifiable, contrairement au tuple.",
    "skill": "Listes",
    "source_numbers": [1],
}
OPEN = {
    "question_type": "open",
    "statement": "Expliquez la différence entre une liste et un tuple.",
    "reference_answer": "Une liste est modifiable alors qu'un tuple ne l'est pas ; le tuple peut servir de clé.",
    "rubric": [{"criterion": "Mutabilité", "points": 2, "description": "Liste modifiable, tuple non"},
               {"criterion": "Usage", "points": 1, "description": "Tuple utilisable comme clé"}],
    "max_points": 3,
    "skill": "Tuples",
    "source_numbers": [2, 2, 1],
}


def schema(kind: ExerciseType, n: int = 1, n_sources: int = 3):
    return build_output_schema(n, CONCEPTS, n_sources, kind)


def exercise(*questions):
    return {"title": "Exercice test", "questions": [copy.deepcopy(q) for q in questions]}


def test_valid_mcq_gets_one_point_and_no_open_fields():
    q = schema(ExerciseType.MCQ).model_validate(exercise(MCQ)).questions[0]
    assert q.max_points == 1.0 and q.reference_answer is None and q.rubric is None


def test_valid_open_question_sources_deduplicated_and_explanation_defaulted():
    q = schema(ExerciseType.OPEN).model_validate(exercise(OPEN)).questions[0]
    assert q.source_numbers == [1, 2]
    assert q.explanation == q.reference_answer and q.choices is None


@pytest.mark.parametrize("mutation, message", [
    (lambda q: q["choices"].pop(), "exactement 4 choix"),
    (lambda q: q["choices"][1].update(text="list"), "différents"),
    (lambda q: q.update(correct_choice_ids=[]), "au moins une bonne réponse"),
    (lambda q: q.update(correct_choice_ids=["A", "B", "C", "D"]), "tous corrects"),
    (lambda q: q.pop("explanation"), "explication"),
    (lambda q: q.update(skill="Dictionnaires"), "Listes"),          # notion hors du chapitre
    (lambda q: q.update(source_numbers=[7]), "inexistants"),         # source hors contexte
    (lambda q: q.update(question_type="open"), "mcq"),               # mauvais type
])
def test_invalid_mcq_is_rejected(mutation, message):
    q = copy.deepcopy(MCQ)
    mutation(q)
    with pytest.raises(ValidationError, match=message):
        schema(ExerciseType.MCQ).model_validate(exercise(q))


@pytest.mark.parametrize("mutation, message", [
    (lambda q: q.update(max_points=5), "somme des points"),
    (lambda q: q.pop("rubric"), "barème"),
    (lambda q: q.update(reference_answer="court"), "reference_answer"),
    (lambda q: q.pop("max_points"), "max_points"),
])
def test_invalid_open_question_is_rejected(mutation, message):
    q = copy.deepcopy(OPEN)
    mutation(q)
    with pytest.raises(ValidationError, match=message):
        schema(ExerciseType.OPEN).model_validate(exercise(q))


def test_number_of_questions_is_enforced():
    with pytest.raises(ValidationError, match="at least 2"):
        schema(ExerciseType.MCQ, n=2).model_validate(exercise(MCQ))


def test_concept_list_appears_in_json_schema_for_the_llm():
    js = str(schema(ExerciseType.MCQ).model_json_schema())
    assert "Listes" in js and "Tuples" in js


def test_request_limits():
    with pytest.raises(ValidationError):
        ExerciseRequest(subject="python", chapter="poo", n_questions=11)
    with pytest.raises(ValueError, match="aucune notion"):
        build_output_schema(1, [], 3, ExerciseType.MCQ)
