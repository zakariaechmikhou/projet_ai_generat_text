# PHASE 15 — Expérimentations Deep Learning

**Objectif** : montrer clairement l'usage du Deep Learning dans le tuteur, avec des **expériences mesurées**, et expliquer les notions clés (exigence § 6 du cahier des charges).

**Contrainte matérielle** : carte AMD RX 5700 XT, donc **pas de CUDA**. Tout tourne sur le **processeur** (PyTorch 2.15 CPU, 6 cœurs, 16 Go). Les modèles choisis sont de taille raisonnable, et les temps de calcul sont mesurés.

---

## Partie 1 — Notions clés (à reprendre dans le rapport)

### 1.1 Qu'est-ce qu'un Transformer ?
Un **Transformer** (Vaswani et al., 2017, « *Attention Is All You Need* ») est une architecture de réseau de neurones pour les séquences (texte), fondée sur le **mécanisme d'attention** plutôt que sur la récurrence.
- Chaque mot est représenté par un vecteur. Grâce à la **self-attention**, chaque mot « regarde » tous les autres mots de la phrase et construit une représentation qui dépend du **contexte** : softmax(QKᵀ/√d)·V, avec des requêtes Q, des clés K et des valeurs V.
- Plusieurs **têtes d'attention** capturent des relations différentes ; des **blocs empilés** (attention + réseau dense + connexions résiduelles + normalisation) affinent la représentation couche après couche.
- Tous les mots sont traités **en parallèle**, ce qui permet d'entraîner sur d'énormes corpus.
- Familles : **encodeurs** (BERT, CamemBERT, XLM-R) pour comprendre ; **décodeurs** (GPT, Llama, Nemotron) pour générer.

### 1.2 Le fonctionnement des embeddings
Un **embedding** est un vecteur de nombres réels (768 ou 2048 dimensions ici) qui représente le **sens** d'un texte. Des textes de sens proche ont des vecteurs proches, et on mesure cette proximité par la **similarité cosinus**. Un modèle d'embeddings de phrases (comme e5) est un Transformer encodeur entraîné de façon **contrastive** : il apprend à rapprocher une question du passage qui y répond, et à éloigner les passages sans rapport. C'est ce qui permet la **recherche sémantique** du RAG : retrouver « Le dropout » pour « désactiver des neurones au hasard pendant l'apprentissage », sans mot commun.

### 1.3 Entraînement et inférence
| | Entraînement | Inférence |
|---|---|---|
| But | Ajuster les **poids** du réseau pour minimiser une erreur | **Utiliser** le réseau pour prédire |
| Calcul | Propagation avant + **rétropropagation** du gradient + mise à jour (optimiseur) | Propagation avant seulement |
| Coût | Très élevé (GPU, jours, voire semaines, pour un grand modèle) | Faible à modéré |
| Dans le projet | **Fine-tuning de CamemBERT** (§ 2.3), modèles scikit-learn (phase 14) | Embeddings (NVIDIA, e5), reranker, LLM, CamemBERT une fois affiné |

### 1.4 Modèle pré-entraîné et modèle affiné (fine-tuné)
- **Pré-entraîné** : entraîné par d'autres (Meta, Google, NVIDIA…) sur d'immenses corpus, par une tâche auto-supervisée (deviner un mot masqué, le mot suivant…). Il a acquis une connaissance générale de la langue. **Nous l'utilisons tel quel** (en inférence).
- **Affiné (fine-tuné)** : on **continue l'entraînement** d'un modèle pré-entraîné sur **notre** tâche et **nos** données (ici, les 6 intentions). Tous les poids sont légèrement modifiés et une **tête de classification** est ajoutée.
- **LoRA** (facultatif selon le cahier des charges) : n'entraîne que de petites matrices ajoutées, et gèle le reste. **Non réalisé** : sans GPU, l'intérêt de LoRA (économiser la mémoire GPU) est limité, et un fine-tuning complet de CamemBERT-base reste faisable sur CPU.

