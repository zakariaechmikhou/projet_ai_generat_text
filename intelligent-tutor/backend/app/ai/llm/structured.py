"""Sorties structurées : obtenir du LLM un JSON conforme à un schéma Pydantic.

Fonctionne avec n'importe quel LLMProvider (aucune fonctionnalité propre au fournisseur) :
1. le schéma JSON attendu est ajouté au prompt système ;
2. la réponse est nettoyée (blocs ```json, texte autour) puis validée par Pydantic ;
3. en cas d'échec, on renvoie au LLM SA réponse et l'ERREUR PRÉCISE, et on lui demande
   de corriger (au maximum `max_attempts` essais au total).

Utilisé par la génération d'exercices (phase 9) et la correction (phase 10).
"""

import json
import logging
from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError

from app.ai.llm.base import ChatMessage, LLMError, LLMProvider

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)

JSON_INSTRUCTION = """

FORMAT DE SORTIE OBLIGATOIRE
Réponds UNIQUEMENT avec un objet JSON valide. Voici le SCHÉMA JSON qui décrit la structure attendue :
{schema}
Attention : ne recopie pas ce schéma. Produis un objet JSON qui le RESPECTE, rempli avec ton propre contenu
(pas de clés "$defs", "properties" ou "type" au premier niveau).
Aucun texte avant ou après le JSON, aucun bloc ```, aucun commentaire."""


class StructuredOutputError(LLMError):
    """Le LLM n'a pas produit de JSON valide après tous les essais."""

    def __init__(self, message: str, attempts: int, last_raw: str, last_error: str) -> None:
        super().__init__(f"{message} — dernière erreur : {last_error[:300]}")
        self.attempts = attempts
        self.last_raw = last_raw
        self.last_error = last_error


class StructuredResult(BaseModel, Generic[T]):
    value: T
    attempts: int  # 1 = valide du premier coup
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_s: float = 0.0


def extract_json(text: str) -> object:
    """Extrait le premier objet ou tableau JSON d'un texte (tolère ```json et du texte autour)."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0]
    starts = [i for i in (cleaned.find("{"), cleaned.find("[")) if i != -1]
    if not starts:
        raise ValueError("aucun objet JSON trouvé dans la réponse")
    value, _ = json.JSONDecoder().raw_decode(cleaned[min(starts):])
    return value


def _with_json_instruction(messages: list[ChatMessage], schema: type[BaseModel]) -> list[ChatMessage]:
    instruction = JSON_INSTRUCTION.format(
        schema=json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )
    if messages and messages[0].role == "system":
        first = ChatMessage(role="system", content=messages[0].content + instruction)
        return [first, *messages[1:]]
    return [ChatMessage(role="system", content=instruction.strip()), *messages]


def generate_structured(
    llm: LLMProvider,
    messages: list[ChatMessage],
    schema: type[T],
    max_attempts: int = 3,
    temperature: float = 0.2,
    max_tokens: int = 1500,
) -> StructuredResult[T]:
    conversation = _with_json_instruction(messages, schema)
    prompt_tokens = completion_tokens = 0
    latency = 0.0
    raw = error = ""
    for attempt in range(1, max_attempts + 1):
        response = llm.generate(conversation, temperature=temperature, max_tokens=max_tokens)
        raw = response.content
        prompt_tokens += response.prompt_tokens or 0
        completion_tokens += response.completion_tokens or 0
        latency += response.latency_s
        try:
            data = extract_json(raw)
            if isinstance(data, dict) and ({"$defs", "properties"} & data.keys()):
                raise ValueError("tu as recopié le schéma JSON au lieu de produire un objet qui le respecte")
            value = schema.model_validate(data)
            return StructuredResult[schema](
                value=value, attempts=attempt, prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens, latency_s=round(latency, 3),
            )
        except (ValueError, ValidationError) as exc:  # JSONDecodeError hérite de ValueError
            # message concis pour le LLM : sans les liens de documentation de Pydantic
            error = "\n".join(line for line in str(exc).splitlines() if "errors.pydantic.dev" not in line)[:1500]
            logger.warning("JSON invalide (%s, essai %s/%s) : %s", schema.__name__, attempt, max_attempts, error[:300])
            conversation = [
                *conversation,
                ChatMessage(role="assistant", content=raw),
                ChatMessage(role="user", content=(
                    f"Ta réponse précédente n'est pas valide :\n{error}\n\n"
                    "Renvoie uniquement le JSON corrigé, conforme au schéma demandé."
                )),
            ]
    raise StructuredOutputError(
        f"JSON invalide après {max_attempts} essais pour {schema.__name__}",
        attempts=max_attempts, last_raw=raw, last_error=error,
    )
