"""Schémas de la génération d'exercices.

Le schéma de SORTIE du LLM est construit dynamiquement pour chaque demande :
- le nombre de questions est imposé ;
- la compétence (`skill`) doit être une des notions du chapitre (liste fermée) ;
- les numéros de sources doivent exister dans le contexte fourni.
Ainsi, Pydantic rejette toute réponse incohérente, et `generate_structured` demande
au LLM de corriger (phase 8).
"""

import re
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, create_model, field_validator, model_validator

from app.models.enums import Difficulty

CHOICE_IDS = ("A", "B", "C", "D")
# « A) texte », « B. texte », « C : texte » : préfixe de lettre recopié par le LLM dans le texte d'un choix
CHOICE_PREFIX_RE = re.compile(r"^\s*([A-Da-d])\s*[).:\-]\s+")
MAX_QUESTIONS = 10


class ExerciseType(str, Enum):
    """Types supportés par le MVP (programmation et étude de cas : extensions)."""

    MCQ = "mcq"
    OPEN = "open"


class ExerciseRequest(BaseModel):
    """Ce que l'étudiant choisit."""

    subject: str
    chapter: str
    difficulty: Difficulty = Difficulty.MEDIUM
    exercise_type: ExerciseType = ExerciseType.MCQ
    n_questions: int = Field(default=3, ge=1, le=MAX_QUESTIONS)


class GeneratedChoice(BaseModel):
    id: Literal["A", "B", "C", "D"]
    text: str = Field(min_length=1, max_length=400)


class RubricCriterion(BaseModel):
    criterion: str = Field(min_length=3, max_length=200)
    points: float = Field(gt=0, le=10)
    description: str = Field(min_length=3, max_length=500)


class GeneratedQuestionBase(BaseModel):
    """Une question générée, AVEC sa réponse de référence (jamais montrée avant soumission)."""

    question_type: ExerciseType
    statement: str = Field(min_length=15, max_length=1500)
    choices: list[GeneratedChoice] | None = None          # QCM uniquement
    correct_choice_ids: list[Literal["A", "B", "C", "D"]] | None = None  # QCM uniquement
    reference_answer: str | None = Field(default=None, max_length=2500)  # ouverte uniquement
    rubric: list[RubricCriterion] | None = None           # ouverte uniquement
    # QCM : toujours 1 point (fixé par le code) ; ouverte : obligatoire, = somme du barème
    max_points: float | None = Field(default=None, gt=0, le=20)
    # QCM : obligatoire. Ouverte : facultative (la réponse de référence en tient lieu).
    explanation: str | None = Field(default=None, min_length=20, max_length=2000)
    skill: str                                            # remplacé par une liste fermée
    source_numbers: list[int] = Field(min_length=1)       # extraits [n] dont la question est tirée

    @model_validator(mode="before")
    @classmethod
    def normalize_formats(cls, data):
        """Accepte les variantes de FORMAT sans ambiguïté observées avec le LLM (journaux du 12/12/2026).

        - choix en dictionnaire {"A": "texte", ...} → [{"id": "A", "text": "texte"}, ...] ;
        - choix en liste de 4 textes → identifiants A, B, C, D dans l'ordre (préfixe « A) » retiré) ;
        - correct_choice_ids en simple lettre "B" → ["B"].
        Aucun contenu n'est inventé : une explication absente reste une erreur (renvoyée au LLM).
        """
        if not isinstance(data, dict):
            return data
        data = dict(data)
        choices = data.get("choices")
        if isinstance(choices, dict):
            data["choices"] = [{"id": str(k).strip().upper(), "text": v} for k, v in choices.items()]
        elif isinstance(choices, list) and len(choices) == len(CHOICE_IDS) and all(isinstance(c, str) for c in choices):
            normalized = []
            for expected, text in zip(CHOICE_IDS, choices):
                m = CHOICE_PREFIX_RE.match(text)
                if m and m.group(1).upper() == expected:
                    text = text[m.end():]
                normalized.append({"id": expected, "text": text.strip()})
            data["choices"] = normalized
        correct = data.get("correct_choice_ids")
        if isinstance(correct, str):
            data["correct_choice_ids"] = [correct.strip().upper()]
        return data

    @field_validator("source_numbers")
    @classmethod
    def unique_sources(cls, v: list[int]) -> list[int]:
        return sorted(set(v))

    @model_validator(mode="after")
    def check_type_consistency(self):
        if self.question_type == ExerciseType.MCQ:
            ids = [c.id for c in self.choices or []]
            if sorted(ids) != list(CHOICE_IDS):
                raise ValueError("un QCM doit avoir exactement 4 choix, d'identifiants A, B, C et D")
            if len({c.text.strip().lower() for c in self.choices}) != 4:
                raise ValueError("les 4 choix du QCM doivent être différents")
            if not self.correct_choice_ids:
                raise ValueError("correct_choice_ids doit contenir au moins une bonne réponse")
            if not self.explanation:
                raise ValueError("un QCM doit avoir une explication (explanation) de la bonne réponse")
            if len(set(self.correct_choice_ids)) == 4:
                raise ValueError("les 4 choix ne peuvent pas être tous corrects")
            self.correct_choice_ids = sorted(set(self.correct_choice_ids))
            self.reference_answer, self.rubric = None, None
            self.max_points = 1.0
        else:
            if not self.reference_answer or len(self.reference_answer) < 20:
                raise ValueError("une question ouverte doit avoir une reference_answer (20 caractères minimum)")
            if not self.rubric:
                raise ValueError("une question ouverte doit avoir un barème (rubric)")
            if self.max_points is None:
                raise ValueError("une question ouverte doit avoir max_points (somme des points du barème)")
            total = round(sum(c.points for c in self.rubric), 2)
            if total != round(self.max_points, 2):
                raise ValueError(f"la somme des points du barème ({total}) doit être égale à max_points ({self.max_points})")
            self.choices, self.correct_choice_ids = None, None
            if not self.explanation:
                self.explanation = self.reference_answer
        return self