### 1.5 Rôle du Deep Learning dans le RAG et le NLP du tuteur
| Composant | Modèle (Deep Learning) | Entraîné par nous ? |
|-----------|------------------------|---------------------|
| Embeddings des cours et des questions | nemotron-3.5-embed-1b (API NVIDIA) ; e5-base (local, comparaison) | Non, **pré-entraîné**, utilisé en inférence |
| Reranking (expérience) | Cross-encoders mMiniLM, bge-reranker-v2-m3 | Non, pré-entraîné |
| Génération (réponses, exercices, correction) | LLM nemotron-3.5-lightning (API NVIDIA) | Non, pré-entraîné |
| Classification d'intentions (expérience) | **CamemBERT affiné** | **Oui : fine-tuning réalisé** (§ 2.3) |
| Prédiction de maîtrise, intentions (TF-IDF) | Random Forest, SVM (ML classique, phase 14) | **Oui** |

⚠️ **Honnêteté** (exigence du cahier des charges) : le tuteur **n'a pas entraîné** de LLM ni de modèle d'embeddings. Il les **utilise**. Les modèles que nous avons **entraînés** sont les modèles scikit-learn de la phase 14 et le **CamemBERT affiné** de cette phase.

---

## Partie 2 — Expériences

### 2.1 Recherche du RAG : lexical, embeddings, reranking (§ 12 : « comparer vectoriel seul et vectoriel + reranking »)

**Protocole**
- **Jeu de test** : `datasets/retrieval/test.jsonl`. Il contient **40 questions écrites à la main**, chacune annotée avec la ou les sections du cours qui y répondent. Le script vérifie que chaque section annotée existe.
- **Pertinence** : jugée au niveau de la **section**, avec la clé `fichier#section` ; les doublons sont retirés.
- **Métriques** : `app/ai/evaluation/retrieval_metrics.py`, testé par 5 tests calculés à la main.
- **Rerankers** : ils reclassent les **20 premiers candidats NVIDIA**.
- **Machine** : CPU 6 cœurs, sans GPU.
- **Script** : `python -m scripts.ml.eval_retrieval`. Les résultats sont enregistrés dans `ml_models/retrieval_eval/results.json`, avec le détail des résultats question par question.

**Résultats**

| Méthode | Hit@1 | Hit@3 | Hit@5 | R@5 | MRR | nDCG@5 | Temps / question |
|---|---|---|---|---|---|---|---|
| TF-IDF (lexical, sans DL) | 0,450 | 0,650 | 0,775 | 0,750 | 0,587 | 0,611 | 0,003 s |
| e5-base (local, 278 M) | 0,500 | 0,825 | 0,825 | 0,775 | 0,660 | 0,662 | 0,03 s |
| **NVIDIA nemotron-embed-1b (API, en production)** | **0,725** | 0,925 | **1,000** | **0,975** | **0,844** | 0,869 | 0,20 s |
| NVIDIA + reranker mMiniLM (118 M) | 0,700 | 0,925 | 0,950 | 0,925 | 0,810 | 0,826 | 1,6 s |
| NVIDIA + reranker bge-v2-m3 (568 M) | 0,725 | **0,950** | 1,000 | 0,975 | 0,845 | **0,873** | 14,5 s |

**Analyse**
1. **Les embeddings neuronaux battent nettement la recherche lexicale.** Le MRR passe de 0,587 (TF-IDF) à 0,844 (NVIDIA). Les questions des étudiants n'emploient pas toujours les mots du cours ; la représentation sémantique comble cet écart.
2. **La taille du modèle compte.** e5-base, avec 278 M de paramètres et 768 dimensions, est bien en dessous de NVIDIA, qui a environ 1 milliard de paramètres et 2048 dimensions : MRR 0,660 contre 0,844. Ce résultat justifie le choix de l'API (décision du 2026-12-10).
3. **Le reranking n'apporte rien de significatif ici.**
   - Le grand reranker gagne +0,001 de MRR et +0,004 de nDCG, c'est-à-dire **une seule question** améliorée sur 40, pour un temps de réponse **70 fois plus long** (14,5 s contre 0,2 s) sur notre CPU.
   - Le petit reranker **dégrade** les résultats : MRR 0,810.
   - Explication : NVIDIA classe déjà la bonne section dans le top 5 pour **100 %** des questions, donc il reste très peu de marge.
