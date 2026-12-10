# PHASE 6 — Intégration Qdrant

**Objectif** : stocker les chunks vectorisés dans Qdrant, permettre la recherche filtrée par matière et par chapitre, et rendre l'indexation **incrémentale** : un cours inchangé n'est pas retraité.

## 1. Fichiers créés ou modifiés

```
backend/
├── app/core/config.py              ← + QDRANT_COLLECTION (course_chunks)
├── app/ai/rag/
│   ├── vector_store.py             ← collection, upsert, suppression, comptage, recherche filtrée
│   └── indexer.py                  ← indexation incrémentale (fichiers ↔ PostgreSQL ↔ Qdrant)
└── scripts/
    ├── index_documents.py          ← python -m scripts.index_documents [--force] [--recreate]
    └── search.py                   ← python -m scripts.search "question" [--subject] [--chapter] [-k]
tests/
├── conftest.py                     ← fixture "db" déplacée ici (partagée par tous les tests)
└── test_rag/
    ├── fakes.py                    ← faux embeddings + Qdrant en mémoire
    ├── test_vector_store.py        ← 6 tests
    └── test_indexer.py             ← 9 tests
```

## 2. La collection Qdrant

| Paramètre | Valeur | Pourquoi |
|-----------|--------|----------|
| Nom | `course_chunks` | Configurable dans `.env` |
| Dimension | 2048 | Celle de `nemotron-3.5-embed-1b` |
| Distance | **Cosinus** | Compare l'orientation des vecteurs (le sens), pas leur longueur |
| Index de payload | `subject`, `chapter`, `source_path` (keyword) | Filtres rapides par matière, par chapitre et par cours |

**Un point Qdrant = un chunk** :
- `id` : l'identifiant déterministe du chunk (uuid5, phase 5). Réindexer **remplace** le point au lieu de le dupliquer ;
- `vector` : l'embedding ;
- `payload` : matière, chapitre, titre, section, texte, chemin du cours, empreinte.

**Sécurité de la dimension** : si on change de modèle d'embeddings sans recréer la collection, `ensure_collection` **refuse** de continuer, car mélanger des vecteurs de modèles différents rendrait la recherche absurde. Il faut alors lancer `--recreate`.

**Remarque** : Qdrant n'a pas construit d'index HNSW (`indexed_vectors_count: 0`). C'est normal : en dessous de 10 000 vecteurs (seuil par défaut), une recherche exhaustive est assez rapide. L'index se construira automatiquement si le corpus grandit.

## 3. L'indexation incrémentale

La table PostgreSQL `documents` sert de **registre** : pour chaque cours, elle mémorise l'empreinte SHA-256 indexée, le nombre de chunks, le statut et la date.

| Situation | Action |
|-----------|--------|
| Cours jamais indexé | Indexer |
| Contenu modifié (empreinte différente) | Réindexer |
| Indexation précédente en échec | Réindexer |
| Nombre de points dans Qdrant ≠ `chunk_count` (collection vidée ou recréée) | Réindexer |
| `--force` | Réindexer |
| Rien n'a changé | **Ignorer**, aucun appel à l'API |
| Fichier supprimé de `data/` | Retirer de Qdrant et de la base |
| Fichier présent mais mal formé | Signaler l'erreur, **garder** l'ancienne version indexée |

**Ordre des opérations lors d'une réindexation** : 1) calculer les nouveaux embeddings, 2) supprimer les anciens points du cours, 3) insérer les nouveaux, 4) mettre à jour `documents`. Les embeddings sont calculés **avant** toute suppression : si l'API NVIDIA tombe, l'ancienne version reste consultable. Supprimer avant d'insérer évite les chunks orphelins quand un cours raccourcit.

## 4. Résultats

| Mesure | Résultat |
|--------|----------|
| 1re indexation | **25 cours, 224 chunks en 14 s** |
| 2e indexation (aucun changement) | 0 cours indexé, 25 ignorés, **0,8 s**, aucun appel à l'API |
| Table `documents` | 25 lignes `indexed`, 224 chunks au total = 224 points dans Qdrant |

**Exemple de recherche** : « Comment éviter le surapprentissage ? »

