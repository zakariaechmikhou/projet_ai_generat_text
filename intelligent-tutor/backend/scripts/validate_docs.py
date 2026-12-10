"""Vérifie la qualité et la cohérence de la base documentaire.

Usage (depuis le dossier backend, venv activé) :
    python -m scripts.validate_docs

Contrôles :
- en-tête YAML valide (matière, chapitre, niveau, notions…)
- dossier = slug de la matière, nom de fichier = NN-<slug chapitre>.md
- la matière et le chapitre existent dans seed_data.py
- au moins 3 sections "##", dont un "Résumé"
- pas deux fichiers pour le même chapitre
Code de sortie 1 si une erreur est trouvée (utilisable en CI).
"""

import sys

from app.ai.rag.loader import DocumentError, iter_document_paths, load_document
from scripts.seed_data import SUBJECTS

MIN_SECTIONS = 3


def validate() -> tuple[list[str], list[str], int]:
    errors: list[str] = []
    warnings: list[str] = []
    seen: dict[tuple[str, str], str] = {}
    paths = iter_document_paths()

    for path in paths:
        try:
            doc = load_document(path)
        except DocumentError as exc:
            errors.append(str(exc))
            continue

        m, name = doc.meta, path.name
        if path.parent.name != m.subject:
            errors.append(f"{name} : dans le dossier '{path.parent.name}' mais subject='{m.subject}'")
        if m.subject not in SUBJECTS:
            errors.append(f"{name} : matière '{m.subject}' absente de seed_data.py")
            continue

        chapters = dict(SUBJECTS[m.subject][2])
        chapter_slugs = list(chapters)
        if m.chapter not in chapters:
            errors.append(f"{name} : chapitre '{m.chapter}' absent de seed_data.py pour '{m.subject}'")
        else:
            expected = f"{chapter_slugs.index(m.chapter) + 1:02d}-{m.chapter}.md"
            if name != expected:
                errors.append(f"{name} : nom attendu '{expected}'")
            if m.title != chapters[m.chapter]:
                warnings.append(f"{name} : titre différent de seed_data.py ('{chapters[m.chapter]}')")

        key = (m.subject, m.chapter)
        if key in seen:
            errors.append(f"{name} : chapitre déjà couvert par {seen[key]}")
        seen[key] = name

        if len(doc.sections) < MIN_SECTIONS:
            errors.append(f"{name} : seulement {len(doc.sections)} sections '##' (min {MIN_SECTIONS})")
        if not any(s.strip().lower().startswith("résumé") for s in doc.sections):
            warnings.append(f"{name} : pas de section '## Résumé'")
        if not m.reviewed:
            warnings.append(f"{name} : pas encore relu (reviewed: false)")

    return errors, warnings, len(paths)


def coverage() -> list[str]:
    """Chapitres de seed_data.py sans document (information, pas une erreur)."""
    covered = set()
    for path in iter_document_paths():
        try:
            doc = load_document(path)
            covered.add((doc.meta.subject, doc.meta.chapter))
        except DocumentError:
            pass
    return [
        f"{subj}/{ch}"
        for subj, (_, _, chapters) in SUBJECTS.items()
        for ch, _ in chapters
        if (subj, ch) not in covered
    ]


def main() -> int:
    errors, warnings, total = validate()
    missing = coverage()
    print(f"Documents analysés : {total}")
    for w in warnings:
        print(f"  [avertissement] {w}")
    for e in errors:
        print(f"  [ERREUR] {e}")
    n_chapters = sum(len(c) for _, _, c in SUBJECTS.values())
    print(f"Couverture : {n_chapters - len(missing)}/{n_chapters} chapitres")
    if missing:
        print(f"  Chapitres sans document : {', '.join(missing)}")
    print("RÉSULTAT :", "ÉCHEC" if errors else "OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