4. **Décision : le reranker n'est pas intégré au tuteur.** Il reste possible en option si le corpus grossit, si les embeddings deviennent moins bons, ou avec un GPU.

**Limites (honnêteté)**
- 40 questions, c'est peu : un écart de 0,025 en Hit@1 correspond à une seule question.
- Les questions et les annotations ont été écrites par le même auteur que les cours.
- Les latences NVIDIA incluent le réseau.
- e5 a été évalué en mémoire ; NVIDIA a été évalué via Qdrant, avec le même classement cosinus.

### 2.2 Classification d'intentions : embeddings gelés contre fine-tuning (§ 6)

**Protocole**
- Les données et le jeu de test sont les mêmes qu'en phase 14 :
  - entraînement : `datasets/intents/train.csv`, 498 questions **semi-synthétiques générées par LLM** ;
  - test : `test.csv`, **90 questions écrites à la main**.
- **Le test n'a servi à aucun choix.**
- Script : `python -m scripts.ml.train_intent_dl [--epochs N --lr X --out fichier.json]`.
- Résultats : `ml_models/intent_classifier/dl_experiments_run1_4epochs.json` et `dl_experiments_run2_10epochs.json`.

**A. e5-base gelé + régression logistique**
- Le Transformer n'est **pas modifié**. Il sert à transformer chaque question en vecteur de 768 dimensions.
- Une régression logistique est entraînée sur ces vecteurs. C = 30, choisi par validation croisée 5 plis sur l'entraînement, avec un F1 de validation croisée de 0,933.
- L'encodage des 588 questions prend environ 10 s sur le CPU.

**B. Fine-tuning complet de CamemBERT-base**
- 110,6 M de paramètres, **tous réentraînés**, plus une tête de classification à 6 classes.
- Réglages : AdamW, weight decay 0,01, warmup 10 %, lots de 16, 64 tokens, gradient clipping 1,0, graine 42.
- 10 % de l'entraînement (50 questions) servent de **validation**.

