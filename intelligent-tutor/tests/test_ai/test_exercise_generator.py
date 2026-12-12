"""Génération d'exercices par lots et normalisation des formats (faux LLM, aucun réseau).

Cas réel à l'origine de ces tests (12/12/2026) : un QCM de 7 questions en un seul appel
échouait 3 fois de suite (choix écrits en texte ou en dictionnaire, explications oubliées).
"""

import copy
import json
import re

import pytest

from app.ai.exercises.generator import ExerciseGenerationError, ExerciseGenerator, batch_sizes
from app.ai.exercises.schemas import ExerciseRequest, ExerciseType, build_output_schema
from app.ai.llm.base import LLMProvider, LLMResponse
from app.ai.rag.chunker import Chunk

CONCEPTS = ["Convolution", "Pooling"]
TOPICS = ["filtre", "padding", "stride", "pooling", "canaux", "paramètres", "transfert", "normalisation",
          "activation", "dropout", "augmentation", "architecture", "gradient", "noyau"]


def question(i: int, **changes) -> dict:
    q = {"question_type": "mcq", "statement": f"Quel est le rôle du {TOPICS[i % len(TOPICS)]} dans un CNN (question {i}) ?",
         "choices": [{"id": "A", "text": f"réponse juste {i}"}, {"id": "B", "text": "faux 1"},
                     {"id": "C", "text": "faux 2"}, {"id": "D", "text": "faux 3"}],
         "correct_choice_ids": ["A"], "explanation": "La convolution applique un filtre sur l'image.",
         "skill": "Convolution", "source_numbers": [1]}
    q.update(changes)
    return q


class BatchLLM(LLMProvider):
    """Renvoie exactement le nombre de questions demandé dans le prompt."""

    model_name = "fake-llm"

    def __init__(self) -> None:
        self.prompts: list[str] = []
        self.counter = 0

    def generate(self, messages, temperature=0.2, max_tokens=800):
        user = messages[-1].content
        self.prompts.append(user)
        n = int(re.search(r"Nombre de questions : exactement (\d+)", user).group(1))
        qs = []
        for _ in range(n):
            self.counter += 1
            qs.append(question(self.counter))
        return LLMResponse(content=json.dumps({"title": "QCM CNN", "questions": qs}, ensure_ascii=False),
                           model=self.model_name, prompt_tokens=100, completion_tokens=50, latency_s=0.5)


class FakeStore:
    def get_chapter_chunks(self, subject, chapter):
        return [Chunk(id=str(i), text=f"Titre\n\nContenu {i}", subject=subject, chapter=chapter, chapter_title="CNN",
                      section=f"Section {i}", chunk_index=i, part=1, source_path="dl/03.md", content_hash="h")
                for i in range(3)]


def request(n: int) -> ExerciseRequest:
    return ExerciseRequest(subject="deep-learning", chapter="cnn", exercise_type=ExerciseType.MCQ, n_questions=n)


@pytest.mark.parametrize("n, expected", [(1, [1]), (4, [4]), (5, [3, 2]), (7, [4, 3]), (10, [4, 3, 3])])
def test_batch_sizes_are_balanced_and_at_most_four(n, expected):
    assert batch_sizes(n) == expected and sum(batch_sizes(n)) == n


def test_seven_questions_are_generated_in_two_batches_without_repeating():
    llm = BatchLLM()
    result = ExerciseGenerator(FakeStore(), llm).generate(request(7), "CNN", CONCEPTS)
    assert len(result.exercise.questions) == 7
    assert len({q.statement for q in result.exercise.questions}) == 7
    assert len(llm.prompts) == 2 and result.attempts == 2
    assert "déjà rédigées" not in llm.prompts[0]
    assert "rôle du canaux" in llm.prompts[1]             # le 2e lot connaît les énoncés du 1er (question 4)
    assert result.prompt_tokens == 200 and result.latency_s == 1.0


def test_small_exercise_uses_a_single_call():
    llm = BatchLLM()
    ExerciseGenerator(FakeStore(), llm).generate(request(3), "CNN", CONCEPTS)
    assert len(llm.prompts) == 1


def test_failure_of_a_batch_raises_generation_error():
    class BrokenLLM(BatchLLM):
        def generate(self, messages, temperature=0.2, max_tokens=800):
            return LLMResponse(content="pas du JSON", model="x", latency_s=0.1)

    with pytest.raises(ExerciseGenerationError):
        ExerciseGenerator(FakeStore(), BrokenLLM()).generate(request(7), "CNN", CONCEPTS)


