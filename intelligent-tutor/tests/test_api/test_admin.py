"""Administration : gestion des comptes (admin) et suivi des étudiants (admin + enseignant)."""

import json

from sqlalchemy import select

from app.models import Role, User
from app.models.enums import RoleName
from tests.test_api.conftest import register_and_login

GENERATE = {"subject": "python", "chapter": "poo", "exercise_type": "mcq", "difficulty": "easy", "n_questions": 2}


def _with_role(client, db, email: str, role: RoleName) -> tuple[dict, User]:
    """Inscrit un compte puis lui donne le rôle demandé (comme le ferait un administrateur)."""
    h = register_and_login(client, email)
    user = db.scalar(select(User).where(User.email == email))
    user.role_id = db.scalar(select(Role.id).where(Role.name == role))
    db.commit()
    return h, user


def _login(client, email: str, password: str):
    return client.post("/api/auth/login", data={"username": email, "password": password})


def _student_with_attempt(client) -> tuple[str, str]:
    """Un étudiant fait un QCM de 2 questions (1 juste sur 2) ; renvoie (id étudiant, id tentative)."""
    h = register_and_login(client, "eleve@emsi.ma")
    ex = client.post("/api/exercises/generate", json=GENERATE, headers=h).json()
    q1, q2 = ex["questions"]
    sub = {"answers": [{"question_id": q1["id"], "choice_ids": ["A"]}, {"question_id": q2["id"], "choice_ids": ["B"]}]}
    attempt = client.post(f"/api/exercises/{ex['id']}/submit", json=sub, headers=h).json()
    return client.get("/api/auth/me", headers=h).json()["id"], attempt["attempt_id"]


# ---------------- Droits d'accès ----------------


def test_student_cannot_use_any_admin_route(client):
    h = register_and_login(client)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    assert client.get("/api/admin/students", headers=h).status_code == 403
    assert client.get(f"/api/admin/students/{uid}", headers=h).status_code == 403
    assert client.post("/api/admin/users", json={}, headers=h).status_code == 403
    assert client.patch(f"/api/admin/users/{uid}", json={"role": "admin"}, headers=h).status_code == 403
    assert client.put(f"/api/admin/users/{uid}/password", json={"new_password": "Nouveau123"},
                      headers=h).status_code == 403


def test_teacher_can_follow_students_but_not_manage_accounts(client, db):
    student_id, attempt_id = _student_with_attempt(client)
    h, _ = _with_role(client, db, "prof@emsi.ma", RoleName.TEACHER)
    assert client.get("/api/admin/students", headers=h).status_code == 200
    assert client.get(f"/api/admin/students/{student_id}", headers=h).status_code == 200
    assert client.get(f"/api/admin/attempts/{attempt_id}", headers=h).status_code == 200
    assert client.get("/api/admin/users", headers=h).status_code == 403
    assert client.put(f"/api/admin/users/{student_id}/password", json={"new_password": "Nouveau123"},
                      headers=h).status_code == 403


# ---------------- Gestion des comptes ----------------