class GeneratedExerciseBase(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    questions: list[GeneratedQuestionBase]


def build_output_schema(
    n_questions: int, concept_names: list[str], n_sources: int, exercise_type: ExerciseType
) -> type[GeneratedExerciseBase]:
    """Schéma Pydantic propre à une demande (nombre, notions, sources et type imposés)."""
    if not concept_names:
        raise ValueError("le chapitre n'a aucune notion : impossible de générer des exercices")
    skill_type = Literal[tuple(concept_names)]  # type: ignore[valid-type]
    source_type = list[int]

    # Champs OBLIGATOIRES selon le type : ils apparaissent dans "required" du schéma JSON
    # montré au LLM. (Constaté : déclarés facultatifs, le modèle omettait 16/16 explications.)
    if exercise_type == ExerciseType.MCQ:
        type_fields = {
            "choices": (list[GeneratedChoice], Field(min_length=4, max_length=4)),
            "correct_choice_ids": (list[Literal["A", "B", "C", "D"]], Field(min_length=1)),
            "explanation": (str, Field(min_length=20, max_length=2000)),
        }
    else:
        type_fields = {
            "reference_answer": (str, Field(min_length=1, max_length=2500)),
            "rubric": (list[RubricCriterion], Field(min_length=1)),
            "max_points": (float, Field(gt=0, le=20)),
        }

    question_model = create_model(
        "GeneratedQuestion",
        __base__=GeneratedQuestionBase,
        question_type=(Literal[exercise_type.value], ...),  # type: ignore[valid-type]
        skill=(skill_type, ...),
        source_numbers=(source_type, Field(min_length=1)),
        **type_fields,
    )

    @field_validator("source_numbers")
    def sources_in_range(cls, v: list[int]) -> list[int]:  # noqa: N805
        bad = [n for n in v if not 1 <= n <= n_sources]
        if bad:
            raise ValueError(f"source_numbers {bad} inexistants : utiliser des numéros entre 1 et {n_sources}")
        return sorted(set(v))

    question_model = create_model(
        "GeneratedQuestion", __base__=question_model,
        __validators__={"sources_in_range": sources_in_range},
    )
    return create_model(
        "GeneratedExercise",
        __base__=GeneratedExerciseBase,
        questions=(list[question_model], Field(min_length=n_questions, max_length=n_questions)),
    )
