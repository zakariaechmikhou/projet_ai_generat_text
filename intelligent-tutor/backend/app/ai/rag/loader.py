"""Lecture et validation des documents de cours Markdown (data/<matière>/<NN>-<chapitre>.md).

Ce module est indépendant de FastAPI et de la base : il est réutilisé par
- scripts/validate_docs.py  (vérification du corpus)
- scripts/seed.py           (chargement des notions dans la table concepts)
- le pipeline d'ingestion RAG (phase 5)
"""

import hashlib
import re
from enum import Enum
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator

# backend/app/ai/rag/loader.py → parents[4] = intelligent-tutor/
DATA_DIR = Path(__file__).resolve().parents[4] / "data"

FRONT_MATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)
SLUG_RE = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class Level(str, Enum):
    DEBUTANT = "debutant"
    INTERMEDIAIRE = "intermediaire"
    AVANCE = "avance"


class Authoring(str, Enum):
    HUMAN = "redige-humain"
    AI_ASSISTED = "assiste-ia"


class ConceptMeta(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None


class DocumentMeta(BaseModel):
    """En-tête YAML obligatoire de chaque cours."""

    subject: str = Field(pattern=SLUG_RE)
    chapter: str = Field(pattern=SLUG_RE)
    title: str = Field(min_length=3, max_length=255)
    level: Level
    concepts: list[ConceptMeta] = Field(min_length=1)
    authoring: Authoring
    reviewed: bool = False

    @field_validator("concepts")
    @classmethod
    def unique_concept_names(cls, concepts: list[ConceptMeta]) -> list[ConceptMeta]:
        names = [c.name.lower() for c in concepts]
        if len(names) != len(set(names)):
            raise ValueError("noms de notions en double")
        return concepts


class CourseDocument(BaseModel):
    path: Path
    meta: DocumentMeta
    body: str
    content_hash: str  # SHA-256 du texte normalisé → détection des modifications

    @property
    def relative_path(self) -> str:
        """Chemin relatif à data/, avec des / (stable entre Windows et Linux).

        Pour un fichier hors de data/ (tests, dépôt ailleurs) : "<dossier>/<fichier>".
        """
        if self.path.is_relative_to(DATA_DIR):
            return self.path.relative_to(DATA_DIR).as_posix()
        return f"{self.path.parent.name}/{self.path.name}"

    @property
    def sections(self) -> list[str]:
        return re.findall(r"^## +(.+)$", self.body, flags=re.MULTILINE)


class DocumentError(ValueError):
    """Document de cours mal formé."""


def load_document(path: Path) -> CourseDocument:
    # Normalisation des fins de ligne (Windows \r\n → \n) : évite les "\r" parasites
    # dans les titres, et un même contenu donne la même empreinte quel que soit l'OS.
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    match = FRONT_MATTER_RE.match(text)
    if not match:
        raise DocumentError(f"{path.name} : en-tête YAML (--- ... ---) manquant")

    try:
        meta_dict = yaml.safe_load(match.group(1)) or {}
        meta = DocumentMeta.model_validate(meta_dict)
    except yaml.YAMLError as exc:
        raise DocumentError(f"{path.name} : YAML invalide ({exc})") from exc
    except ValidationError as exc:
        errors = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        raise DocumentError(f"{path.name} : en-tête invalide → {errors}") from exc

    return CourseDocument(
        path=path,
        meta=meta,
        body=match.group(2),
        content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def iter_document_paths(data_dir: Path = DATA_DIR) -> list[Path]:
    """Tous les cours : data/<matière>/*.md (le README.md racine est ignoré)."""
    return sorted(p for p in data_dir.glob("*/*.md"))


def load_all_documents(data_dir: Path = DATA_DIR) -> list[CourseDocument]:
    return [load_document(p) for p in iter_document_paths(data_dir)]
