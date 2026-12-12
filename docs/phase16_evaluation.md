# PHASE 16 — Tests et évaluation scientifique

**Objectif** : mesurer la qualité réelle du tuteur sur des jeux de test indépendants, corriger les défauts découverts et documenter honnêtement les limites (cahier des charges § 12).

| Étape | Contenu | Statut |
|---|---|---|
| 16.1 | Base de données de test séparée | ✅ |
| 16.2 | Nouveau test des intentions (36 messages difficiles) | ✅ |
| 16.3 | Correction LLM contre correction humaine (MAE, RMSE, corrélation) | 🔄 accord avec un 2e correcteur IA mesuré ; notes humaines à saisir |
| 16.4 | Qualité des réponses du RAG de bout en bout | ✅ (3 défauts trouvés et corrigés) |
| 16.5 | Tests de bout en bout de l'interface (Playwright) | ✅ 7 tests |
| 16.6 | Bilan | ✅ |

---

## 16.1 Base de données de test séparée

**Avant** : `pytest` utilisait la base de développement `tutor_db`. Chaque test était annulé à la fin, mais les tests dépendaient tout de même de son contenu.

**Maintenant** : [tests/conftest.py](../intelligent-tutor/tests/conftest.py) procède ainsi.
1. **Avant tout import de l'application**, il redirige `DATABASE_URL` vers `tutor_db_test`. Le nom de cette base est le nom de la base de développement suivi de `_test`, et il peut être remplacé par la variable `TEST_DATABASE_URL`.
2. **Garde-fou** : il refuse toute base dont le nom ne se termine pas par `_test`. Ce point a été vérifié : avec `tutor_db`, on obtient `AssertionError`.
3. Au lancement, il **crée** la base si besoin, applique les **migrations Alembic** et lance le **seed** (5 matières, 25 chapitres, 159 notions).
4. Chaque test tourne dans une transaction annulée. Après la suite complète, la base de test contient **0 utilisateur**.

## 16.2 Intentions : nouveau jeu de test « difficile »

**Jeu** : [datasets/intents/test_v2_hard.csv](../intelligent-tutor/datasets/intents/test_v2_hard.csv), 36 messages (6 par intention).
- Il contient volontairement des cas difficiles : style SMS et fautes (« c koi un hyperparamètre »), anglais, darija (« salam »), intentions implicites (« teste moi sur les dictionnaires »).
- Le modèle déployé est évalué **sans réentraînement ni réglage** : `python -m scripts.ml.eval_intent_testset datasets/intents/test_v2_hard.csv`.

| Jeu de test | Déployé (règles puis ML), F1 macro | ML seul |
|---|---|---|
| Phase 14 : 90 questions « normales » | 0,944 | 0,854 |
| **Phase 16 : 36 questions difficiles** | **0,828** (accuracy 0,833) | 0,802 |

- **Les règles** se déclenchent sur 61 % des messages et sont **justes à 100 %** quand elles se déclenchent.
- **Les 6 erreurs viennent toutes du ML.** Exemples : « ça veut dire quoi epoch » est prédit OTHER ; « F1-score ? » est prédit ANSWER_CORRECTION ; « j'en ai marre des maths » est prédit ANSWER_CORRECTION.
- **Conséquence pour l'étudiant : faible.** L'intention ne change que le bouton d'action proposé et le mode bavardage ; la recherche et la réponse du RAG n'en dépendent pas.
- **Les règles n'ont pas été modifiées après ce test**, pour ne pas contaminer la mesure.

⚠️ **Limite** : ces 36 messages ont été rédigés par l'assistant IA, qui **connaît les règles**. Ils ont été écrits « difficiles » volontairement, mais un test vraiment indépendant devrait être écrit par des personnes qui ne connaissent pas le système. La même commande permet d'évaluer un tel fichier.

## 16.3 Correction automatique contre correction humaine

**Jeu** : [datasets/grading/items.jsonl](../intelligent-tutor/datasets/grading/items.jsonl).
- 8 questions ouvertes, couvrant les 5 matières, chacune avec un barème et une réponse de référence.
- 3 réponses par question : bonne, partielle, fausse, soit **24 copies**.
- ⚠️ Ces copies sont **synthétiques** : elles ont été rédigées par l'assistant IA et ne viennent pas de vrais étudiants. Les **notes humaines** sont celles de l'étudiant porteur du projet.

