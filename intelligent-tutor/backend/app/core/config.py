"""Configuration centralisée, lue depuis les variables d'environnement / backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Tuteur Pedagogique Intelligent"
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173"

    database_url: str = "postgresql+psycopg://tutor:tutor_dev_password@localhost:5432/tutor_db"
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "course_chunks"

    # NVIDIA NIM : une seule clé pour le LLM et les embeddings.
    # SecretStr : la clé n'apparaît jamais en clair dans les logs ou un print(settings)
    nvidia_api_key: SecretStr | None = None
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    # LLM
    llm_provider: str = "nvidia"
    llm_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"

    # Embeddings : "nvidia" (API NVIDIA NIM) ou "local" (sentence-transformers, CPU, phase 15)
    embedding_provider: str = "nvidia"
    nvidia_embed_model: str = "nvidia/nemotron-3.5-embed-1b"
    local_embed_model: str = "intfloat/multilingual-e5-base"
    # Dimension des vecteurs dans Qdrant : doit correspondre au modèle actif
    # (nemotron-3.5-embed-1b = 2048, multilingual-e5-base = 768)
    embedding_dim: int = 2048

    # Quotas LLM par utilisateur et par jour (UTC) — ENF05 : contrôle des coûts
    llm_daily_request_limit: int = 100
    llm_daily_token_limit: int = 200_000

    # Correction des questions ouvertes : nombre de corrections LLM agrégées par médiane
    grading_samples: int = 3

    # RAG
    rag_top_k: int = 5
    # Seuil de pertinence du meilleur passage : en dessous, la question est jugée hors cours.
    # Calibré le 2026-12-11 sur 18 questions : 0,35. RECALIBRÉ le 2026-12-12 (phase 16, 60 messages) :
    # 10 questions du cours sur 40 étaient refusées ; hors cours ≤ 0,276, cours ≥ 0,318 sauf 4 → 0,30.
    rag_min_score: float = 0.30
    # Seuil des passages complémentaires ajoutés au contexte (après le meilleur).
    rag_context_min_score: float = 0.28

    # Authentification : clé de signature des jetons JWT (obligatoire, dans .env)
    jwt_secret_key: SecretStr | None = None
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120

    # Hugging Face : facultatif, uniquement pour télécharger des modèles du Hub (phase 15)
    hf_token: SecretStr | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
