# PHASE 14 — Intégration ML avancée

**Objectif** : apporter une vraie dimension Machine Learning, avec des modèles **entraînés et évalués par nous**, et non simplement utilisés via une API.

| Partie | Modèle | Statut |
|--------|--------|--------|
| **B** | Prédiction de la maîtrise (réussite de la prochaine réponse) | ✅ Terminée |
| **A** | Classification de l'intention des questions | ✅ Terminée |

---

# PARTIE B — Prédiction de la maîtrise

## B.1 Données : ASSISTments 2009-2010 (option 2 choisie par l'étudiant)

Jeu de données **public et réel** : réponses d'élèves à une plateforme de tutorat en ligne de mathématiques (ASSISTments, Worcester Polytechnic Institute). Version « skill builder, corrected ».

| Mesure | Valeur |
|--------|--------|
| Source | Miroir du projet EduData (USTC), fichier `2009_skill_builder_data_corrected.zip` |
| Empreinte SHA-256 du zip | `10c4fa76ae9410d8577cf9604cf21f8eed029552717a4b281d64945cf44ebe46` (vérifiée à chaque téléchargement) |
| Lignes brutes | 401 756 |
| Après nettoyage | **259 399 réponses**, **4 163 élèves**, **111 compétences**, taux de réussite 65,8 % |

**Nettoyage** (documenté et reproductible) :
1. retrait des 63 755 lignes sans compétence ;
2. retrait des doublons d'une même réponse (un problème lié à plusieurs compétences apparaît plusieurs fois) : 54 896 lignes ;
3. conservation des seuls problèmes principaux (`original = 1`), sans les sous-questions d'aide : 23 706 lignes retirées.

**Les données ne sont pas versionnées** : le dépôt GitHub est public, et ces données sont fournies pour la recherche. `python -m scripts.ml.download_assistments` les retélécharge et vérifie leur empreinte. **Référence à citer dans le rapport** : Feng, M., Heffernan, N. T., & Koedinger, K. R. (2009). *Addressing the assessment challenge with an online system that tutors as it assesses.* User Modeling and User-Adapted Interaction, 19(3).

## B.2 Tâche et variables

**Tâche** : prédire si l'élève **réussit sa prochaine réponse** sur une notion, à partir de son historique **antérieur**. C'est une prédiction simplifiée **inspirée du Knowledge Tracing**, et non un modèle séquentiel complet (BKT, DKT).

**Variables** (`app/ai/ml/mastery_features.py`), limitées à celles qui existent **aussi** dans le tuteur, pour que le modèle soit utilisable dans l'application :

| Variable | Signification |
|----------|---------------|
| `n_prior` | Nombre de réponses précédentes sur la notion |
| `success_rate` | Taux de réussite lissé (réussites + 1) / (n + 2) |
| `recent_success` | Réussite moyenne des 3 dernières réponses |
| `ewma` | Moyenne mobile exponentielle des réussites (α = 0,3) |
| `last_correct` | La dernière réponse était-elle juste ? |
| `rule_mastery` | La règle de la phase 13 elle-même |
| `log_user_n_prior` | Expérience globale de l'élève (toutes notions) |
| `user_success_rate` | Niveau global de l'élève (toutes notions) |

**Cohérence entraînement / application** : la même définition existe en version vectorisée (pandas, entraînement) et en Python pur (application). **Un test vérifie que les deux donnent exactement les mêmes valeurs** sur 900 réponses aléatoires, ce qui évite l'écart entre entraînement et production (*training-serving skew*). Un autre test vérifie qu'**aucune information de la réponse à prédire** n'entre dans ses propres variables (absence de fuite).

## B.3 Protocole d'évaluation

- **Découpage par élève** (80 / 20, `GroupShuffleSplit`) : aucun élève n'apparaît à la fois en entraînement et en test. Un découpage aléatoire par ligne laisserait le modèle « reconnaître » les élèves et gonflerait les scores.
- **Validation croisée par élève** (3 plis, `GroupKFold`) sur l'entraînement, pour mesurer la stabilité.
- **Graine aléatoire fixée** (42) : deux exécutions donnent exactement les mêmes résultats (vérifié).
- Entraînement : 206 654 réponses (3 330 élèves) ; **test : 52 745 réponses (833 élèves jamais vus)**.

## B.4 Résultats (jeu de test)

| Méthode | AUC | Exactitude | F1 | Log-loss | Brier | AUC en validation croisée |
|---------|-----|------------|----|----------|-------|---------------------------|
| Classe majoritaire (toujours « réussite ») | 0,500 | 65,6 % | 0,792 | 0,644 | 0,226 | — |
| **Règle de la phase 13** | 0,656 | 67,1 % ¹ | 0,756 | ² | ² | — |
| Régression logistique | 0,715 | 71,1 % | 0,804 | 0,571 | 0,193 | 0,717 ± 0,005 |
| **Random Forest** (retenu) | **0,723** | **71,6 %** | **0,808** | **0,565** | **0,191** | 0,724 ± 0,005 |
| Random Forest + temps et indices ³ | 0,726 | 71,8 % | 0,809 | 0,561 | 0,189 | 0,727 ± 0,005 |

