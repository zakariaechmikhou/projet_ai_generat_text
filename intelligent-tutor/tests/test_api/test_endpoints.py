"""Tests des routes de l'API (authentification, droits, chat, exercices, correction, admin)."""

import json

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models import Role, User
from app.models.enums import RoleName
from tests.test_api.conftest import register_and_login

# ---------------- Authentification ----------------


def test_register_login_me(client):
    headers = register_and_login(client)
    me = client.get("/api/auth/me", headers=headers).json()
    assert me["email"] == "sara@emsi.ma" and me["role"] == "student"
    assert "password" not in json.dumps(me)


def test_password_is_hashed_not_stored_in_clear(client, db):
    register_and_login(client, "hash@emsi.ma", "Secret123")
    user = db.scalar(select(User).where(User.email == "hash@emsi.ma"))
    assert user.password_hash.startswith("$argon2") and "Secret123" not in user.password_hash


def test_duplicate_email_is_rejected_case_insensitive(client):
    register_and_login(client, "dup@emsi.ma")
    r = client.post("/api/auth/register", json={"email": "DUP@emsi.ma", "password": "Autre1234", "full_name": "X Y"})
    assert r.status_code == 409


@pytest.mark.parametrize("password", ["court1", "sanschiffre", "12345678"])
def test_weak_passwords_are_rejected(client, password):
    r = client.post("/api/auth/register", json={"email": "w@emsi.ma", "password": password, "full_name": "W W"})
    assert r.status_code == 422


def test_wrong_password_and_unknown_email_give_same_error(client):
    register_and_login(client)
    wrong = client.post("/api/auth/login", data={"username": "sara@emsi.ma", "password": "Mauvais99"})
    unknown = client.post("/api/auth/login", data={"username": "inconnu@emsi.ma", "password": "Mauvais99"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer jeton.bidon.invalide"}])
def test_protected_routes_require_valid_token(client, headers):
    for path in ("/api/auth/me", "/api/subjects", "/api/chat/history", "/api/exercises"):
        assert client.get(path, headers=headers).status_code == 401, path


def test_expired_token_is_rejected(client, db):
    register_and_login(client)
    user = db.scalar(select(User).where(User.email == "sara@emsi.ma"))
    token = create_access_token(user.id, "student", expires_minutes=-1)
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401 and "expirée" in r.json()["detail"]


# ---------------- Matières ----------------


def test_subjects_and_chapters(client):
    h = register_and_login(client)
    subjects = client.get("/api/subjects", headers=h).json()
    assert len(subjects) == 5 and all(s["chapter_count"] == 5 for s in subjects)
    python = next(s for s in subjects if s["slug"] == "python")
    chapters = client.get(f"/api/subjects/{python['id']}/chapters", headers=h).json()
    assert [c["position"] for c in chapters] == [1, 2, 3, 4, 5] and chapters[0]["concepts"]
    assert client.get("/api/subjects/9999/chapters", headers=h).status_code == 404


# ---------------- Chat ----------------


def test_chat_creates_conversation_and_keeps_history(client):
    h = register_and_login(client)
    first = client.post("/api/chat", json={"message": "Qu'est-ce qu'une classe python ?"}, headers=h).json()
    assert first["grounded"] and first["sources"][0]["section"] == "Classes et objets"
    conv_id = first["conversation_id"]
    client.post("/api/chat", json={"message": "Et un objet python ?", "conversation_id": conv_id}, headers=h)

    history = client.get("/api/chat/history", headers=h).json()
    assert len(history) == 1 and history[0]["message_count"] == 4
    detail = client.get(f"/api/chat/conversations/{conv_id}", headers=h).json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant", "user", "assistant"]


def test_conversation_of_another_student_is_hidden(client):
    h1 = register_and_login(client, "a@emsi.ma")
    conv_id = client.post("/api/chat", json={"message": "classe python ?"}, headers=h1).json()["conversation_id"]
    h2 = register_and_login(client, "b@emsi.ma")
    assert client.get(f"/api/chat/conversations/{conv_id}", headers=h2).status_code == 404
    r = client.post("/api/chat", json={"message": "suite", "conversation_id": conv_id}, headers=h2)
    assert r.status_code == 404


def test_quota_exceeded_returns_429(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_daily_request_limit", 1)
    h = register_and_login(client)
    assert client.post("/api/chat", json={"message": "classe python ?"}, headers=h).status_code == 200
    r = client.post("/api/chat", json={"message": "classe python ?"}, headers=h)
    assert r.status_code == 429 and "Limite quotidienne" in r.json()["detail"]


# ---------------- Exercices et correction ----------------

GENERATE = {"subject": "python", "chapter": "poo", "exercise_type": "mcq", "difficulty": "easy", "n_questions": 2}


def test_generate_returns_exercise_without_answers(client):
    h = register_and_login(client)
    r = client.post("/api/exercises/generate", json=GENERATE, headers=h)
    assert r.status_code == 201
    body = json.dumps(r.json(), ensure_ascii=False)
    for forbidden in ("correct", "explanation", "rubric", "reference"):
        assert forbidden not in body, forbidden
    assert len(r.json()["questions"]) == 2


def test_full_exercise_flow(client):
    h = register_and_login(client)
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h).json()
    q1, q2 = ex["questions"]
    submission = {"answers": [{"question_id": q1["id"], "choice_ids": ["A"]},
                              {"question_id": q2["id"], "choice_ids": ["B"]}]}
    result = client.post(f"/api/exercises/{ex['id']}/submit", json=submission, headers=h).json()
    assert result["total_score"] == 1 and result["percentage"] == 50.0
    assert result["results"][0]["question"]["correct_answer"] == {"choice_ids": ["A"]}   # révélée APRÈS

    again = client.get(f"/api/correction/{result['attempt_id']}", headers=h).json()
    assert again["total_score"] == 1
    listing = client.get("/api/exercises", headers=h).json()
    assert listing[0]["attempt_count"] == 1 and listing[0]["best_percentage"] == 50.0


def test_exercise_of_another_student_is_hidden(client):
    h1 = register_and_login(client, "a@emsi.ma")
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h1).json()
    h2 = register_and_login(client, "b@emsi.ma")
    assert client.get(f"/api/exercises/{ex['id']}", headers=h2).status_code == 404
    r = client.post(f"/api/exercises/{ex['id']}/submit", json={"answers": []}, headers=h2)
    assert r.status_code == 404


def test_invalid_requests(client):
    h = register_and_login(client)
    assert client.post("/api/exercises/generate", json={**GENERATE, "n_questions": 50}, headers=h).status_code == 422
    r = client.post("/api/exercises/generate", json={**GENERATE, "chapter": "inexistant"}, headers=h)
    assert r.status_code == 404
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h).json()
    bad = {"answers": [{"question_id": ex["questions"][0]["id"], "choice_ids": ["Z"]}]}
    assert client.post(f"/api/exercises/{ex['id']}/submit", json=bad, headers=h).status_code == 400


