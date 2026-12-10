# PHASE 3 — Modélisation PostgreSQL

**Objectif** : traduire le modèle conceptuel (phase 1, § 7) en modèles SQLAlchemy, créer le schéma avec une migration Alembic, et charger les données de référence.

## 1. Fichiers créés

```
backend/
├── alembic.ini                    ← config Alembic (URL lue depuis .env, pas en dur)
├── alembic/
│   ├── env.py                     ← relie Alembic à Base.metadata et à DATABASE_URL
│   └── versions/2026_12_10_0103-198413ddfd76_initial_schema.py  ← migration initiale (16 tables)
├── app/
│   ├── database/
│   │   ├── base.py                ← Base déclarative, convention de nommage, mixins, str_enum()
│   │   └── session.py             ← engine, SessionLocal, get_db() (dépendance FastAPI)
│   └── models/
│       ├── __init__.py            ← importe tous les modèles (nécessaire pour Alembic)
│       ├── enums.py               ← RoleName, Difficulty, QuestionType, GraderType…
│       ├── user.py                ← Role, User
│       ├── content.py             ← Subject, Chapter, Concept, Document
│       ├── chat.py                ← Conversation, Message
│       ├── exercise.py            ← Exercise, Question, AnswerKey
│       ├── attempt.py             ← Attempt, StudentAnswer, Correction
│       └── progress.py            ← Progress, Recommendation
└── scripts/
    ├── seed_data.py               ← rôles + 5 matières + 25 chapitres
    └── seed.py                    ← insertion idempotente
tests/test_db/
├── conftest.py                    ← session de test annulée après chaque test
└── test_models.py                 ← 7 tests du schéma
```

## 2. Comment fonctionne le code

### 2.1 SQLAlchemy 2 (style typé)
Chaque table est une classe Python. `Mapped[str]` donne le type Python, et `mapped_column(...)` donne les détails SQL (longueur, clé étrangère, valeur par défaut). `Mapped[str | None]` indique une colonne qui peut être NULL.

```python
class Chapter(CreatedAtMixin, Base):
    __tablename__ = "chapters"
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
```

### 2.2 Alembic (migrations)
Alembic garde **l'historique des changements du schéma**, comme Git pour la base de données.
- `alembic revision --autogenerate -m "..."` compare les modèles Python à la base et génère un script de migration.
- `alembic upgrade head` applique les migrations qui n'ont pas encore été appliquées.
- `alembic check` vérifie que les modèles et la base sont synchronisés.

**Règle** : on ne modifie jamais une table à la main. On modifie le modèle, puis on génère une migration.

### 2.3 Choix de conception à défendre devant le jury

| Choix | Où | Pourquoi |
|-------|----|----------|
| **`lazy="raise"`** sur `Question.answer_key` | `exercise.py` | Si on accède à la réponse de référence sans la charger explicitement, une **erreur** est levée. Une fuite de la réponse vers l'étudiant est donc impossible par simple oubli. Un test le vérifie. |
| Enums en `VARCHAR` + `CHECK` (et non en ENUM PostgreSQL) | `base.py` → `str_enum()` | La base rejette les valeurs invalides, même lors d'une insertion SQL directe, et ajouter une valeur plus tard reste une migration simple. |
| Convention de nommage des contraintes | `base.py` | Des noms stables (`fk_chapters_subject_id_subjects`), indispensables pour qu'Alembic puisse les modifier ou les supprimer plus tard. |
| `ondelete` choisi au cas par cas | tous les modèles | `CASCADE` (un exercice supprimé emporte ses questions), `SET NULL` (un document garde son existence si l'enseignant est supprimé), `RESTRICT` (on ne supprime pas un chapitre qui a un historique d'exercices). |
| `passive_deletes=True` | relations parent → enfants | La suppression en cascade est confiée à PostgreSQL, plus fiable et plus rapide que SQLAlchemy. |
| Contraintes `CHECK` métier | `progress`, `questions`, `corrections`, `attempts` | `mastery_score` entre 0 et 1, `max_points > 0`, `score >= 0` : la base protège la cohérence des données. |
| UUID pour les entités exposées à l'API | users, exercises, attempts… | On ne peut pas deviner les identifiants (`/exercises/1`, `/exercises/2`…). |
| `JSONB` pour `choices`, `rubric`, `sources`, `criteria_scores` | | Ces structures sont variables selon le type de question. JSONB peut être indexé et interrogé en SQL. |
| `expire_on_commit=False` | `session.py` | Les objets restent lisibles après `commit()`, pratique pour les renvoyer dans la réponse de l'API. |

