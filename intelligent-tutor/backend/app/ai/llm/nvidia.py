"""LLM via l'API NVIDIA NIM (format compatible OpenAI : POST {base_url}/chat/completions)."""

import logging
import time

import httpx

from app.ai.llm.base import ChatMessage, LLMError, LLMProvider, LLMResponse
from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class NvidiaLLMProvider(LLMProvider):
    RETRY_STATUSES = {429, 500, 502, 503, 504}

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://integrate.api.nvidia.com/v1",
        max_retries: int = 3,
        timeout: float = 90.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key:
            raise LLMError("NVIDIA_API_KEY est vide dans backend/.env")
        self.model_name = model
        self.max_retries = max_retries
        self._client = client or httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    def generate(self, messages: list[ChatMessage], temperature: float = 0.2,
                 max_tokens: int = 800) -> LLMResponse:
        payload = {
            "model": self.model_name,
            "messages": [m.model_dump() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            # Nemotron 3.5 « raisonne » avant de répondre ; sans ce réglage, les tokens
            # peuvent tous partir dans le raisonnement et la réponse être vide.
            "chat_template_kwargs": {"enable_thinking": False},
        }
        t0 = time.perf_counter()
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post("/chat/completions", json=payload)
            except httpx.TransportError as exc:
                if attempt == self.max_retries:
                    raise LLMError(f"API NVIDIA injoignable : {exc}") from exc
                response = None

            if response is not None and response.status_code == 200:
                data = response.json()
                content = (data["choices"][0]["message"].get("content") or "").strip()
                if not content:
                    raise LLMError("réponse vide du modèle (mode raisonnement ou max_tokens trop faible)")
                usage = data.get("usage") or {}
                return LLMResponse(
                    content=content,
                    model=self.model_name,
                    prompt_tokens=usage.get("prompt_tokens"),
                    completion_tokens=usage.get("completion_tokens"),
                    latency_s=round(time.perf_counter() - t0, 3),
                )
            if response is not None and response.status_code not in self.RETRY_STATUSES:
                raise LLMError(f"API NVIDIA : HTTP {response.status_code} — {response.text[:200]}")
            if attempt < self.max_retries:
                wait = 2**attempt
                logger.warning("LLM indisponible (tentative %s), nouvel essai dans %ss", attempt + 1, wait)
                time.sleep(wait)
        raise LLMError("API NVIDIA : nombre maximal de tentatives atteint")


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    s = settings or get_settings()
    if s.llm_provider == "nvidia":
        return NvidiaLLMProvider(
            api_key=s.nvidia_api_key.get_secret_value() if s.nvidia_api_key else "",
            model=s.llm_model,
            base_url=s.nvidia_base_url,
        )
    raise LLMError(f"LLM_PROVIDER inconnu : {s.llm_provider!r}")
