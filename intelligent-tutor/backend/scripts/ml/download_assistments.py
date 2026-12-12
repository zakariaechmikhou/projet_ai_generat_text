"""Télécharge le jeu de données public ASSISTments 2009-2010 (skill builder, version corrigée).

Source : miroir du projet EduData (USTC) du jeu publié par l'équipe ASSISTments (WPI).
Référence à citer : Feng, M., Heffernan, N. T., & Koedinger, K. R. (2009). Addressing the assessment
challenge with an online system that tutors as it assesses. User Modeling and User-Adapted Interaction.

Les données ne sont PAS versionnées dans Git (dépôt public ; données fournies pour la recherche) :
ce script les retélécharge et vérifie leur empreinte SHA-256, pour des résultats reproductibles.

Usage (backend, venv activé) :  python -m scripts.ml.download_assistments
"""

import hashlib
import sys
import zipfile
from pathlib import Path

import httpx

URL = "http://base.ustc.edu.cn/data/ASSISTment/2009_skill_builder_data_corrected.zip"
SHA256 = "10c4fa76ae9410d8577cf9604cf21f8eed029552717a4b281d64945cf44ebe46"  # vérifié le 2026-12-12
CSV_NAME = "skill_builder_data_corrected.csv"

# intelligent-tutor/ml_data/raw/ (ignoré par Git)
RAW_DIR = Path(__file__).resolve().parents[3] / "ml_data" / "raw"


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_path, csv_path = RAW_DIR / "assistments2009.zip", RAW_DIR / CSV_NAME
    if csv_path.exists():
        print(f"Déjà présent : {csv_path}")
        return 0

    if not zip_path.exists():
        print(f"Téléchargement depuis {URL} …")
        with httpx.stream("GET", URL, timeout=300, follow_redirects=True) as r:
            r.raise_for_status()
            with zip_path.open("wb") as f:
                for block in r.iter_bytes():
                    f.write(block)

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    if digest != SHA256:
        zip_path.unlink()
        print(f"ERREUR : empreinte inattendue ({digest}). Fichier supprimé : la source a peut-être changé.")
        return 1

    with zipfile.ZipFile(zip_path) as zf:
        zf.extract(CSV_NAME, RAW_DIR)  # on n'extrait que le CSV attendu
    print(f"OK : {csv_path} ({csv_path.stat().st_size / 1e6:.1f} Mo), empreinte vérifiée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