## 3. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt     # ajoute alembic

alembic upgrade head                # crée les 16 tables
alembic check                       # → "No new upgrade operations detected."
python -m scripts.seed              # → 3 rôles, 5 matières, 25 chapitres

cd ..
pytest -v                           # → 8 passed
```

**Voir les tables** :
```powershell
docker exec -it tutor-postgres psql -U tutor -d tutor_db
\dt                                  # liste des tables
\d questions                         # structure d'une table
SELECT s.name, c.position, c.title FROM chapters c JOIN subjects s ON s.id = c.subject_id ORDER BY s.name, c.position;
\q
```

**Plus tard, pour modifier le schéma** :
```powershell
# 1. modifier un modèle dans app/models/
alembic revision --autogenerate -m "description du changement"
# 2. RELIRE le fichier généré dans alembic/versions/
alembic upgrade head
```

## 4. Tests et résultats

| Test | Ce qu'il vérifie | Résultat |
|------|------------------|----------|
| `test_all_tables_exist` | Les 16 tables + `alembic_version` existent | ✅ |
| `test_user_email_is_unique` | Deux comptes ne peuvent pas avoir le même email | ✅ |
| `test_answer_key_cannot_be_loaded_by_accident` | **ENF02** : `lazy="raise"` bloque l'accès implicite, le chargement explicite fonctionne | ✅ |
| `test_deleting_exercise_cascades_to_questions_and_keys` | La suppression en cascade fonctionne | ✅ |
| `test_mastery_score_must_be_between_0_and_1` | Contrainte CHECK sur la maîtrise | ✅ |
| `test_invalid_enum_value_is_rejected_by_database` | Un rôle invalide est rejeté, même en SQL brut | ✅ |
| `test_seed_is_idempotent` | Relancer le seed ne crée pas de doublons | ✅ |
| `test_health_returns_ok` (phase 2) | Toujours OK après les modifications | ✅ |

Les tests s'exécutent dans une transaction **annulée** à la fin : la base de développement n'est pas modifiée.

## 5. Erreurs possibles et solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| `alembic: command not found` | venv non activé | `.\.venv\Scripts\Activate.ps1` |
| `connection refused` (5432) | Docker arrêté | `docker compose up -d` |
| `Target database is not up to date` | Migration non appliquée | `alembic upgrade head` |
| `alembic check` détecte des changements | Un modèle a été modifié sans migration | `alembic revision --autogenerate -m "..."` puis `upgrade` |
| `InvalidRequestError: 'Question.answer_key' is not available due to lazy='raise'` | Accès à la clé sans chargement explicite | **Comportement voulu.** Côté correction : `select(Question).options(selectinload(Question.answer_key))` |
| Accents illisibles dans Git Bash | Encodage de la console uniquement | Les données sont correctes en base (vérifié). Utiliser PowerShell ou Windows Terminal. |

## 6. Ajustement fait pendant la phase

L'image Docker `qdrant:latest` installait le serveur 1.18.3, alors que le client Python était en 1.20 (avertissement d'incompatibilité). Les versions sont maintenant **fixées ensemble** : image `qdrant/qdrant:v1.20.0` et `qdrant-client>=1.20,<1.21`.

## 7. Critères de validation avant la phase 4

- [x] 16 tables créées par migration Alembic
- [x] `alembic check` : modèles et base synchronisés
- [x] Données de référence chargées (3 rôles, 5 matières, 25 chapitres), seed idempotent
- [x] 8 tests passent
- [ ] Tu as ouvert `psql` et regardé au moins une table (`\d questions`)
- [ ] Tu sais expliquer pourquoi `answer_keys` est séparée **et** en `lazy="raise"`