**Protocole à l'aveugle** (`scripts/ml/eval_grading.py`) :
1. `prepare` : le correcteur du tuteur (médiane de 3 corrections) note les 24 copies. Les notes sont enregistrées dans `llm_grades.json`. La grille humaine `human_grades.csv` est créée **sans les notes du LLM**, dans un ordre mélangé.
2. Le correcteur humain remplit `note_humaine` sans ouvrir `llm_grades.json`.
3. `compare` calcule le MAE et le RMSE (en points et en % de la note maximale), le biais (le LLM est-il plus sévère ou plus généreux ?), les corrélations de Pearson et de Spearman, l'accord exact et l'accord à ±0,5 point. Les résultats sont aussi donnés par qualité de copie, avec les 5 plus grands écarts.

Les métriques sont testées sur des valeurs calculées à la main dans `tests/test_ai/test_grading_agreement.py`.

**Résultats provisoires : accord avec un second correcteur IA** (`compare --second-ai`, fichier `comparison_second_ai.json`)

En attendant les notes humaines, l'assistant IA (Claude, un modèle différent du LLM NVIDIA du tuteur) a noté les 24 copies, critère par critère, **avant** de voir les notes du tuteur. Ces notes sont dans un fichier **séparé**, `assistant_grades.csv`. ⚠️ **Ce n'est pas une validation humaine** : c'est un accord **entre deux IA**.

| Mesure | Toutes (24) | Bonnes (8) | Partielles (8) | Fausses (8) |
|---|---|---|---|---|
| MAE (points) | **0,083** | 0 | 0,188 | 0,062 |
| RMSE (points) | 0,204 | 0 | 0,306 | 0,177 |
| MAE (% de la note max) | 3,8 % | 0 % | 8,3 % | 3,1 % |
| Biais (LLM − référence) | 0,00 | 0 | −0,06 | +0,06 |
| Corrélation de Pearson / Spearman | 0,976 / 0,957 | – | 0,57 / 0,62 | 0,97 / 1,00 |
| Accord exact / à ±0,5 point | 83 % / **100 %** | 100 % | 62 % / 100 % | 88 % / 100 % |

**Lecture**
- Les deux correcteurs sont presque toujours d'accord. Aucun écart ne dépasse un demi-point.
- **Les désaccords se concentrent sur les copies partielles**, ce qui est attendu : il faut y juger si une réponse vague mérite un demi-point. Exemples : « le modèle apprend trop » (0 contre 0,5) ; une explication de code sans le filtre (0 contre 0,5).
- **Limites** :
  1. Deux IA peuvent partager les mêmes biais : l'accord entre elles ne prouve pas la justesse.
  2. Les copies ont été écrites par l'assistant lui-même avec une qualité voulue (bonne / partielle / fausse). Elles sont donc **plus faciles à noter** que de vraies copies, souvent ambiguës.
  3. 24 copies seulement.

