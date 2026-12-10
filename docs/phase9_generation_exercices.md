# PHASE 9 — Génération d'exercices

**Objectif** : générer des exercices **ancrés dans les cours** selon le choix de l'étudiant (matière, chapitre, niveau, type, nombre), validés par un schéma strict, avec des réponses de référence **stockées à part et jamais montrées avant la soumission**.

**Périmètre MVP** : QCM et questions ouvertes. Les exercices de programmation (bac à sable d'exécution isolé) et les études de cas sont des extensions.

## 1. Fichiers créés ou modifiés

```
backend/app/
├── ai/exercises/
│   ├── schemas.py            ← ExerciseRequest + schéma de sortie construit pour chaque demande
│   └── generator.py          ← ExerciseGenerator (prompts exercise-v1)
├── ai/rag/vector_store.py    ← + get_chapter_chunks() (tous les passages d'un chapitre)
├── ai/llm/structured.py      ← consigne « ne recopie pas le schéma » + erreurs plus concises
├── schemas/exercise.py       ← ExercisePublic / QuestionPublic (sans réponse) ; QuestionWithKey
└── services/exercise_service.py ← generate_exercise, get_exercise_public, get_questions_with_keys
backend/scripts/generate_exercise.py
tests/
├── test_ai/test_exercise_schemas.py     ← 18 tests
└── test_rag/test_exercise_service.py    ← 6 tests
```

## 2. Déroulement

```mermaid
sequenceDiagram
    actor E as Étudiant
    participant S as ExerciseService
    participant Q as Qdrant
    participant G as ExerciseGenerator
    participant L as LLM (TrackedLLM)
    participant DB as PostgreSQL
    E->>S: matière, chapitre, niveau, type, nombre
    S->>DB: chapitre + notions (concepts)
    S->>G: generate(request, notions)
    G->>Q: tous les passages du chapitre [1]..[n]
    G->>G: schéma de sortie propre à la demande
    G->>L: prompt + contexte + schéma
    L-->>G: JSON (validé, corrigé si besoin)
    G-->>S: exercice + réponses de référence
    S->>DB: exercises + questions (public) + answer_keys (secret)
    S-->>E: ExercisePublic (aucune réponse)
```

**Pourquoi tous les passages du chapitre, et pas une recherche ?** On veut des questions qui **couvrent le chapitre**, pas seulement les passages proches d'une requête. Un chapitre fait environ 9 passages, soit environ 2 000 tokens : il tient entièrement dans le prompt.

## 3. Un schéma de sortie propre à chaque demande

Le schéma Pydantic transmis au LLM est **construit dynamiquement** (`build_output_schema`) :

| Contrainte | Comment elle est imposée |
|------------|--------------------------|
| Nombre exact de questions | `min_length = max_length = n` |
| Type demandé uniquement | `question_type: Literal["mcq"]` ou `Literal["open"]` |
| `skill` = une notion **du chapitre** | `Literal["Classes et objets", "Héritage", …]` : la liste apparaît dans le schéma vu par le LLM |
| Sources existantes | `source_numbers` compris entre 1 et le nombre de passages fournis |
| **QCM** | Exactement 4 choix A à D, tous différents, au moins une bonne réponse (pas les 4), explication obligatoire, 1 point (fixé par le code) |
| **Question ouverte** | Réponse de référence (20 caractères minimum), barème de critères, **somme des points du barème = max_points** |

Toute réponse qui ne respecte pas ces règles est rejetée, et le LLM reçoit l'erreur précise pour se corriger (phase 8).

## 4. Séparation des réponses (ENF02), trois protections

1. **Base de données** : les réponses sont dans `answer_keys`, une table séparée (phase 3).
2. **ORM** : `Question.answer_key` est en `lazy="raise"`, donc inaccessible sans chargement explicite (phase 3).
3. **Schémas de l'API** : `QuestionPublic` et `ExercisePublic` **n'ont aucun champ de réponse**. `get_exercise_public` ne charge même pas les réponses. Un test vérifie qu'aucun des mots `correct`, `choice_ids`, `explanation`, `rubric`, `reference` n'apparaît dans la vue publique sérialisée.

De plus, un étudiant ne peut pas consulter l'exercice d'un autre étudiant, et le message renvoyé est le même que pour un exercice inexistant.

## 5. Résultats réels

| Demande | Résultat | Essais | Temps |
|---------|----------|--------|-------|
| `python/poo`, QCM, moyen, 3 questions | 3 QCM sur les attributs de classe, les méthodes et les propriétés ; notion, explication et source pour chacun | 2 | 16,8 s |
| `machine-learning/evaluation-modeles`, ouvertes, difficile, 2 questions | Analyse d'une matrice de confusion et détection d'une fuite de données ; réponse de référence détaillée et **barème en 3 critères de 1 point** | **1** | 21,2 s |

### Défauts de qualité relevés (relecture humaine nécessaire)
- QCM POO, Q3 : la bonne réponse contient une faute de frappe (« ValeurError » au lieu de `ValueError`), et l'explication se termine par une phrase inexacte.
- Ouverte, Q1 : **incohérence de chiffres dans l'énoncé** (« 950 patients sains » et « prévalence de 2 % », alors que les chiffres donnés impliquent 910 sains et 9 % de malades). Les calculs de la réponse restent justes.

➡️ **Conclusion pour le rapport** : la validation par schéma garantit la **forme** (structure, cohérence du barème, notions, sources), mais pas l'**exactitude** du contenu. Les exercices générés doivent pouvoir être **relus et corrigés par un enseignant** (espace enseignant), et un échantillon sera évalué en phase 16.

## 6. Problèmes rencontrés et corrigés

| Problème | Cause | Correction |
|----------|-------|------------|
| Au 1er essai, le LLM recopiait le schéma JSON | Consigne ambiguë | Consigne « ne recopie pas le schéma, produis un objet qui le respecte » + détection explicite d'un schéma recopié |
| `max_points` oublié dans les QCM | Champ redondant (toujours 1) | Valeur fixée par le code |
| `explanation` oublié 3 fois de suite pour les questions ouvertes | Doublon avec la réponse de référence, du point de vue du modèle | Champ facultatif pour les questions ouvertes (la réponse de référence en tient lieu) |
| Messages d'erreur trop longs renvoyés au LLM | Liens de documentation Pydantic | Liens supprimés des messages de correction |
| Plantage à l'enregistrement | Le type de question du schéma dynamique est une chaîne, pas une énumération (bug de mon code) | Type pris dans la demande |

## 7. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
python -m scripts.generate_exercise --subject python --chapter poo                    # vue étudiant
python -m scripts.generate_exercise --subject python --chapter poo --show-answers     # + réponses
python -m scripts.generate_exercise --subject nlp --chapter transformers --type open --difficulty hard -n 2 --show-answers
cd ..
pytest -q                   # 91 tests
```

L'authentification arrive en phase 11 : en attendant, le script attribue les exercices à un compte de démonstration (`demo@tuteur.local`), qui ne peut pas se connecter.

## 8. Tests

| Fichier | Tests | Ce qui est vérifié |
|---------|-------|--------------------|
| `test_exercise_schemas.py` | 18 | QCM valide à 1 point ; question ouverte valide (sources dédoublonnées, explication par défaut) ; 8 QCM invalides (3 choix, choix identiques, aucune ou 4 bonnes réponses, sans explication, notion hors chapitre, source inexistante, mauvais type) ; 4 questions ouvertes invalides (barème ≠ max_points, sans barème, réponse trop courte, sans max_points) ; nombre de questions imposé ; notions présentes dans le schéma JSON ; limites de la demande |
| `test_exercise_service.py` | 6 | Génération et enregistrement (notions reliées, réponses dans `answer_keys`, sources) ; **vue publique sans aucune réponse** ; vue avec réponses ; un autre étudiant n'a pas accès ; journal `exercise_generation` ; chapitre inconnu ou non indexé |

## 9. Critères de validation avant la phase 10

- [x] Génération de QCM et de questions ouvertes ancrés dans le chapitre
- [x] Schéma strict (nombre, notions, sources, barème) avec correction automatique
- [x] Réponses séparées et absentes de la vue publique (testé)
- [x] Appels journalisés et soumis au quota
- [x] 91 tests + 2 tests d'intégration passent
- [ ] Tu as généré et relu au moins 3 exercices de chapitres différents