| Rang | Sans filtre | Filtre `--subject deep-learning` |
|------|-------------|----------------------------------|
| 1 | [0,446] ML / Introduction > Surapprentissage et sous-apprentissage | [0,416] DL / Régularisation > Diagnostic par les courbes |
| 2 | [0,416] DL / Régularisation > Diagnostic par les courbes | [0,384] DL / Régularisation > Pourquoi régulariser ? |
| 3 | [0,384] DL / Régularisation > Pourquoi régulariser ? | [0,320] DL / Rétropropagation > Erreurs fréquentes |

Le filtre restreint bien la recherche à la matière choisie. Dans l'application, l'étudiant pourra choisir une matière ou un chapitre dans le chat.

## 5. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor"
docker compose up -d                                     # Qdrant + PostgreSQL

cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.index_documents                        # incrémental
python -m scripts.index_documents --force                # tout réindexer
python -m scripts.index_documents --recreate             # après un changement de modèle d'embeddings

python -m scripts.search "Qu'est-ce que le dropout ?"
python -m scripts.search "Qu'est-ce qu'une liste ?" --subject python -k 3
python -m scripts.search "attention" --subject nlp --chapter transformers --full

cd ..
pytest -q                                                # 43 tests
```

Interface web de Qdrant : <http://localhost:6333/dashboard>. La collection `course_chunks` y est visible, avec ses points et leurs payloads.

**Après avoir modifié un cours** (par exemple après ta relecture) : relance simplement `python -m scripts.index_documents`. Seul le cours modifié sera réindexé.

## 6. Tests

| Fichier | Tests | Ce qui est vérifié |
|---------|-------|--------------------|
| `test_vector_store.py` | 6 | Création idempotente, refus si la dimension diffère, le meilleur passage arrive en tête avec son payload, filtres matière et chapitre, un upsert du même id remplace, suppression ciblée par cours |
| `test_indexer.py` | 9 | 1re indexation + ligne `documents`, 2e passage ignoré sans appel d'embeddings, cours modifié réindexé sans orphelins, réindexation si Qdrant vidé, `force`, cours supprimé retiré partout, cours mal formé conservé, échec de l'API → statut `failed` et anciens chunks gardés, chapitre inconnu signalé |

Ces tests utilisent un **Qdrant en mémoire** (`QdrantClient(":memory:")`, même API que le serveur) et un **faux modèle d'embeddings** (sac de mots haché). Ils sont rapides, gratuits, et **ne touchent ni la vraie collection ni la vraie API**. Les cours de test sont écrits dans un dossier temporaire, et la base PostgreSQL est remise à l'état initial après chaque test.

## 7. Erreurs possibles et solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| `Connection refused` (6333) | Docker ou Qdrant arrêté | `docker compose up -d` |
| `La collection … dimension 2048, mais EMBEDDING_DIM=…` | Modèle d'embeddings changé | `python -m scripts.index_documents --recreate` |
| `[ÉCHEC] … absent de la base` | Matière ou chapitre inconnu de PostgreSQL | `python -m scripts.seed` |
| `[ÉCHEC] … en-tête YAML` | Cours mal formé | `python -m scripts.validate_docs` pour voir le détail |
| `[ÉCHEC] … HTTP 401 / 429` | Clé NVIDIA invalide, ou limite de débit | Vérifier la clé ; relancer plus tard (seuls les cours en échec seront retraités) |
| Recherche vide avec un filtre | Slug incorrect (`--subject Python` au lieu de `python`) | Utiliser les slugs : python, machine-learning, deep-learning, nlp, intelligence-artificielle |

## 8. Critères de validation avant la phase 7

- [x] Collection `course_chunks` créée : 2048 dimensions, cosinus, index de payload
- [x] 25 cours et 224 chunks indexés ; table `documents` cohérente avec Qdrant
- [x] Indexation incrémentale vérifiée (0,8 s et aucun appel à l'API si rien ne change)
- [x] Recherche filtrée par matière et par chapitre
- [x] 43 tests + 1 test d'intégration passent
- [ ] Tu as ouvert le dashboard Qdrant et essayé `scripts.search` avec tes propres questions
