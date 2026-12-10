"""Génère un exercice en ligne de commande et affiche la vue ÉTUDIANT (sans les réponses).

Usage (backend, venv activé, Docker lancé, cours indexés) :
    python -m scripts.generate_exercise --subject python --chapter poo
    python -m scripts.generate_exercise --subject nlp --chapter transformers --type open --difficulty hard -n 2
    python -m scripts.generate_exercise --subject python --chapter poo --show-answers   # vue enseignant

L'authentification arrive en phase 11 : en attendant, l'exercice est attribué à un
compte de démonstration (demo@tuteur.local), créé si besoin, sans mot de passe utilisable.
"""

import argparse
import textwrap

from sqlalchemy import select

from app.ai.exercises.schemas import ExerciseRequest, ExerciseType
from app.ai.llm.nvidia import get_llm_provider
from app.ai.rag.vector_store import get_vector_store
from app.database.session import SessionLocal
from app.models import Role, User
from app.models.enums import Difficulty, RoleName
from app.services.exercise_service import generate_exercise, get_exercise_public, get_questions_with_keys

DEMO_EMAIL = "demo@tuteur.local"


def get_demo_user(db) -> User:
    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        role = db.scalar(select(Role).where(Role.name == RoleName.STUDENT))
        # "!" n'est le hachage d'aucun mot de passe : ce compte ne peut pas se connecter
        user = User(email=DEMO_EMAIL, password_hash="!", full_name="Étudiant de démonstration", role_id=role.id)
        db.add(user)
        db.commit()
    return user


def wrap(text: str, indent: str = "   ") -> str:
    """Indente le texte en conservant les retours à la ligne (indispensable pour le code)."""
    lines = []
    for line in text.split("\n"):
        lines.append(textwrap.fill(line, width=100, initial_indent=indent, subsequent_indent=indent,
                                   replace_whitespace=False, drop_whitespace=False) if line.strip() else "")
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="Générer un exercice")
    p.add_argument("--subject", required=True)
    p.add_argument("--chapter", required=True)
    p.add_argument("--type", choices=[t.value for t in ExerciseType], default="mcq")
    p.add_argument("--difficulty", choices=[d.value for d in Difficulty], default="medium")
    p.add_argument("-n", type=int, default=3)
    p.add_argument("--show-answers", action="store_true", help="afficher aussi les réponses (vue enseignant)")
    a = p.parse_args()

    request = ExerciseRequest(subject=a.subject, chapter=a.chapter, exercise_type=ExerciseType(a.type),
                              difficulty=Difficulty(a.difficulty), n_questions=a.n)
    with SessionLocal() as db:
        user = get_demo_user(db)
        exercise, result = generate_exercise(db, user, request, get_vector_store(), get_llm_provider())
        public = get_exercise_public(db, exercise.id, user.id)
        keys = get_questions_with_keys(db, exercise.id, user.id) if a.show_answers else []

    print(f"📝 {public.title}  —  {public.chapter_title} | niveau {public.difficulty.value} | "
          f"{len(public.questions)} question(s), {public.total_points:g} point(s)")
    print(f"   id : {public.id}\n")
    for q in public.questions:
        print(f"Q{q.position}. [{q.skill}] ({q.max_points:g} pt)")
        print(wrap(q.statement))
        for c in q.choices or []:
            print(wrap(f"{c.id}. {c.text}", "      "))
        print()
    if keys:
        print("═" * 40 + " RÉPONSES (vue enseignant) " + "═" * 40)
        for k in keys:
            answer = ", ".join(k.correct_answer["choice_ids"]) if "choice_ids" in k.correct_answer else k.correct_answer["text"]
            print(f"Q{k.position}. Réponse : {answer if len(answer) < 80 else ''}")
            if len(answer) >= 80:
                print(wrap(answer))
            for c in k.rubric or []:
                print(wrap(f"• {c['criterion']} ({c['points']:g} pt) : {c['description']}", "      "))
            if k.explanation != k.correct_answer.get("text"):   # évite de répéter la réponse de référence
                print(wrap("Explication : " + k.explanation))
            print(wrap("Sources : " + "; ".join(f"[{r['number']}] {r['section']}" for r in k.references or [])))
            print()
    print(f"ℹ️ modèle {result.model} | {result.attempts} essai(s) | {result.latency_s:.1f} s | "
          f"tokens {result.prompt_tokens} entrée, {result.completion_tokens} sortie | {len(result.chunks)} extraits du chapitre")


if __name__ == "__main__":
    main()
