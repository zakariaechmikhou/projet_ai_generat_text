# PHASE 13 — Suivi de progression et recommandations

**Objectif** : après chaque exercice, mettre à jour la maîtrise de l'étudiant par chapitre, identifier ses difficultés par notion, recommander des exercices ciblés et adapter le niveau du chat. **C'est la dernière étape du MVP.**

## 1. Fichiers créés ou modifiés

```
backend/
├── app/services/progress_service.py   ← calcul de maîtrise, mise à jour, recommandations, lecture
├── app/schemas/progress.py            ← ProgressOverview, ChapterProgress, SubjectProgress, RecommendationRead
├── app/api/routes/progress.py         ← /progress, /progress/subjects, /progress/chapters, /recommendations
├── app/services/correction_service.py ← appelle on_attempt_submitted() après chaque soumission
├── app/services/chat_service.py       ← niveau déduit de la maîtrise si l'étudiant n'en choisit pas
└── scripts/recompute_progress.py      ← recalcul à partir de l'historique des tentatives
frontend/src/
├── components/progress.tsx            ← StatusBadge, MasteryBar, RecommendationItem
├── pages/DashboardPage.tsx            ← refait : statistiques, courbe des notes, matières, recommandations
├── pages/ProgressPage.tsx             ← nouvelle page « Ma progression » (par chapitre, notions faibles)
└── pages/ChatPage.tsx                 ← niveau « automatique » + badge « Niveau adapté à ta progression »
tests/test_db/test_progress.py (11) · tests/test_api/test_endpoints.py (+2) · frontend DashboardPage.test.tsx (+1)
```

Aucune migration : les tables `progress` et `recommendations` existaient depuis la phase 3.

## 2. Calcul de la maîtrise (règle explicite)

Pour un étudiant et un chapitre, on prend toutes ses réponses dans l'ordre chronologique ; chacune vaut **r = score / points max** (entre 0 et 1).

1. **Moyenne mobile exponentielle** : m ← 0,7·m + 0,3·r. Les réponses **récentes** pèsent davantage, puisque l'étudiant progresse.
2. **Facteur de confiance** : c = n / (n + 2). **Une seule** bonne réponse ne prouve pas la maîtrise (c = 0,33).
3. **Maîtrise = c × m**.

| Statut | Seuil |
|--------|-------|
| Maîtrisé | ≥ 70 % |
| En cours | ≥ 40 % |
| À retravailler | < 40 % |
| Non commencé | aucune réponse |

Exemples vérifiés par les tests : 1 réponse parfaite → 33 % ; 5 réponses parfaites → 71 % (maîtrisé) ; 2 erreurs puis 6 bonnes réponses → 70,6 % ; `[0,0,1,1,1]` (progrès) > `[1,1,1,0,0]` (régression).

> Cette règle est un **modèle de référence transparent**. En phase 14, un modèle de Machine Learning (régression logistique, Random Forest) sera entraîné et **comparé** à elle, à condition de disposer d'un jeu de données adapté.

**Difficultés par notion** : taux de réussite moyen par notion (`concepts`). Une notion est « en difficulté » si son taux est inférieur à 50 % avec au moins 2 réponses.

## 3. Recommandations (règles)

Recalculées après **chaque** tentative (les anciennes recommandations automatiques non traitées sont remplacées), 5 au maximum :

1. **Notions en difficulté**, les plus faibles d'abord : « Notion « Héritage » : 0 % de réussite sur 2 réponses. Relis la partie du cours correspondante puis refais un exercice. »
2. **Chapitres à retravailler** : « Chapitre « … » à retravailler (maîtrise 12 %). Commence par un exercice facile. »
3. **Chapitre maîtrisé → chapitre suivant** de la même matière, s'il n'est pas commencé.

Chaque recommandation propose **« S'entraîner »** (générateur pré-rempli), **« Revoir le cours »** et **« Fait »**.

## 4. Adaptation du niveau du chat

