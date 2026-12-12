"""Classification d'intention PAR RÈGLES (mots-clés) : modèle de référence du module 1.

Le cahier des charges demande de commencer par un routage simple à base de règles, puis
de le comparer à un classifieur de Machine Learning. Ce module est aussi la solution de
secours si le modèle ML n'est pas disponible.

Les règles sont testées dans l'ordre : la première qui correspond l'emporte.
"""

import re
import unicodedata

INTENTS = [
    "CONCEPT_DEFINITION",
    "EXPLANATION",
    "EXERCISE_GENERATION",
    "ANSWER_CORRECTION",
    "COURSE_SUMMARY",
    "OTHER",
]


def normalize(text: str) -> str:
    """Minuscules, sans accents, apostrophes ni ponctuation (ex. « C'est un Résumé ! » → « c est un resume »)."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['’`]", " ", text)  # « c'est » → « c est » (les règles sont écrites sans apostrophe)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s?]", " ", text)).strip()


RULES: list[tuple[str, re.Pattern]] = [
    ("ANSWER_CORRECTION", re.compile(
        r"\b(corrige|corriger|verifie|est ce que (ma|mon) (reponse|code|solution)|c est (juste|bon|correct|faux)"
        r"|ai je raison|j ai (repondu|ecrit|mis|trouve)|ma reponse|ma solution|mon code)\b")),
    ("EXERCISE_GENERATION", re.compile(
        r"\b(qcm|quiz|exo|exos|exercice|exercices|teste moi|testes moi|interroge|pose moi|poser \d+ questions?"
        r"|m entrainer|entrainement|evalue mes)\b")),
    ("COURSE_SUMMARY", re.compile(
        r"\b(resume|resumer|resumes|synthese|recap|recapitule|fiche de revision|points cles|l essentiel"
        r"|idees principales|a retenir)\b")),
    ("CONCEPT_DEFINITION", re.compile(
        r"\b(c est quoi|c koi|c quoi|definition|definis|que signifie|que veut dire|qu est ce que|qu appelle t on"
        r"|que designe)\b")),
    ("EXPLANATION", re.compile(
        r"\b(comment|pourquoi|pk|explique|expliquer|difference|a quoi sert|en quoi|je comprends pas)\b")),
]


# Version 2 (ajoutée après l'analyse des erreurs de la phase 14) : salutations et remerciements purs.
# Le modèle ML, entraîné sur des messages générés commençant souvent par « Bonjour, … », classait
# « bonjour » comme une demande de résumé. Appliquée EN DERNIER : « bonjour, c'est quoi un tuple ? »
# reste une demande de définition.
GREETING = re.compile(r"^(bonjour|bonsoir|salut|coucou|hello|hey|merci|au revoir|a bientot|bonne (nuit|journee|soiree)"
                      r"|ok|okay|super|top|cool|parfait|d accord)\b")
GREETING_MAX_WORDS = 6
RULES_VERSION = 2


def match_rules(text: str) -> str | None:
    """Intention de la première règle qui se déclenche, ou None si aucun mot-clé n'est trouvé."""
    t = normalize(text)
    for intent, pattern in RULES:
        if pattern.search(t):
            return intent
    if GREETING.search(t) and len(t.split()) <= GREETING_MAX_WORDS:
        return "OTHER"
    return None


def classify_by_rules(text: str) -> str:
    """Règles seules : « OTHER » par défaut quand aucune règle ne se déclenche."""
    return match_rules(text) or "OTHER"