¹ Seuil optimisé sur l'entraînement (0,15), car la règle n'est pas une probabilité. ² Sans objet : la règle ne produit pas de probabilité calibrée (log-loss 2,34). ³ Variables propres à ASSISTments (temps de 1re réponse, recours aux indices), absentes du tuteur : pour analyse uniquement.

Figures (dans `intelligent-tutor/ml_models/mastery_prediction/`) : `roc_curves.png`, `confusion_matrix.png`, `feature_importance.png` ; détail complet dans `metrics.json`.

### Interprétation
1. **Le Machine Learning fait nettement mieux que la règle** : AUC 0,723 contre 0,656. La règle n'est pas mauvaise (meilleure que le hasard), mais elle est simpliste.
2. **Pourquoi ?** La variable la plus importante du Random Forest est **`user_success_rate`** (19,6 %), le **niveau général** de l'élève. La règle n'utilise que l'historique de la notion concernée. Sur la **première** question d'une notion, la règle donne 0 à tout le monde (segment rectiligne de sa courbe ROC), alors que le modèle s'appuie sur le niveau général.
3. **Les scores sont stables** : écart-type de 0,005 entre les plis.
4. **Le temps de réponse et les indices n'apportent presque rien** (+0,003 d'AUC). Ne pas les avoir dans le tuteur n'est pas un handicap.
5. Le Random Forest gagne peu sur la régression logistique (+0,008) : les relations sont en grande partie simples.

### Limites (à présenter honnêtement)
- **Changement de domaine** : le modèle a appris sur des **mathématiques de collège** (États-Unis), et il est appliqué à de l'**informatique de niveau ingénieur**. Les comportements d'apprentissage (réussir de plus en plus, effet du niveau général) sont génériques, mais **le transfert n'est pas garanti**. Il faudra le valider sur de vraies données du tuteur (perspective).
- **Granularité** : une « compétence » ASSISTments est plus fine qu'un chapitre du tuteur. Le modèle est appliqué au niveau du chapitre.
- **Réponses binaires** : ASSISTments note juste ou faux ; dans le tuteur, une question ouverte reçoit une note partielle, convertie en juste si elle obtient au moins la moitié des points.
- Ce n'est **pas** un modèle séquentiel de type DKT. Ces modèles, à base de LSTM, sont une perspective naturelle (phase 15 ou suite du projet).

## B.5 Intégration dans le tuteur

- `app/ai/ml/mastery_model.py` charge le modèle s'il existe. **Sans modèle, l'application fonctionne normalement** et n'affiche simplement pas la prédiction. Un modèle illisible est aussi ignoré sans planter (testé).
- `GET /api/progress/chapters` renvoie `ml_success_probability` pour chaque chapitre commencé.
- Page **Ma progression** : nouvelle colonne « Prochaine question (IA) », avec une note expliquant l'origine du modèle.
- **Le statut affiché (maîtrisé, en cours…) reste calculé par la règle** de la phase 13 : elle est explicable et mesure une maîtrise, alors que le modèle prédit la réussite de la **prochaine** question (pour un élève sans historique, il prédit simplement la moyenne, environ 55 %). Les deux indicateurs sont complémentaires.
- **Sécurité** : `joblib` utilise `pickle`, qui peut exécuter du code au chargement. On ne charge **que** le fichier produit par notre script, à un chemin fixe ; jamais un fichier fourni par un utilisateur.

Exemples de prédictions du modèle intégré :

| Situation | P(réussite à la prochaine question) |
|-----------|-------------------------------------|
| Aucune réponse | 0,55 |
| 3 échecs sur la notion | 0,24 |
| 3 réussites sur la notion | 0,83 |
| 3 réussites, mais élève globalement faible | 0,78 |

## B.6 Fichiers

```
backend/
├── app/ai/ml/mastery_features.py     ← variables (version entraînement + version application)
├── app/ai/ml/mastery_model.py        ← chargement et prédiction
├── app/services/progress_service.py  ← + ml_success_probability par chapitre
├── app/schemas/progress.py           ← + ml_success_probability
├── scripts/ml/download_assistments.py
└── scripts/ml/train_mastery.py
ml_models/mastery_prediction/         ← metrics.json, roc_curves.png, confusion_matrix.png,
                                         feature_importance.png (versionnés) ; model.joblib (34 Mo, non versionné)
ml_data/raw/                          ← données ASSISTments (non versionnées)
tests/test_ai/test_mastery_features.py (5) · tests/test_db/test_mastery_model.py (4)
frontend/src/pages/ProgressPage.tsx   ← colonne « Prochaine question (IA) »
```

