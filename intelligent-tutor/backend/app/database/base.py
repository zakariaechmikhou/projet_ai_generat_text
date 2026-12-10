"""Base déclarative SQLAlchemy commune à tous les modèles."""

from datetime import datetime
from enum import Enum
from typing import TypeVar

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Convention de nommage : Alembic génère des noms de contraintes stables et lisibles
# (ex. fk_chapters_subject_id_subjects), indispensable pour des migrations propres.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CreatedAtMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TimestampMixin(CreatedAtMixin):
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


E = TypeVar("E", bound=Enum)


def str_enum(enum_cls: type[E], name: str) -> SAEnum:
    """Enum Python stocké en VARCHAR + contrainte CHECK (et non en type ENUM natif PostgreSQL).

    Avantage : ajouter une valeur plus tard = simple migration de la contrainte,
    sans les complications des ENUM natifs avec Alembic.
    """
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    )
