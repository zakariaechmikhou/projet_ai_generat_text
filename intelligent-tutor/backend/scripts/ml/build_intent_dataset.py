"""Construit le jeu d'ENTRAÎNEMENT du classifieur d'intentions, en le faisant générer par le LLM.

Jeu SEMI-SYNTHÉTIQUE (à présenter comme tel) :
- le LLM reçoit uniquement la DÉFINITION de chaque intention, une matière et un style d'écriture ;
- il ne voit JAMAIS le jeu de test (datasets/intents/test.csv, écrit à la main séparément) ;
- les doublons, et toute phrase identique à une phrase du test, sont retirés (pas de fuite).

Usage (backend, venv activé) :  python -m scripts.ml.build_intent_dataset
Sortie : datasets/intents/train.csv (text, label, source)
"""

import csv
import itertools
import random
from pathlib import Path

from pydantic import BaseModel, Field

from app.ai.llm.base import ChatMessage
from app.ai.llm.nvidia import get_llm_provider
from app.ai.llm.structured import StructuredOutputError, generate_structured
from app.ai.nlp.intent_rules import normalize

DATASET_DIR = Path(__file__).resolve().parents[3] / "datasets" / "intents"
SEED = 7

DEFINITIONS = {
    "CONCEPT_DEFINITION": "L'étudiant demande la DÉFINITION d'une notion (ce qu'est quelque chose, ce que signifie un terme), "
                          "sans demander d'explication détaillée de fonctionnement.",
    "EXPLANATION": "L'étudiant demande une EXPLICATION : comment quelque chose fonctionne, pourquoi, à quoi ça sert, "
                   "la différence entre deux notions, ou dit qu'il ne comprend pas quelque chose.",
    "EXERCISE_GENERATION": "L'étudiant demande qu'on lui DONNE UN EXERCICE, un QCM, un quiz, des questions pour s'entraîner "
                           "ou qu'on le teste / l'interroge sur un sujet.",
    "ANSWER_CORRECTION": "L'étudiant soumet SA PROPRE réponse, son code ou son raisonnement, et demande si c'est juste "
                         "ou demande qu'on le corrige.",
    "COURSE_SUMMARY": "L'étudiant demande un RÉSUMÉ, une synthèse, un récapitulatif, une fiche de révision ou les points "
                      "clés d'un chapitre ou d'un cours.",
    "OTHER": "Message qui n'est PAS une demande sur le cours : salutation, remerciement, au revoir, bavardage, question "
             "hors sujet (sport, météo, cuisine, actualité…), question sur le fonctionnement du site ou sur l'assistant.",
}
SUBJECTS = ["Python", "Machine Learning", "Deep Learning", "NLP", "Intelligence Artificielle (recherche, logique, agents, éthique)"]
STYLES = [
    "très familier, comme sur une messagerie, avec abréviations (stp, pk, c koi, exo) et sans majuscules",
    "correct et poli, phrases complètes",
    "court et direct, quelques mots seulement",
    "avec des fautes d'orthographe et de frappe réalistes",
    "anxieux à l'approche d'un examen, avec un peu de contexte",
]
PER_CALL = 12


class Questions(BaseModel):
    questions: list[str] = Field(min_length=8, max_length=16)


def generate() -> list[dict]:
    llm = get_llm_provider()
    rng = random.Random(SEED)
    rows: list[dict] = []
    for intent, definition in DEFINITIONS.items():
        combos = list(itertools.product(SUBJECTS, STYLES))
        rng.shuffle(combos)
        for subject, style in combos[:7]:  # 7 appels × 12 ≈ 84 questions par intention avant dédoublonnage
            topic = "n'importe quel sujet de la vie courante" if intent == "OTHER" else f"la matière {subject}"
            messages = [
                ChatMessage(role="system", content="Tu crées des données d'entraînement réalistes pour un classifieur "
                                                    "d'intentions d'un tuteur pédagogique en français."),
                ChatMessage(role="user", content=(
                    f"Écris {PER_CALL} messages différents qu'un étudiant ingénieur pourrait envoyer au tuteur.\n"
                    f"Intention à illustrer : {definition}\n"
                    f"Sujet : {topic}.\nStyle : {style}.\n"
                    "Varie le vocabulaire, la longueur et la tournure ; n'écris QUE des messages de cette intention."
                )),
            ]
            try:
                result = generate_structured(llm, messages, Questions, temperature=0.9, max_tokens=1200)
                rows += [{"text": q.strip(), "label": intent, "source": "llm-generated"} for q in result.value.questions]
                print(f"{intent:20s} {subject[:18]:18s} +{len(result.value.questions)}")
            except StructuredOutputError as exc:
                print(f"{intent:20s} {subject[:18]:18s} ÉCHEC : {exc}")
    return rows


def main() -> None:
    rows = generate()
    test_texts = {normalize(r["text"]) for r in csv.DictReader((DATASET_DIR / "test.csv").open(encoding="utf-8"))}
    seen, kept, removed_dup, removed_test = set(), [], 0, 0
    for r in rows:
        key = normalize(r["text"])
        if not key:
            continue
        if key in test_texts:
            removed_test += 1
        elif key in seen:
            removed_dup += 1
        else:
            seen.add(key)
            kept.append(r)
    with (DATASET_DIR / "train.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "source"])
        w.writeheader()
        w.writerows(kept)
    counts = {i: sum(r["label"] == i for r in kept) for i in DEFINITIONS}
    print(f"\nGénérées : {len(rows)} | doublons retirés : {removed_dup} | identiques au test retirées : {removed_test}")
    print(f"Conservées : {len(kept)} → {counts}")


if __name__ == "__main__":
    main()