## B.7 Reproduire

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.ml.download_assistments      # 9 Mo, empreinte vérifiée
python -m scripts.ml.train_mastery             # environ 1 minute
```

---

# PARTIE A — Classification de l'intention (module 1 : NLP)

## A.1 Les 6 intentions

| Intention | Exemple | Réaction du tuteur |
|-----------|---------|--------------------|
| `CONCEPT_DEFINITION` | « c'est quoi un tuple ? » | Réponse RAG |
| `EXPLANATION` | « pourquoi normaliser avant un k-means ? » | Réponse RAG |
| `EXERCISE_GENERATION` | « donne-moi un QCM sur les listes » | Réponse RAG + bouton **« Générer cet exercice »** |
| `ANSWER_CORRECTION` | « j'ai répondu B, c'est juste ? » | Réponse RAG + lien vers les exercices notés |
| `COURSE_SUMMARY` | « résume le chapitre sur les CNN » | Réponse RAG + lien vers la bibliothèque |
| `OTHER` | « bonjour », « merci », « recette du couscous » | Réponse courte de **conversation**, sans l'avertissement « hors cours » |

L'intention est **enregistrée** avec chaque message (`messages.intent`) et renvoyée à l'interface (`intent`, `intent_method`, `mode`).

## A.2 Données

| Jeu | Taille | Origine | Rôle |
|-----|--------|---------|------|
| **Test** (`datasets/intents/test.csv`) | 90 (15 par classe) | **Écrit à la main**, AVANT la génération, avec fautes, abréviations et style familier | Évaluation finale uniquement |
| **Entraînement** (`datasets/intents/train.csv`) | 498 (≈ 83 par classe) | **Semi-synthétique** : généré par le LLM (nemotron-3.5-lightning) à partir de la seule **définition** de chaque intention, × 5 matières × 5 styles d'écriture ; dédoublonné ; aucune phrase identique au test | Apprentissage et validation croisée |

Contrôle de qualité de l'entraînement : bonne qualité générale, mais **bruit d'étiquetage** (messages ambigus, par exemple « redonne-moi la définition d'un epoch et pourquoi… », étiqueté *explication*).

## A.3 Modèles comparés

1. **Règles** (`app/ai/nlp/intent_rules.py`) : mots-clés normalisés (sans accents ni apostrophes), testés dans un ordre fixe ; « OTHER » par défaut.
2. **TF-IDF** (mots 1-2 grammes, ± caractères 2-5 grammes, utiles pour les fautes de frappe) + **régression logistique** ou **SVM linéaire calibré**, avec C ∈ {0,3 ; 1 ; 3 ; 10}, soit 16 candidats.
3. **Choix par validation croisée stratifiée (5 plis) sur l'entraînement seulement**, critère F1 macro. Le test n'intervient pas dans ce choix → retenu : **TF-IDF mots + caractères + SVM, C = 3** (F1 CV 0,921 ± 0,016).

## A.4 Résultats sur le test (90 questions écrites à la main)

| Méthode | Exactitude | F1 macro |
|---------|------------|----------|
| Règles seules | 0,911 | 0,912 |
| Régression logistique (meilleure en CV) | 0,867 | 0,866 |
| SVM retenu | 0,856 | 0,854 |
| Hybride « ML, règles si confiance < 0,45 » | 0,878 | 0,877 |
| **Règles d'abord, puis ML** (v1) | 0,933 | 0,931 |
| **Règles d'abord + salutations, puis ML (v2, DÉPLOYÉ)** | **0,944** | **0,944** |

Matrices de confusion : `ml_models/intent_classifier/confusion_matrix_ml.png` et `confusion_matrix_rules.png` ; détail dans `metrics.json`.

Détail par classe de la stratégie déployée : F1 de 1,00 pour *résumé* et *exercice*, 0,97 *explication*, 0,91 *définition*, 0,90 *correction*, 0,89 *autre*. Les règles décident pour 86 % des messages et le ML pour 14 %.

## A.5 Analyse (point fort pour le rapport)

1. **Le ML seul fait moins bien que les règles sur de vraies questions** (0,854 contre 0,912), alors qu'il semblait excellent en validation croisée (0,921). **Des données d'entraînement générées par un LLM surestiment les performances d'environ 7 points** : le modèle apprend les tics d'écriture du générateur. L'exemple le plus parlant : **« bonjour » était classé comme demande de résumé**, parce que le LLM avait écrit beaucoup de messages du type « Bonjour, j'aimerais un récapitulatif… ».
2. **Sans un jeu de test écrit à la main et séparé, on ne l'aurait jamais vu.**
3. Règles et ML sont **complémentaires** : quand une règle se déclenche, elle a raison à 96 % ; le ML ne traite que les messages sans mot-clé, que les règles ne savaient pas classer.
4. Erreurs restantes : messages réellement **ambigus** (« Voici ma définition du surapprentissage… Est-ce bon ? » est à la fois une définition et une demande de correction) et questions **hors sujet formulées comme des questions de cours** (« c'est quoi la capitale du Canada »).

## A.6 Biais et limites (à présenter honnêtement)

- **Biais d'auteur** : j'ai écrit à la fois les règles et le jeu de test, ce qui avantage les règles.
- **Choix après le test** : la stratégie « règles d'abord » (v1), puis la règle de **salutation** (v2), ont été décidées **après** l'analyse des erreurs du test. Leurs scores (0,931 et 0,944) sont donc **optimistes**. Seul le protocole des modèles ML (choix par validation croisée) est entièrement propre.
- **Test petit** (90 questions) : un écart de 1 point = moins d'une question.
- ➡️ **Remède prévu** : un **nouveau jeu de test d'environ 30 questions écrites par l'étudiant** (sans voir les règles), pour une mesure indépendante, en phase 16.

## A.7 Intégration

- `app/ai/nlp/intent.py` : `classify_intent()` applique les règles d'abord, puis le modèle ML s'il est disponible, sinon « OTHER ». Un modèle absent ou illisible ne casse pas l'application (testé).
- `app/ai/rag/pipeline.py` : nouveau **mode `small_talk`**. Une intention `OTHER` sans passage pertinent reçoit une réponse de conversation, sans l'avertissement « hors cours ». Le mode `out_of_scope`, avec avertissement, reste utilisé si l'intention n'est pas `OTHER`. Prompt `rag-v3`.
- `app/services/chat_service.py` : intention calculée, enregistrée et renvoyée.
- `ChatPage.tsx` : bouton « Générer cet exercice » et liens selon l'intention ; badge « Hors cours » seulement en mode `out_of_scope`.

**Essai réel** :

| Message | Intention (méthode) | Mode |
|---------|---------------------|------|
| « bonjour ! » | OTHER (règle de salutation) | small_talk : « Bonjour ! 😊 Ravi de te retrouver… » |
| « c'est quoi un tuple » | CONCEPT_DEFINITION (règles) | grounded, 1 source |
| « donne moi un qcm sur les listes python » | EXERCISE_GENERATION (règles) | grounded + bouton |
| « merci pour ton aide » | OTHER (ML) | small_talk |
| « Quelle est la recette du couscous ? » | OTHER (ML) | small_talk : refus poli |

## A.8 Fichiers et reproduction

```
datasets/intents/test.csv  (90, main)        datasets/intents/train.csv  (498, semi-synthétique)
backend/app/ai/nlp/intent_rules.py           backend/app/ai/nlp/intent.py
backend/scripts/ml/build_intent_dataset.py   backend/scripts/ml/train_intent.py
ml_models/intent_classifier/                 ← metrics.json, matrices de confusion (versionnés) ; model.joblib (non versionné)
tests/test_ai/test_intent.py (16) · tests/test_rag/test_pipeline.py (+2) · tests/test_api/test_endpoints.py (+1)
```

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
python -m scripts.ml.train_intent            # ~15 s (le jeu d'entraînement est déjà dans le dépôt)
# (facultatif) régénérer le jeu d'entraînement : python -m scripts.ml.build_intent_dataset
```

---

# Bilan de la phase 14

| Critère | Statut |
|---------|--------|
| Modèle de maîtrise entraîné sur données réelles, comparé à la règle (AUC 0,723 contre 0,656) | ✅ |
| Classifieur d'intentions : règles, LogReg, SVM ; Accuracy, Precision, Recall, F1, matrice de confusion | ✅ |
| Protocoles sans fuite (découpage par élève ; choix par validation croisée ; test indépendant) | ✅ |
| Modèles intégrés dans l'application, qui fonctionne aussi sans eux | ✅ |
| Biais et limites documentés | ✅ |
| Tests : **179 backend** + 3 frontend | ✅ |
| Nouveau jeu de test d'intentions écrit par l'étudiant | ⏳ phase 16 |

## Incident technique : rechargement automatique

Pour la 3e fois, le serveur backend servait un **ancien code** après modification. La détection native des modifications de fichiers est peu fiable sur cette machine. **Solution vérifiée** : la scrutation régulière des fichiers.
- Backend : lancer avec `$env:WATCHFILES_FORCE_POLLING="true"` avant `uvicorn … --reload` (modification détectée et rechargée, vérifié).
- Frontend : `watch: { usePolling: true }` dans `vite.config.ts` (vérifié).