# ---------------- Normalisation des formats ----------------

def validate(q: dict):
    schema = build_output_schema(1, CONCEPTS, 3, ExerciseType.MCQ)
    return schema.model_validate({"title": "Exercice test", "questions": [copy.deepcopy(q)]}).questions[0]


def test_choices_given_as_dictionary_are_accepted():
    q = validate(question(1, choices={"A": "juste", "B": "faux 1", "C": "faux 2", "D": "faux 3"}))
    assert [(c.id, c.text) for c in q.choices] == [("A", "juste"), ("B", "faux 1"), ("C", "faux 2"), ("D", "faux 3")]


def test_choices_given_as_plain_texts_get_letters_and_prefix_removed():
    q = validate(question(1, choices=["A) juste", "B. faux 1", "faux 2", "D : faux 3"], correct_choice_ids="a"))
    assert [(c.id, c.text) for c in q.choices] == [("A", "juste"), ("B", "faux 1"), ("C", "faux 2"), ("D", "faux 3")]
    assert q.correct_choice_ids == ["A"]


def test_prefix_of_another_letter_is_kept():
    q = validate(question(1, choices=["C) piège", "faux 1", "faux 2", "faux 3"]))
    assert q.choices[0].text == "C) piège"


def test_missing_explanation_is_still_rejected():
    q = question(1)
    q.pop("explanation")
    with pytest.raises(ValueError, match="explanation"):
        validate(q)


def test_type_specific_fields_are_required_in_the_schema_shown_to_the_llm():
    # Cause réelle de l'échec : champs facultatifs dans le schéma → le modèle les omettait.
    def required(t):
        js = build_output_schema(1, CONCEPTS, 3, t).model_json_schema()
        return set(js["$defs"]["GeneratedQuestion"]["required"])

    assert {"choices", "correct_choice_ids", "explanation"} <= required(ExerciseType.MCQ)
    assert {"reference_answer", "rubric", "max_points"} <= required(ExerciseType.OPEN)


# ---------------- Doublons entre lots ----------------

class CopyingLLM(BatchLLM):
    """2e lot : recopie d'abord les questions du 1er lot (cas réel observé), puis se corrige."""

    def __init__(self, copies: int = 1, n_copied: int | None = None) -> None:
        super().__init__()
        self.first_batch: list[dict] = []
        self.copies = copies
        self.n_copied = n_copied          # None : tout le lot est recopié

    def generate(self, messages, temperature=0.2, max_tokens=800):
        response = super().generate(messages, temperature, max_tokens)
        data = json.loads(response.content)
        if not self.first_batch:
            self.first_batch = data["questions"]
        elif self.copies > 0:
            self.copies -= 1
            n = len(data["questions"]) if self.n_copied is None else self.n_copied
            data["questions"][:n] = self.first_batch[:n]
        return response.model_copy(update={"content": json.dumps(data, ensure_ascii=False)})


def test_batch_repeating_previous_questions_is_regenerated():
    llm = CopyingLLM(copies=1)
    result = ExerciseGenerator(FakeStore(), llm).generate(request(7), "CNN", CONCEPTS)
    statements = [q.statement for q in result.exercise.questions]
    assert len(set(statements)) == 7
    assert len(llm.prompts) == 3                         # 1er lot + lot recopié + lot corrigé
    assert "ATTENTION" in llm.prompts[2]


def test_only_the_repeated_question_is_asked_again():
    llm = CopyingLLM(copies=1, n_copied=1)       # 2e lot : 1 question recopiée sur 3
    result = ExerciseGenerator(FakeStore(), llm).generate(request(7), "CNN", CONCEPTS)
    assert len({q.statement for q in result.exercise.questions}) == 7
    assert len(llm.prompts) == 3
    assert "Nombre de questions : exactement 1" in llm.prompts[2]   # pas tout le lot


def test_similarity_detects_rewordings_but_not_different_questions():
    from app.ai.exercises.generator import similarity
    a = "Dans la formule de taille de sortie d'une convolution, que représente le terme p ?"
    assert similarity(a, a) == 1.0
    assert similarity(a, "Dans la formule de la taille de sortie d'une convolution, que représente p ?") >= 0.8
    assert similarity(a, "Quel est l'intérêt du max pooling dans un CNN ?") < 0.3
    assert similarity("Quel est le rôle du padding dans un CNN ?", "Quel est le rôle du stride dans un CNN ?") < 0.8
