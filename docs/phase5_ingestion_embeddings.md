# PHASE 5 — Pipeline d'ingestion et embeddings

**Objectif** : découper les cours en passages (chunks) et transformer chaque passage en vecteur sémantique (embedding). Le stockage dans Qdrant est l'objet de la phase 6.

## 1. Fichiers créés

```
backend/
├── app/ai/rag/
│   ├── loader.py          (phase 4, rendu robuste aux fichiers hors de data/)
│   ├── chunker.py         ← découpage des cours en chunks
│   └── embeddings.py      ← interface EmbeddingProvider + implémentation NVIDIA
└── scripts/
    └── test_embeddings.py ← démonstration : recherche sémantique en mémoire
tests/test_ai/
├── test_chunker.py        ← 6 tests
└── test_embeddings.py     ← 6 tests (API simulée) + 1 test d'intégration (vraie API)
pytest.ini                 ← marqueur "integration", exclu par défaut
```

## 2. Le découpage (chunking)

Stratégie **« structure d'abord »**, adaptée aux cours rédigés en phase 4 :

1. **Un chunk par section `##`** : les sections ont été écrites pour être autonomes.
2. **Une section trop longue** (plus de 1 800 caractères, environ 450 tokens) est redécoupée **par paragraphes**, avec deux règles :
   - un bloc de code ```` ``` ```` n'est **jamais coupé** ;
   - le dernier paragraphe d'une partie est **répété** au début de la suivante (chevauchement), s'il est court.
3. **En-tête de contexte** : chaque chunk commence par « *Titre du chapitre > Titre de la section* ». Un passage isolé comme « Elle vaut 1 si… » devient compréhensible, et mieux retrouvé par la recherche.
4. **Identifiant déterministe** : `uuid5(chemin du fichier + numéro du chunk)`. Le même chunk garde le même identifiant d'une indexation à l'autre, ce qui permet de **remplacer** les vecteurs en phase 6 au lieu de les dupliquer.

**Résultat sur le corpus :**

| Mesure | Valeur |
|--------|--------|
| Documents | 25 |
| Chunks | **224** |
| Taille médiane | 896 caractères (environ 224 tokens) |
| Taille min / max | 392 / 1 796 caractères |
| Sections redécoupées | 2 |

Pourquoi cette taille ? Un chunk **trop petit** manque de contexte. Un chunk **trop grand** dilue l'information pertinente et occupe trop de place dans le prompt du LLM. Environ 200 à 450 tokens est un compromis courant, et la taille pourra être comparée en phase 16.

## 3. Les embeddings

### Interface commune
```python
class EmbeddingProvider(ABC):
    def embed_passages(self, texts: list[str]) -> list[list[float]]: ...   # chunks à indexer
    def embed_query(self, text: str) -> list[float]: ...                   # question de l'étudiant