# ---------------- Administration (rôles) ----------------


def test_admin_routes_are_forbidden_to_students(client):
    h = register_and_login(client)
    assert client.get("/api/admin/users", headers=h).status_code == 403
    assert client.get("/api/admin/llm-usage", headers=h).status_code == 403


def test_admin_can_list_users_and_usage(client, db):
    # email propre aux tests (admin@emsi.ma peut exister dans la base de développement)
    h = register_and_login(client, "admin-test@emsi.ma")
    user = db.scalar(select(User).where(User.email == "admin-test@emsi.ma"))
    user.role_id = db.scalar(select(Role.id).where(Role.name == RoleName.ADMIN))
    db.commit()
    client.post("/api/chat", json={"message": "classe python ?"}, headers=h)
    assert any(u["email"] == "admin-test@emsi.ma" for u in client.get("/api/admin/users", headers=h).json())
    usage = client.get("/api/admin/llm-usage", headers=h).json()
    assert any(row["feature"] == "chat" and row["calls"] >= 1 for row in usage)


def test_chapter_detail_returns_course_content(client, db):
    from app.models import Chapter, Document
    h = register_and_login(client)
    chapter = db.scalar(select(Chapter).where(Chapter.slug == "poo"))
    if db.scalar(select(Document).where(Document.chapter_id == chapter.id)) is None:
        db.add(Document(chapter_id=chapter.id, file_path="python/04-poo.md", title="POO", content_hash="x"))
        db.flush()
    detail = client.get(f"/api/chapters/{chapter.id}", headers=h).json()
    assert detail["subject_slug"] == "python" and detail["level"] == "intermediaire"
    assert "## Héritage" in detail["content"] and "Héritage" in detail["sections"]
    assert not detail["content"].startswith("---")          # en-tête YAML retiré
    assert client.get("/api/chapters/999999", headers=h).status_code == 404


# ---------------- Progression (phase 13) ----------------


def test_progress_endpoints_after_an_attempt(client):
    h = register_and_login(client)
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h).json()
    answers = {"answers": [{"question_id": q["id"], "choice_ids": ["B"]} for q in ex["questions"]]}
    client.post(f"/api/exercises/{ex['id']}/submit", json=answers, headers=h)

    ov = client.get("/api/progress", headers=h).json()
    assert ov["attempts"] == 1 and ov["chapters_started"] == 1 and ov["to_improve"][0]["chapter_slug"] == "poo"
    chapters = client.get("/api/progress/chapters", headers=h).json()
    assert chapters[0]["status"] == "a_retravailler"
    assert len(client.get("/api/progress/chapters?all_chapters=true", headers=h).json()) == 25
    subjects = client.get("/api/progress/subjects", headers=h).json()
    assert next(s for s in subjects if s["subject_slug"] == "python")["chapters_started"] == 1

    recs = client.get("/api/recommendations", headers=h).json()
    assert recs and recs[0]["chapter_slug"] == "poo"
    assert client.post(f"/api/recommendations/{recs[0]['id']}/done", headers=h).status_code == 204
    assert all(r["id"] != recs[0]["id"] for r in client.get("/api/recommendations", headers=h).json())

    # le chat adapte le niveau à la maîtrise (chapitre à retravailler → débutant)
    chat = client.post("/api/chat", json={"message": "classe python ?", "subject": "python", "chapter": "poo"}, headers=h).json()
    assert chat["level_used"] == "debutant"


def test_progress_is_private(client):
    h1 = register_and_login(client, "a@emsi.ma")
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h1).json()
    client.post(f"/api/exercises/{ex['id']}/submit", json={"answers": []}, headers=h1)
    rec_id = client.get("/api/recommendations", headers=h1).json()[0]["id"]
    h2 = register_and_login(client, "b@emsi.ma")
    assert client.get("/api/progress", headers=h2).json()["attempts"] == 0
    assert client.get("/api/recommendations", headers=h2).json() == []
    assert client.post(f"/api/recommendations/{rec_id}/done", headers=h2).status_code == 404


# ----- Phase 14 : intention dans le chat -----

def test_chat_returns_and_stores_intent(client, db):
    from app.models import Message
    h = register_and_login(client)
    r = client.post("/api/chat", json={"message": "c'est quoi une classe python ?"}, headers=h).json()
    assert r["intent"] == "CONCEPT_DEFINITION" and r["intent_method"] == "rules" and r["mode"] == "grounded"
    stored = db.scalar(select(Message).where(Message.content == "c'est quoi une classe python ?"))
    assert stored.intent == "CONCEPT_DEFINITION"