Si l'étudiant laisse le niveau sur **« automatique »** et choisit une matière ou un chapitre, le niveau d'explication est déduit de sa maîtrise : < 40 % → **débutant**, < 70 % → **intermédiaire**, sinon **avancé**. La réponse indique le niveau appliqué (`level_used`), affiché dans un badge.

## 5. Nouvelles routes

| Route | Contenu |
|-------|---------|
| `GET /api/progress` | Vue d'ensemble : score moyen, tentatives, chapitres commencés et maîtrisés, matières, courbe des 20 dernières tentatives, chapitres à travailler et maîtrisés |
| `GET /api/progress/subjects` | Par matière : chapitres commencés et maîtrisés, maîtrise moyenne |
| `GET /api/progress/chapters[?all_chapters=true]` | Par chapitre : statut, maîtrise, exercices, réponses justes, notions faibles |
| `GET /api/recommendations` | Recommandations non traitées |
| `POST /api/recommendations/{id}/done` | Marquer comme faite (204 ; 404 si elle appartient à un autre étudiant) |

## 6. Robustesse

- La progression est mise à jour **après** l'enregistrement de la tentative. Si ce calcul échoue, la tentative n'est **pas perdue** (erreur journalisée, recalcul à la prochaine tentative).
- La progression est **recalculée entièrement** à partir des réponses (pas d'incrément), donc toujours cohérente.
- `python -m scripts.recompute_progress` reconstruit la progression de tous les étudiants (utilisé ici pour les 4 couples étudiant/chapitre antérieurs à la phase 13).

## 7. Bugs trouvés pendant la phase

1. **La recommandation « chapitre suivant » n'apparaissait jamais** : elle ne cherchait que parmi les chapitres **commencés**, alors que le chapitre suivant ne l'est pas encore par définition. Corrigé (test dédié).
2. **Un test utilisait `admin@emsi.ma`**, qui existe dans la base de développement → conflit. Les tests tournent sur la base de développement (transaction annulée), ce qui n'est pas idéal : **base de test séparée prévue en phase 16**.
3. **Les serveurs de développement ne rechargeaient plus le code** (Vite, puis uvicorn `--reload`) : ils continuaient à servir une ancienne version. Il a fallu arrêter les processus, y compris un processus « enfant » d'uvicorn, puis les relancer. **Conseil** : si une modification ne semble pas prise en compte, arrêter (`Ctrl+C`) et relancer le serveur.

## 8. Essai réel (vrai serveur, vraies API)

| Étape | Résultat |
|-------|----------|
| Génération de 3 QCM (Python, structures de données), réponses toutes fausses | 0/3 |
| `/api/progress` | Chapitre « Types et structures de données » : **à retravailler**, maîtrise 0 % |
| `/api/recommendations` | « Chapitre « Types et structures de données » à retravailler (maîtrise 0 %). Commence par un exercice facile. » |
| Chat sur ce chapitre, niveau automatique | `level_used = debutant` |

## 9. Tests

- **Backend** : 11 tests de progression (calculs purs : confiance, poids des réponses récentes, seuils ; service : mise à jour après chaque tentative, notion faible → recommandation, chapitre maîtrisé → chapitre suivant, recommandations rafraîchies et marquées faites, vue d'ensemble et isolation, niveau suggéré) + 2 tests d'API (parcours complet, confidentialité). **Total : 151 tests.**
- **Frontend** : test du tableau de bord en `StrictMode` (statistiques, chapitre à retravailler, recommandation et lien « S'entraîner »). **Total : 3 tests.**

## 10. Critères de validation — fin du MVP

- [x] Progression mise à jour automatiquement après chaque exercice
- [x] Maîtrise par chapitre, statut, notions en difficulté
- [x] Recommandations ciblées, avec actions
- [x] Niveau du chat adapté à la progression
- [x] Tableau de bord et page « Ma progression »
- [x] 151 tests backend + 3 tests frontend
- [ ] Tu as fait 2 ou 3 exercices sur un chapitre et observé l'évolution du tableau de bord