def test_admin_creates_teacher_account_who_can_log_in(client, db):
    h, _ = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)
    r = client.post("/api/admin/users", headers=h, json={"email": "Prof.Nouveau@emsi.ma", "full_name": " Prof Nouveau ",
                                                         "password": "Bienvenue2026", "role": "teacher"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["email"] == "prof.nouveau@emsi.ma" and body["role"] == "teacher" and body["full_name"] == "Prof Nouveau"
    assert "password" not in json.dumps(body)
    assert _login(client, "prof.nouveau@emsi.ma", "Bienvenue2026").status_code == 200
    # même email → conflit ; mot de passe faible → 422
    dup = {"email": "prof.nouveau@emsi.ma", "full_name": "X Y", "password": "Bienvenue2026"}
    assert client.post("/api/admin/users", headers=h, json=dup).status_code == 409
    weak = {"email": "faible@emsi.ma", "full_name": "X Y", "password": "court"}
    assert client.post("/api/admin/users", headers=h, json=weak).status_code == 422


def test_admin_sets_new_password(client, db):
    h, _ = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)
    register_and_login(client, "oubli@emsi.ma", "AncienMdp1")
    uid = db.scalar(select(User.id).where(User.email == "oubli@emsi.ma"))
    r = client.put(f"/api/admin/users/{uid}/password", json={"new_password": "NouveauMdp2"}, headers=h)
    assert r.status_code == 204
    assert _login(client, "oubli@emsi.ma", "AncienMdp1").status_code == 401
    assert _login(client, "oubli@emsi.ma", "NouveauMdp2").status_code == 200
    assert client.put(f"/api/admin/users/{uid}/password", json={"new_password": "123"}, headers=h).status_code == 422


def test_admin_updates_and_deactivates_account(client, db):
    h, _ = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)
    hs = register_and_login(client, "modif@emsi.ma")
    uid = db.scalar(select(User.id).where(User.email == "modif@emsi.ma"))
    r = client.patch(f"/api/admin/users/{uid}", json={"full_name": "Nom Corrigé", "role": "teacher"}, headers=h)
    assert r.status_code == 200 and r.json()["full_name"] == "Nom Corrigé" and r.json()["role"] == "teacher"
    # désactivé : le jeton déjà émis est refusé et la connexion aussi
    r = client.patch(f"/api/admin/users/{uid}", json={"is_active": False}, headers=h)
    assert r.status_code == 200 and r.json()["is_active"] is False
    assert client.get("/api/auth/me", headers=hs).status_code == 401
    assert _login(client, "modif@emsi.ma", "MotDePasse1").status_code == 401
    # réactivé
    client.patch(f"/api/admin/users/{uid}", json={"is_active": True}, headers=h)
    assert _login(client, "modif@emsi.ma", "MotDePasse1").status_code == 200


def test_admin_cannot_lock_himself_out(client, db):
    h, admin = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)
    assert client.patch(f"/api/admin/users/{admin.id}", json={"is_active": False}, headers=h).status_code == 400
    assert client.patch(f"/api/admin/users/{admin.id}", json={"role": "student"}, headers=h).status_code == 400
    assert client.get("/api/admin/users", headers=h).status_code == 200


def test_update_rejects_email_taken_and_unknown_user(client, db):
    h, _ = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)
    register_and_login(client, "un@emsi.ma")
    uid = db.scalar(select(User.id).where(User.email == "un@emsi.ma"))
    assert client.patch(f"/api/admin/users/{uid}", json={"email": "ADMIN-test@emsi.ma"}, headers=h).status_code == 409
    unknown = "00000000-0000-0000-0000-000000000000"
    assert client.patch(f"/api/admin/users/{unknown}", json={"full_name": "Abc"}, headers=h).status_code == 404


# ---------------- Suivi des étudiants ----------------


def test_admin_sees_scores_and_progress_of_each_student(client, db):
    student_id, attempt_id = _student_with_attempt(client)
    h, admin = _with_role(client, db, "admin-test@emsi.ma", RoleName.ADMIN)

    listing = client.get("/api/admin/students", headers=h).json()
    row = next(s for s in listing if s["id"] == student_id)
    assert row["attempts"] == 1 and row["average_score"] == 50.0 and row["last_activity"] is not None
    assert all(s["role"] == "student" for s in listing)

    detail = client.get(f"/api/admin/students/{student_id}", headers=h).json()
    assert detail["overview"]["attempts"] == 1 and detail["overview"]["average_score"] == 50.0
    assert detail["chapters"][0]["chapter_slug"] == "poo"

    correction = client.get(f"/api/admin/attempts/{attempt_id}", headers=h).json()
    assert correction["percentage"] == 50.0 and len(correction["results"]) == 2

    # un compte non étudiant n'a pas de fiche de suivi
    assert client.get(f"/api/admin/students/{admin.id}", headers=h).status_code == 404
