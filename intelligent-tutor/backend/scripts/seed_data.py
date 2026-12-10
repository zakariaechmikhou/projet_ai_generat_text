"""Données de référence initiales : rôles, matières et chapitres.

Pour ajouter une matière ou un chapitre : l'ajouter ici puis relancer
`python -m scripts.seed` (le script est idempotent).
Les notions (concepts) seront ajoutées en phase 4 avec la base documentaire.
"""

ROLES = {
    "student": "Étudiant : chat, exercices, suivi de sa progression",
    "teacher": "Enseignant : gestion des contenus et suivi des étudiants",
    "admin": "Administrateur : gestion de la plateforme",
}

# slug matière -> (nom, description, [(slug chapitre, titre), ...])
SUBJECTS: dict[str, tuple[str, str, list[tuple[str, str]]]] = {
    "python": (
        "Python",
        "Les bases de la programmation en Python.",
        [
            ("introduction-python", "Introduction et syntaxe de base"),
            ("types-structures", "Types et structures de données"),
            ("fonctions-modules", "Fonctions et modules"),
            ("poo", "Programmation orientée objet"),
            ("fichiers-exceptions", "Fichiers et gestion des exceptions"),
        ],
    ),
    "machine-learning": (
        "Machine Learning",
        "Apprentissage supervisé et non supervisé.",
        [
            ("introduction-ml", "Introduction au Machine Learning"),
            ("regression", "Régression"),
            ("classification", "Classification"),
            ("evaluation-modeles", "Évaluation et validation des modèles"),
            ("non-supervise", "Apprentissage non supervisé"),
        ],
    ),
    "deep-learning": (
        "Deep Learning",
        "Réseaux de neurones et architectures profondes.",
        [
            ("reseaux-neurones", "Réseaux de neurones et perceptron"),
            ("retropropagation", "Rétropropagation et optimisation"),
            ("cnn", "Réseaux convolutifs (CNN)"),
            ("rnn-lstm", "Réseaux récurrents (RNN, LSTM)"),
            ("regularisation", "Régularisation et bonnes pratiques"),
        ],
    ),
    "nlp": (
        "NLP",
        "Traitement automatique du langage naturel.",
        [
            ("pretraitement", "Prétraitement du texte"),
            ("representation-texte", "Représentation du texte (BoW, TF-IDF)"),
            ("word-embeddings", "Word embeddings"),
            ("transformers", "Transformers et mécanisme d'attention"),
            ("applications-nlp", "Applications : classification, NER, RAG"),
        ],
    ),
    "intelligence-artificielle": (
        "Intelligence Artificielle",
        "Fondements de l'intelligence artificielle.",
        [
            ("introduction-ia", "Introduction à l'IA"),
            ("recherche", "Résolution de problèmes par recherche"),
            ("logique", "Représentation des connaissances et logique"),
            ("agents", "Agents intelligents"),
            ("ethique", "Éthique et IA responsable"),
        ],
    ),
}
