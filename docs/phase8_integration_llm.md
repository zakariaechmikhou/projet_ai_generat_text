# PHASE 8 — Intégration du LLM

**Objectif** : rendre l'usage du LLM **fiable et maîtrisé** avant la génération d'exercices et la correction. On ajoute des sorties JSON validées, un journal de chaque appel, des quotas par étudiant, et une comparaison chiffrée de deux modèles.

## 1. Fichiers créés ou modifiés

```
backend/
├── app/ai/llm/structured.py           ← sorties JSON validées par Pydantic + correction automatique
├── app/models/usage.py                ← table llm_usage (journal des appels)
├── app/models/enums.py                ← + LLMFeature (chat, exercise_generation, correction, other)
├── app/services/llm_usage.py          ← TrackedLLM (journal + quotas), QuotaExceededError
├── app/core/config.py                 ← + LLM_DAILY_REQUEST_LIMIT, LLM_DAILY_TOKEN_LIMIT
├── alembic/versions/…_llm_usage_journal.py   ← migration n° 2
└── scripts/compare_llm.py             ← banc d'essai entre modèles
tests/
├── test_ai/test_structured.py         ← 5 tests
└── test_db/test_llm_usage.py          ← 7 tests
```

## 2. Sorties JSON validées

Les exercices (phase 9) et la correction (phase 10) exigent des données **structurées** : énoncé, choix, bonne réponse, barème, note par critère… Un texte libre ne suffit pas.

```python
result = generate_structured(llm, messages, MonSchemaPydantic, max_attempts=3)
result.value      # objet Pydantic validé
result.attempts   # 1 = valide du premier coup
```

**Fonctionnement** :
1. le **schéma JSON** attendu, généré automatiquement depuis le modèle Pydantic, est ajouté au prompt système ;
2. la réponse est **nettoyée** : blocs ```` ```json ```` et texte avant ou après sont tolérés ;
3. elle est **validée** par Pydantic : types, champs obligatoires, longueurs, motifs (`^[A-D]$`)… ;
4. en cas d'échec, on renvoie au LLM **sa propre réponse et l'erreur précise**, et il corrige. 3 essais au maximum ;
5. après 3 échecs : `StructuredOutputError`, avec la dernière réponse brute et la dernière erreur (diagnostic).

Cette méthode ne dépend d'aucune fonctionnalité propre au fournisseur : elle marche avec n'importe quel `LLMProvider`.

## 3. Journal des appels et quotas

### Le patron « décorateur » : `TrackedLLM`
```python
llm = TrackedLLM(get_llm_provider(), db, LLMFeature.CHAT, user_id=etudiant.id)
rag = RAGPipeline(store, embedder, llm)      # le pipeline ne change pas
```
`TrackedLLM` **enveloppe** le vrai LLM et présente la même interface. À chaque appel :
1. **avant** : vérifie le quota du jour de l'étudiant, sinon `QuotaExceededError` (le LLM n'est pas appelé) ;
2. appelle le LLM ;
3. **après**, en cas de succès **ou** d'échec : écrit une ligne dans `llm_usage`.

### Table `llm_usage`
| Colonne | Contenu |
|---------|---------|
| `user_id` | Étudiant (NULL pour les scripts et évaluations) |
| `feature` | `chat`, `exercise_generation`, `correction`, `other` |
| `model` | Modèle utilisé |
| `prompt_tokens`, `completion_tokens` | Tokens consommés |
| `latency_s` | Temps de réponse |
| `success`, `error` | Résultat de l'appel |

Cette table permettra d'afficher des **statistiques de coût et de performance** dans l'espace administrateur, et fournira des données réelles pour le rapport.

### Quotas (par étudiant, par jour UTC)
| Paramètre `.env` | Valeur par défaut |
|------------------|-------------------|
| `LLM_DAILY_REQUEST_LIMIT` | 100 requêtes |
| `LLM_DAILY_TOKEN_LIMIT` | 200 000 tokens |

Seuls les appels **réussis** comptent. Les appels sans utilisateur (scripts) sont journalisés mais pas limités. Même si l'API NVIDIA est gratuite, les quotas protègent contre les abus et contre les limites de débit du service, qui sont partagées par tous les étudiants.

## 4. Comparaison des modèles (banc d'essai)

`python -m scripts.compare_llm` : 6 questions RAG et 6 QCM au format JSON par modèle, sur les mêmes tâches.

| Mesure | nemotron-3.5-**lightning**-30b-a3b | nemotron-3.5-**bolt**-e4b |
|--------|-----------------------------|---------------------|
| RAG : temps LLM médian | 5,1 s | **3,7 s** |
| RAG : temps LLM maximal | 21,4 s ⚠️ | **5,0 s** |
| RAG : tokens générés (moyenne) | 398 | 300 |
| RAG : réponses avec citations | 100 % | 100 % |
| RAG : citations inventées retirées | 0 | 0 |
| JSON : valide du 1er coup | 83 % (5/6) | 83 % (5/6) |
| JSON : temps médian | **2,4 s** | 2,9 s |
| JSON : échecs définitifs (3 essais) | 1 | **0** |

**Analyse** :
- Les deux modèles citent toujours leurs sources et n'en ont inventé aucune.
- Bolt est un peu plus rapide et plus régulier. Lightning a eu un pic à 21,4 s, qui vient probablement de la charge du service plutôt que du modèle.
- La **correction automatique du JSON** est utile : bolt a réussi au 2e essai là où il aurait échoué sans elle.
- Lightning a eu un **échec intermittent** sur un QCM. Relancé 3 fois, le même QCM a réussi du premier coup les 3 fois. La dernière erreur n'était pas conservée, donc la cause exacte n'a pas pu être lue ; c'est corrigé (`last_error` et journalisation de chaque essai raté).
- **L'échantillon est petit** (6 + 6 tâches) : ces écarts ne sont pas statistiquement significatifs, et la **qualité** des réponses n'est pas mesurée ici.

**Décision** : **on garde lightning par défaut** (modèle plus grand, réponses plus développées). Bolt reste une alternative documentée, activable dans `.env` (`LLM_MODEL`). La comparaison de **qualité** (fidélité aux sources, exactitude, avec évaluation humaine) aura lieu en **phase 16**, sur un jeu de test plus large.

## 5. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
alembic upgrade head                      # crée la table llm_usage
python -m scripts.compare_llm             # banc d'essai (environ 2 min)
cd ..
pytest -q                                 # 68 tests
```