| Essai | Époques | lr | Perte finale | F1 validation | Temps CPU |
|---|---|---|---|---|---|
| 1 (réglages fixés à l'avance) | 4 | 3e-5 | 1,27 | 0,901 | 3 min 44 |
| 2 | 10 | 5e-5 | 0,095 | **1,000** | 8 min 55 |

- **Essai 1 : sous-apprentissage.** La perte est restée proche de ln 6 ≈ 1,79, le niveau d'un modèle qui répond au hasard. 112 pas d'optimisation ne suffisent pas.
- **Essai 2** : courbe d'apprentissage normale (perte par époque : 1,77 → 1,50 → 0,96 → 0,56 → 0,33 → … → 0,09).
- **L'essai 2 est retenu d'après la validation**, et non d'après le test.

**Résultats sur le test écrit à la main (F1 macro)**

| Méthode | Modèle seul | Règles d'abord, puis modèle |
|---|---|---|
| Règles seules (phase 14) | – | 0,912 |
| TF-IDF + SVM (phase 14, **déployé**) | 0,854 | **0,944** |
| **e5 gelé + régression logistique** | **0,899** | 0,932 |
| CamemBERT affiné, essai 1 (sous-entraîné) | 0,698 | 0,930 |
| CamemBERT affiné, essai 2 (retenu) | 0,850 | 0,918 |

Temps d'inférence de CamemBERT : environ 10 ms par question sur le CPU.

**Analyse**
1. **Le meilleur modèle seul est un Transformer gelé.** e5 + régression logistique obtient 0,899, contre 0,854 pour le SVM. Ses représentations sémantiques, pré-entraînées sur un très grand corpus, **généralisent mieux** vers des questions écrites par un humain.
2. **Le fine-tuning sur-apprend le style du LLM générateur.**
   - CamemBERT atteint **1,000 en validation** mais seulement **0,850 sur le test**.
   - La validation est tirée des mêmes données générées : elle est donc **trop optimiste**. C'est le même phénomène qu'en phase 14 : la validation croisée du SVM donnait 0,921 et le test 0,854.
   - Avec seulement 498 exemples peu variés, ajuster 110 M de paramètres revient à apprendre les tournures du LLM plutôt que l'intention.
3. **Une fois combinées aux règles, toutes les méthodes se valent** (0,918 à 0,944). Les règles traitent environ 86 % des messages ; un écart de 0,01 représente environ une question sur 90.
4. **Décision : le tuteur reste en « règles + SVM TF-IDF »** :
   - c'est le meilleur score combiné ;
   - il ne nécessite pas PyTorch en production ;
   - il prend environ 1 ms par question.

   Les poids de CamemBERT affiné ne sont **pas conservés** : c'est un modèle d'expérience, non déployé, et il pèse environ 440 Mo.
5. **Piste** : avec de **vraies** questions d'étudiants collectées par le tuteur, le fine-tuning deviendrait pertinent. C'est exactement le cas où il bat les approches gelées.

**Limites** : test de 90 questions écrites par l'auteur des règles ; un seul essai par configuration (graine 42), donc la variance n'est pas mesurée ; validation de seulement 50 questions.

---

## Partie 3 — Bilan de la phase 15

| Question | Réponse mesurée |
|---|---|
| Le Deep Learning améliore-t-il la recherche du RAG ? | **Oui, fortement** : MRR 0,844 (embeddings NVIDIA) contre 0,587 (TF-IDF) |
| Le reranking (cross-encoder) aide-t-il ? | **Non, sur notre corpus** : +0,001 de MRR pour une latence multipliée par 70 → non intégré |
| Un modèle local (e5) peut-il remplacer l'API ? | Possible (`EMBEDDING_PROVIDER=local`, sans réseau, 0,03 s), mais nettement moins bon (MRR 0,660) |
| Le fine-tuning de CamemBERT bat-il le ML classique ? | Non avec des données synthétiques : 0,850 contre 0,854 (SVM) ; **e5 gelé est meilleur (0,899)** |
| Qu'avons-nous **entraîné** nous-mêmes ? | CamemBERT (fine-tuning complet, 2 essais), régression logistique sur e5, et les modèles de la phase 14. Le LLM, les embeddings et les rerankers sont **utilisés pré-entraînés** |

**Fichiers de la phase**
- `app/ai/rag/embeddings.py` : ajout de `LocalEmbeddingProvider` (e5).
- `app/ai/evaluation/retrieval_metrics.py` : métriques P@K, R@K, Hit@K, MRR et nDCG, avec `tests/test_ai/test_retrieval_metrics.py`.
- `datasets/retrieval/test.jsonl` : jeu de test de recherche.
- `scripts/ml/eval_retrieval.py` et `scripts/ml/train_intent_dl.py` : scripts des deux expériences.
- `ml_models/retrieval_eval/results.json` et `ml_models/intent_classifier/dl_experiments_run*.json` : résultats.

**Reproduire** (Windows, dans `intelligent-tutor\backend`, venv activé, Docker lancé) :
```
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dl.txt
python -m scripts.ml.eval_retrieval                 # environ 15 min (grand reranker sur CPU) ; --skip-large : environ 2 min
python -m scripts.ml.train_intent_dl --epochs 10 --lr 5e-5 --out dl_experiments_run2_10epochs.json   # environ 10 min
```