**Résultats humains** : *(à venir — l'étudiant ou un enseignant remplit `human_grades.csv`, puis `compare`)*

## 16.4 Qualité des réponses du RAG de bout en bout

**Protocole** : `python -m scripts.ml.eval_rag_answers`. On appelle le **vrai pipeline du chat** : intention, recherche, LLM, contrôle des citations.
- **Jeu de test** : 60 messages :
  - les 40 questions du cours de la phase 15 (sections annotées) ;
  - 20 messages hors cours dans [datasets/rag/out_of_scope.jsonl](../intelligent-tutor/datasets/rag/out_of_scope.jsonl) : 9 hors informatique, 6 en informatique mais absents des cours, 5 de bavardage.
- **Mesures** : bon mode de réponse, citations présentes, bonnes sections citées, citations inventées, refus des sujets hors domaine.
- La **fidélité** (la réponse dit-elle seulement ce que disent les sources ?) n'est **pas jugée par un LLM**, qui se jugerait lui-même. Le fichier `ml_models/rag_eval/faithfulness_review.csv` est prévu pour une relecture humaine.

### Trois défauts découverts et corrigés

| # | Défaut observé | Cause | Correction |
|---|---|---|---|
| 1 | **10 questions du cours sur 40 refusées** (« hors cours ») | Seuil de pertinence 0,35 calibré en phase 7 sur 18 questions qui reprenaient le vocabulaire du cours. Les reformulations (« une fonction qui s'appelle elle-même ») ont des scores plus bas | Seuil **0,30**. Scores bruts mesurés : hors cours ≤ 0,276 ; cours ≥ 0,318, sauf 4 questions |
| 2 | « Qui a gagné la coupe du monde 2022 ? » classé **bavardage** : le LLM a répondu sur le fond, et **faux** (« la France éliminée en quarts ») | Le mode bavardage était choisi pour toute intention OTHER, y compris quand elle était devinée par le ML | Bavardage **seulement si OTHER vient des règles** (salutations, remerciements, précises à 100 %). Sinon : mode hors cours, avec avertissement imposé par le code |
| 3 | En mode hors cours, le LLM répondait quand même sur la TVA, la loi d'Ohm ou la capitale de l'Australie, **malgré la consigne** | Une consigne dans le prompt ne suffit pas | Prompt **rag-v4** : le LLM **classe** seulement le domaine (1ʳᵉ ligne « DOMAINE: … ») et **le code remplace toute la réponse** par un refus fixe si le domaine est « autre » |

Deux tests unitaires ont été ajoutés pour les défauts 2 et 3. **187 tests backend.**

### Résultats avant et après

| Mesure | Avant | Après correction 1 et 2 | Après correction 3 (final) |
|---|---|---|---|
| Bon mode de réponse (60 messages) | 0,733 | 0,917 | **0,917** |
| Questions du cours traitées (sur 40) | 30 | 36 | **36** |
| Hors cours détectés (sur 15) | 15* | 15 | **15** |
| Salutations en mode bavardage (sur 5) | 4 | 4 | **4** (« tu es qui ? » → hors cours) |
| Hors informatique : refus imposé par le code | – | – | **7 / 9** |
| Informatique hors cours refusée à tort | – | – | **0 / 6** |
| Réponses fondées citant ≥ 1 source | 100 % | 97 % | **100 %** |
| … citant une section **pertinente** | 97 % | 92 % | **92 %** |
| Précision des sources citées | 0,57 | 0,62 | **0,59** |
| Citations inventées | 0 | 0 | **0** |
| Latence médiane (tout compris) | 3,1 s | 3,9 s | **3,7 s** |

\* Avant correction, 5 de ces 15 messages étaient traités en « bavardage » au lieu de « hors cours » (défaut 2).

**Lecture des résultats**
- **Aucune réponse n'invente de source.** Le contrôle des citations par le code (phase 7) fonctionne.
- **Précision des sources citées : 0,59.** Le LLM cite en moyenne 1,6 passage ; le second est souvent une section voisine, non annotée. L'annotation, avec une ou deux sections par question, est stricte : une citation « voisine » n'est pas forcément fausse.
- **Les 4 questions du cours encore refusées** sont des reformulations très éloignées des mots du cours (« roi − homme + femme = reine c'est quoi ce truc »). Une piste est de reformuler la question avant la recherche.
- **Les 2 hors-domaine non refusés** (coupe du monde, lettre de motivation) sont des cas où le LLM a mal classé le domaine.

⚠️ **Limites**
- Le **seuil de 0,30 a été choisi sur ce même jeu de 60 messages** : le score de 36/40 est donc un peu optimiste. Il faudra le confirmer sur de nouvelles questions.
- Les questions ont été écrites par l'auteur des cours.
- Une seule exécution : le LLM n'est pas déterministe.

## 16.5 Tests de bout en bout de l'interface (Playwright)

[frontend/e2e/student.spec.ts](../intelligent-tutor/frontend/e2e/student.spec.ts) : un **vrai navigateur** (Microsoft Edge, déjà installé, donc aucun téléchargement) pilote l'application complète. Playwright lance **ses propres serveurs** : le backend sur le port 8001, branché sur la **base de test**, et le frontend sur le port 5174. Les serveurs et la base de développement ne sont pas touchés : le test de vérification a trouvé 0 compte e2e dans `tutor_db` et 6 dans `tutor_db_test`.

| Test | Vérifie |
|---|---|
| page protégée sans connexion | redirection vers /login |
| inscription | arrivée sur le tableau de bord « Bonjour Sara 👋 » |
| mauvais mot de passe | pas de connexion |
| déconnexion / reconnexion | session correcte |
| bibliothèque → Python → chapitre | le cours s'affiche |
| chaque page du menu | s'affiche **sans erreur JavaScript** (non-régression du bug « destroy is not a function ») |
| étudiant → /admin | lien absent et redirection vers l'accueil |

- **7/7 ✅, en 15 s.**
- Vérification que les tests détectent bien une erreur : avec un nom attendu modifié, le test échoue, et une capture d'écran est enregistrée.
- Aucun appel au LLM : les fonctions IA sont couvertes par les tests backend avec des doublures.

```powershell
cd intelligent-tutor\frontend
npm run e2e        # prérequis : Docker lancé, pytest lancé au moins une fois (crée la base de test)
```

---

## 16.6 Bilan de la phase 16

### Vue d'ensemble des tests

| Niveau | Outil | Nombre | Commande (Windows) |
|---|---|---|---|
| Unitaires, base de données, RAG, API (avec doublures) | pytest | **190** ✅ | `cd intelligent-tutor` puis `backend\.venv\Scripts\python -m pytest` |
| Intégration (vraies API NVIDIA, payant) | pytest `-m integration` | 2 | `... -m pytest -m integration` |
| Composants React | Vitest + Testing Library | 3 ✅ | `cd frontend` puis `npm test` |
| Bout en bout (navigateur réel) | Playwright + Edge | **7** ✅ | `cd frontend` puis `npm run e2e` |
| Qualité du code | oxlint, TypeScript strict, `vite build` | 0 avertissement | `npm run lint` et `npm run build` |

### Évaluations scientifiques (phases 14 à 16)

| Composant | Mesure | Résultat | Jeu de test |
|---|---|---|---|
| Recherche du RAG | MRR / Hit@5 | 0,844 / 1,000 (TF-IDF : 0,587) | 40 questions annotées |
| Réponses du RAG | bon mode de réponse | 0,917 (avant correction : 0,733) | 60 messages |
| Réponses du RAG | citations inventées | **0** | 60 messages |
| Intentions | F1 macro | 0,944 (normal) / **0,828** (difficile) | 90 + 36 messages |
| Maîtrise (ML) | ROC-AUC | 0,723 (règle : 0,656) | ASSISTments, découpage par élève |
| Correction ouverte | MAE / Pearson | 0,083 pt / 0,976 **contre un 2e correcteur IA** (humain : à venir) | 24 copies synthétiques |

### Ce que la phase 16 a apporté
- **Trois défauts réels**, invisibles dans les tests unitaires, ont été découverts par l'évaluation de bout en bout puis corrigés. Les plus graves étaient : un quart des questions du cours refusées, et des réponses inventées (et fausses) sur des sujets hors domaine.
- **Une mesure honnête de la généralisation** des intentions : 0,944 était optimiste, 0,828 sur des messages réalistes.
- **Une robustesse accrue des scripts** : la correction de 24 copies a échoué sur un JSON invalide renvoyé 3 fois par le LLM. Le script sauvegarde désormais après chaque copie et reprend où il s'était arrêté. Au 2ᵉ passage, aucun échec ne s'est produit. Les échecs de JSON restent possibles en production ; ils y sont gérés par une erreur 503 et une nouvelle soumission.

### Limites à présenter au jury
1. **Les jeux de test ont été écrits par l'auteur du système** (étudiant ou assistant IA), et il n'y a pas de vraies copies d'étudiants. Une évaluation avec de vrais utilisateurs, avec leur consentement, est la prochaine étape.
2. **Le seuil RAG de 0,30 a été choisi sur le jeu qui sert à le mesurer** : le score de 36/40 est optimiste.
3. **Petits échantillons** : un écart de 0,025 en Hit@1 correspond à une seule question. De plus, le LLM n'est pas déterministe, et une seule exécution a été faite par mesure.
4. **La fidélité des réponses aux sources** n'est pas encore relue par un humain ; la grille est prête dans `ml_models/rag_eval/faithfulness_review.csv`.

### Reste à faire (par l'étudiant)
- [ ] Noter les 24 copies de `ml_models/grading_eval/human_grades.csv`, puis lancer `python -m scripts.ml.eval_grading compare`.
- [ ] (Recommandé) Relire une dizaine de réponses dans `faithfulness_review.csv` : sont-elles fidèles et correctes ?
- [ ] (Recommandé) Faire écrire une trentaine de messages par une personne qui ne connaît pas le système, puis lancer `python -m scripts.ml.eval_intent_testset`.
