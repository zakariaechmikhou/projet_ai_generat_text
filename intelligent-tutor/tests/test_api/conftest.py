"""Client de test de l'API : vraie application FastAPI, dépendances remplacées par des doublures.

- base PostgreSQL de test (transaction annulée à la fin) ;
- Qdrant en mémoire, contenant 2 passages du chapitre python/poo ;
- faux embeddings ; faux LLM qui répond selon le rôle demandé (tuteur, enseignant, correcteur).
"""

import json
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.llm.base import LLMProvider, LLMResponse
from app.ai.rag.chunker import Chunk
from app.api import deps
from app.core.rate_limit import login_throttle
from app.main import app
from scripts.seed import seed
from tests.test_rag.fakes import FakeEmbeddingProvider, memory_store

CONCEPT = "Classes et objets"


def mcq_json(n: int = 2) -> str:
    q = {"question_type": "mcq", "statement": "Qu'est-ce qu'une classe en Python ?",
         "choices": [{"id": "A", "text": "Un modèle d'objets"}, {"id": "B", "text": "Une variable"},
                     {"id": "C", "text": "Un module"}, {"id": "D", "text": "Une boucle"}],
         "correct_choice_ids": ["A"], "explanation": "Une classe est un modèle pour créer des objets.",
         "skill": CONCEPT, "source_numbers": [1]}
    return json.dumps({"title": "QCM POO", "questions": [q] * n}, ensure_ascii=False)


class RoleAwareLLM(LLMProvider):
    """Répond comme un tuteur, un rédacteur d'exercices ou un correcteur selon le prompt système."""

    model_name = "fake-llm"

    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, messages, temperature=0.2, max_tokens=800):
        system = messages[0].content
        if "correcteur" in system:
            kind, content = "grading", json.dumps({"criteria": [], "errors": [], "feedback": "Commentaire.",
                                                   "improvement": "Piste."})
        elif "enseignant expert" in system:
            kind, content = "exercise", mcq_json()
        else:
            kind, content = "chat", "Une classe est un modèle pour créer des objets [1]."
        self.calls.append(kind)
        return LLMResponse(content=content, model=self.model_name, prompt_tokens=50, completion_tokens=20, latency_s=0.01)


@pytest.fixture
def fake_llm() -> RoleAwareLLM:
    return RoleAwareLLM()


@pytest.fixture
def client(db: Session, fake_llm):
    seed(db)
    store, embedder = memory_store(), FakeEmbeddingProvider()
    store.ensure_collection()
    chunks = [Chunk(id=str(uuid.uuid4()), text=f"Programmation orientée objet > {s}\n\n{t}", subject="python",
                    chapter="poo", chapter_title="Programmation orientée objet", section=s, chunk_index=i, part=1,
                    source_path="python/04-poo.md", content_hash="h")
              for i, (s, t) in enumerate([("Classes et objets", "Une classe est un modèle pour créer des objets python"),
                                          ("Héritage", "L'héritage réutilise le code d'une classe parente")])]
    store.upsert_chunks(chunks, embedder.embed_passages([c.text for c in chunks]))

    app.dependency_overrides[deps.get_db] = lambda: db
    app.dependency_overrides[deps.get_store] = lambda: store
    app.dependency_overrides[deps.get_embedder] = lambda: embedder
    app.dependency_overrides[deps.get_llm] = lambda: fake_llm
    login_throttle.reset()  # compteur anti-force brute en mémoire : chaque test repart de zéro
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register_and_login(client: TestClient, email: str = "sara@emsi.ma", password: str = "MotDePasse1") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": password, "full_name": "Sara Test"})
    assert r.status_code == 201, r.text
    token = client.post("/api/auth/login", data={"username": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
