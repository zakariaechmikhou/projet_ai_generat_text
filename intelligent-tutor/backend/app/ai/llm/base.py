"""Interface commune des fournisseurs de LLM.

Le reste du code (RAG, exercices, correction) ne dépend que de cette interface :
changer de fournisseur ou de modèle se fait dans .env (LLM_PROVIDER, LLM_MODEL).
Phase 7 : génération de texte. Phase 8 : sorties JSON validées, quotas, suivi des coûts.
"""

from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel


class LLMError(RuntimeError):
    """Échec d'un appel au LLM (clé invalide, modèle indisponible, réponse vide…)."""


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMResponse(BaseModel):
    content: str
    model: str
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    latency_s: float


class LLMProvider(ABC):
    model_name: str

    @abstractmethod
    def generate(
        self,
        messages: list[ChatMessage],
        temperature: float = 0.2,
        max_tokens: int = 800,
    ) -> LLMResponse:
        """Génère la réponse de l'assistant à partir de l'historique de messages."""
