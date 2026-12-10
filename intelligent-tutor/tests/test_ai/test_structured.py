"""Tests des sorties JSON structurées (faux LLM, aucun réseau)."""

import pytest
from pydantic import BaseModel, Field

from app.ai.llm.base import ChatMessage, LLMProvider, LLMResponse
from app.ai.llm.structured import StructuredOutputError, extract_json, generate_structured


class Choice(BaseModel):
    id: str
    text: str


class MCQ(BaseModel):
    statement: str = Field(min_length=5)
    choices: list[Choice] = Field(min_length=2)
    answer: str


VALID = '{"statement": "Une liste est-elle modifiable ?", "choices": [{"id": "A", "text": "Oui"}, {"id": "B", "text": "Non"}], "answer": "A"}'


class ScriptedLLM(LLMProvider):
    """Renvoie successivement les réponses fournies et mémorise les conversations reçues."""

    model_name = "scripted"

    def __init__(self, replies: list[str]) -> None:
        self.replies = iter(replies)
        self.calls: list[list[ChatMessage]] = []

    def generate(self, messages, temperature=0.2, max_tokens=800) -> LLMResponse:
        self.calls.append(messages)
        return LLMResponse(content=next(self.replies), model="scripted", prompt_tokens=100,
                           completion_tokens=20, latency_s=0.5)


MESSAGES = [ChatMessage(role="system", content="Tu génères des QCM."),
            ChatMessage(role="user", content="Un QCM sur les listes.")]


def test_valid_json_first_try():
    llm = ScriptedLLM([VALID])
    result = generate_structured(llm, MESSAGES, MCQ)
    assert result.attempts == 1 and result.value.answer == "A"
    system = llm.calls[0][0].content
    assert system.startswith("Tu génères des QCM.") and '"statement"' in system   # schéma ajouté


def test_markdown_fences_and_surrounding_text_are_tolerated():
    result = generate_structured(ScriptedLLM([f"Voici le QCM :\n```json\n{VALID}\n```\nBonne chance !"]), MESSAGES, MCQ)
    assert result.attempts == 1


def test_invalid_then_valid_retries_with_error_feedback():
    llm = ScriptedLLM(['{"statement": "Liste ?", "choices": [], "answer": "A"}', VALID])
    result = generate_structured(llm, MESSAGES, MCQ)
    assert result.attempts == 2
    assert result.prompt_tokens == 200 and result.completion_tokens == 40 and result.latency_s == 1.0
    correction = llm.calls[1]
    assert correction[-2].role == "assistant"                           # sa réponse fautive lui est rendue
    assert "choices" in correction[-1].content and "corrigé" in correction[-1].content


def test_gives_up_after_max_attempts():
    llm = ScriptedLLM(["pas du json", "toujours pas", "{cassé"])
    with pytest.raises(StructuredOutputError) as err:
        generate_structured(llm, MESSAGES, MCQ, max_attempts=3)
    assert err.value.attempts == 3 and err.value.last_raw == "{cassé"
    assert err.value.last_error and "dernière erreur" in str(err.value)


def test_extract_json_variants():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('Résultat : [1, 2] fin') == [1, 2]
    assert extract_json('```\n{"a": {"b": 2}}\n```') == {"a": {"b": 2}}
    with pytest.raises(ValueError):
        extract_json("aucun json ici")
