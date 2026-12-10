"""Correction DÉTERMINISTE des QCM : aucune IA, résultat toujours identique et explicable.

Barème :
- une seule bonne réponse : tout ou rien ;
- plusieurs bonnes réponses : (bonnes cochées − mauvaises cochées) / nombre de bonnes,
  ramené à 0 au minimum (cocher toutes les cases ne rapporte donc rien).
"""

from app.ai.evaluation.schemas import GradeResult
from app.models.enums import GraderType


def grade_mcq(selected: list[str], correct: list[str], max_points: float, explanation: str) -> GradeResult:
    chosen, good = set(selected), set(correct)
    if len(good) == 1:
        ratio = 1.0 if chosen == good else 0.0
    else:
        ratio = max(0.0, (len(chosen & good) - len(chosen - good)) / len(good))
    score = round(ratio * max_points, 2)
    exact = chosen == good
    expected = ", ".join(sorted(good))

    if not chosen:
        feedback = f"Aucune réponse donnée. La bonne réponse était : {expected}."
        errors = ["question sans réponse"]
    elif exact:
        feedback = "Bonne réponse !"
        errors = []
    else:
        wrong = sorted(chosen - good)
        missed = sorted(good - chosen)
        errors = ([f"choix incorrect : {', '.join(wrong)}"] if wrong else []) + \
                 ([f"bonne réponse non cochée : {', '.join(missed)}"] if missed else [])
        feedback = f"Réponse incorrecte. La bonne réponse était : {expected}."

    return GradeResult(
        score=score, max_points=max_points, errors=errors,
        feedback=f"{feedback} {explanation}".strip(),
        grader=GraderType.DETERMINISTIC, is_correct=exact,
    )