**Consulter le journal** :
```powershell
docker exec tutor-postgres psql -U tutor -d tutor_db -c "select model, feature, count(*), sum(prompt_tokens+completion_tokens) as tokens, round(avg(latency_s)::numeric,2) as latence from llm_usage group by 1,2;"
```

## 6. Tests

| Fichier | Tests | Ce qui est vérifié |
|---------|-------|--------------------|
| `test_structured.py` | 5 | JSON valide du 1er coup et schéma ajouté au prompt ; ```` ```json ```` et texte autour tolérés ; invalide puis valide → 2 essais, la réponse fautive et l'erreur sont renvoyées au LLM, tokens et temps cumulés ; abandon après 3 essais avec diagnostic ; extraction JSON (objet, tableau, imbriqué, absent) |
| `test_llm_usage.py` | 7 | Appel réussi journalisé ; échec journalisé puis relancé ; quota de requêtes (le 4e appel est bloqué **sans** atteindre le LLM) ; quota de tokens ; échecs et jours précédents non comptés ; quota **par étudiant** ; appels sans utilisateur journalisés mais non limités |

## 7. Erreurs possibles et solutions

| Erreur | Cause | Solution |
|--------|-------|----------|
| `QuotaExceededError` | Limite du jour atteinte | Attendre le lendemain (UTC) ou augmenter les limites dans `.env` |
| `StructuredOutputError` | JSON invalide 3 fois de suite | Lire `last_error` ; simplifier le schéma ou le prompt ; essayer l'autre modèle |
| `relation "llm_usage" does not exist` | Migration non appliquée | `alembic upgrade head` |
| Temps de réponse très variable | Charge du service NVIDIA gratuit | Rien à faire côté code ; afficher un indicateur de chargement dans l'interface |

## 8. Critères de validation avant la phase 9

- [x] `generate_structured` : JSON validé par Pydantic, correction automatique, diagnostic en cas d'échec
- [x] Journal `llm_usage` (migration n° 2) alimenté par `TrackedLLM`
- [x] Quotas par étudiant et par jour, testés
- [x] Comparaison lightning / bolt chiffrée ; décision documentée
- [x] 68 tests + 2 tests d'intégration passent