```
Le fournisseur se choisit dans `.env` (`EMBEDDING_PROVIDER`). Le reste du code ne dépend que de cette interface.

### Pourquoi deux méthodes ?
Le modèle `nemotron-3.5-embed-1b` est **asymétrique** : il encode différemment une **question** (`input_type="query"`) et un **passage** (`input_type="passage"`). Une question courte et le passage qui y répond n'ont pas la même forme ; le modèle est entraîné pour les rapprocher. Utiliser le mauvais type dégrade la recherche.

### Robustesse de l'implémentation NVIDIA
| Mécanisme | Pourquoi |
|-----------|----------|
| Envoi **par lots** de 32 textes | Moins de requêtes, et respect des limites de l'API |
| **Nouvelles tentatives** sur 429 / 5xx (attente 1, 2, 4, 8 s) | Le service gratuit limite le débit |
| **Pas de nouvel essai** sur 401 / 404 | Une clé invalide ne se corrige pas en réessayant |
| Vérification de la **dimension** reçue | Détecte un modèle changé dans `.env` sans mise à jour de `EMBEDDING_DIM` |
| Réordonnancement selon `index` | L'API ne garantit pas l'ordre des vecteurs |
| `truncate: END` | Un texte trop long est tronqué au lieu de faire échouer tout le lot |

### Fournisseur local
`EMBEDDING_PROVIDER=local` renvoie pour l'instant une erreur claire : il sera **implémenté en phase 15** (sentence-transformers et `multilingual-e5-base`), pour la comparaison API / local. On ne livre pas de code non testé.

## 4. Démonstration : recherche sémantique sans Qdrant

`python -m scripts.test_embeddings` vectorise les 224 chunks (**5,2 s**), puis cherche les passages les plus proches de quelques questions par similarité cosinus, calculée en mémoire :

| Question | 1er résultat | Score |
|----------|--------------|-------|
| Comment un réseau de neurones ajuste-t-il ses poids ? | DL / Réseaux de neurones > Le neurone artificiel (2e : Rétropropagation > Le principe de l'entraînement) | 0,518 |
| Pourquoi ne faut-il pas utiliser une liste comme valeur par défaut ? | Python / Fonctions et modules > Paramètres et arguments | 0,360 |
| Quelle métrique utiliser quand les classes sont déséquilibrées ? | ML / Classification > Classes déséquilibrées | 0,631 |
| Comment éviter que le modèle invente des sources ? | IA / Éthique > Fiabilité et hallucinations | 0,277 |

Les passages retrouvés sont pertinents, **sans mot-clé commun obligatoire** : la question 4 ne contient pas le mot « hallucination ». Pour la question 1, la section la plus spécifique (rétropropagation) n'arrive qu'en 2e position : c'est précisément ce que le **reranking** (phase 15) doit améliorer, et ce que les métriques de la phase 16 mesureront.

## 5. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
python -m scripts.test_embeddings                          # démonstration
python -m scripts.test_embeddings "Qu'est-ce que le dropout ?"   # ta propre question
cd ..
pytest -q                     # 28 tests (sans appel réseau)
pytest -q -m integration      # 1 test avec la vraie API NVIDIA
```

## 6. Tests

| Fichier | Tests | Ce qui est vérifié |
|---------|-------|--------------------|
| `test_chunker.py` | 6 | 1 chunk par section, en-tête de contexte, redécoupage avec chevauchement et sans perte, code jamais coupé, ids déterministes, corpus réel (ids uniques, toutes les sections couvertes) |
| `test_embeddings.py` | 6 + 1 | Lots et ordre, type query/passage, nouvelles tentatives sur 429/503, pas de nouvel essai sur 401, dimension incorrecte détectée, clé absente ; intégration : le bon passage est mieux classé |

Les tests unitaires **simulent l'API** (`httpx.MockTransport`) : ils sont rapides, gratuits et ne dépendent pas du réseau. Le test d'intégration est séparé (marqueur `integration`).

## 7. Erreurs possibles et solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| `NVIDIA_API_KEY est vide` | Clé absente de `.env` | Ajouter la clé (build.nvidia.com) |
| `HTTP 401` | Clé invalide ou révoquée | Régénérer la clé |
| `HTTP 404` / `410` | Modèle indisponible ou retiré | Changer `NVIDIA_EMBED_MODEL` (voir les modèles testés dans `.env.example`) |
| `dimension reçue … ≠ EMBEDDING_DIM` | Modèle changé sans adapter la dimension | Mettre à jour `EMBEDDING_DIM` (2048 pour nemotron 1b, 4096 pour 8b) |
| Lenteur ou `429` répétés | Limite de débit du service gratuit | Les nouvelles tentatives sont automatiques ; réduire `batch_size` si besoin |

## 8. Bug corrigé pendant la phase

`CourseDocument.relative_path` plantait pour un fichier situé hors du dossier `data/`. Les tests l'ont révélé, mais le même plantage aurait touché un cours déposé ailleurs par un enseignant. Il renvoie maintenant `<dossier>/<fichier>`.

## 9. Critères de validation avant la phase 6

- [x] 224 chunks, ids uniques et déterministes, toutes les sections couvertes
- [x] Embeddings NVIDIA calculés pour tout le corpus (5,2 s)
- [x] Recherche sémantique pertinente sur les questions de démonstration
- [x] 28 tests + 1 test d'intégration passent
- [ ] Tu as testé `python -m scripts.test_embeddings "ta question"` avec 2 ou 3 questions à toi
