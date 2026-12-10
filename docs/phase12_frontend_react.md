# PHASE 12 — Frontend React

**Objectif** : construire l'interface web du tuteur (React + TypeScript + Tailwind), connectée à l'API de la phase 11, aux couleurs bleu marine, blanc et turquoise, responsive (ordinateur et mobile).

## 1. Fichiers créés

```
frontend/src/
├── App.tsx                    ← routes (React Router 7), pages publiques et protégées
├── index.css                  ← charte de couleurs + style du Markdown
├── types/api.ts               ← types TypeScript = schémas Pydantic du backend
├── services/api.ts            ← client Axios : jeton JWT, gestion du 401, messages d'erreur
├── context/AuthContext.tsx    ← utilisateur connecté, login / register / logout
├── hooks/useAsync.ts          ← chargement de données (sans course entre requêtes)
├── components/
│   ├── Layout.tsx             ← barre latérale + protection des pages (redirection vers /login)
│   ├── ui.tsx                 ← Card, Button, Badge, StatCard, Spinner, ErrorBox, PageHeader, Field
│   ├── styles.ts              ← inputClass, scoreTone
│   └── Markdown.tsx           ← rendu Markdown (tableaux, code, listes), HTML brut ignoré
└── pages/
    ├── AuthPages.tsx          ← Connexion, Inscription
    ├── DashboardPage.tsx      ← Tableau de bord (statistiques + graphique Recharts)
    ├── ChatPage.tsx           ← Chat IA (historique, sources, matière, niveau)
    ├── LibraryPages.tsx       ← Bibliothèque des cours, Détail d'un chapitre
    ├── ExercisePages.tsx      ← Génération, Résolution, Correction, Mes résultats
    └── AccountPages.tsx       ← Mon profil, Administration
```

Backend : nouvelle route **`GET /api/chapters/{id}`** (contenu Markdown du cours, sections, notions, niveau) + 1 test.
Nouvelles dépendances frontend : `react-markdown`, `remark-gfm`.

## 2. Les 12 pages du cahier des charges

| # | Page | Route | Contenu |
|---|------|-------|---------|
| 1 | Connexion | `/login` | Formulaire, message « session expirée » |
| 2 | Inscription | `/inscription` | Nom, email, mot de passe + confirmation ; connexion automatique |
| 3 | Tableau de bord | `/` | 4 cartes de statistiques, graphique des 10 derniers scores, derniers exercices |
| 4 | Chat IA | `/chat` | Historique des conversations, suggestions, réponses en Markdown, **sources citées**, badge « Hors cours », choix de la matière et du niveau |
| 5 | Bibliothèque des cours | `/cours` | Les 5 matières, chapitres dépliables avec nombre de notions |
| 6 | Détail d'un chapitre | `/cours/chapitre/:id` | Cours complet en Markdown, notions évaluées, sections, bouton « M'entraîner sur ce chapitre » |
| 7 | Génération d'exercices | `/exercices/nouveau` | Matière → chapitre, niveau, type, nombre (curseur) ; pré-rempli depuis un chapitre |
| 8 | Résolution | `/exercices/:id` | QCM (cases à cocher) ou zone de texte ; compteur de réponses ; confirmation si incomplet |
| 9 | Correction | `/correction/:attemptId` | Note et pourcentage ; pour chaque question : bonne réponse et choix erronés, barème critère par critère, erreurs, commentaire, **piste d'amélioration**, réponse de référence, sources |
| 10 | Mes résultats | `/resultats` | Tableau : chapitre, type, niveau, tentatives, meilleur score |
| 11 | Mon profil | `/profil` | Informations du compte + mention de l'envoi des données à un service d'IA externe |
| 12 | Administration | `/admin` | **Réservée aux admins** : consommation du LLM par fonctionnalité, liste des comptes |

## 3. Choix techniques

| Choix | Raison |
|-------|--------|
| **Types TypeScript alignés sur les schémas Pydantic** | Une erreur de champ est détectée à la compilation |
| **Intercepteur Axios** : ajoute le jeton ; un 401 → déconnexion + `/login?expired=1` | Gestion centralisée de l'expiration de session |
| **`errorMessage()`** | Affiche le `detail` de FastAPI ou les erreurs de validation Pydantic en français |
| **`Layout` protège les pages** | Une seule vérification de connexion pour toutes les pages |
| **La page admin vérifie le rôle** côté client, **et l'API aussi** (403) | Le frontend masque, c'est le backend qui sécurise |
| **Markdown sans HTML brut** | `react-markdown` n'interprète pas le HTML : un contenu malveillant ne peut pas injecter de script (XSS) |
| **Indicateurs de chargement explicites** | Le chat (3 à 6 s), la génération (10 à 30 s) et la correction (jusqu'à 30 s par question ouverte) sont longs |
| **Responsive** | Barre latérale repliable en menu sur mobile ; grilles adaptatives |

## 4. Qualité

| Vérification | Résultat |
|--------------|----------|
| Compilation TypeScript stricte (`tsc -b`) | ✅ aucune erreur |
| Linter (`oxlint`) | ✅ aucun avertissement, après correction de 5 avertissements : constantes séparées des composants (rechargement à chaud), pas de `setState` synchrone dans un effet (`useAsync`, `AuthContext`), pas d'appel impur (`new Date()`) pendant le rendu |
| Build de production | ✅ |
| Tests backend | ✅ 137 |
| Frontend + backend lancés ensemble | ✅ pages servies, CORS autorisé, contenu des chapitres reçu |

**Limites honnêtes** :
- Tests automatisés de l'interface : 2 tests Vitest pour l'instant (page Chat, barrière d'erreur) ; tests complets et de bout en bout (Playwright) en phase 16.
- Le paquet JavaScript fait 938 Ko (Recharts et Markdown) : découpage en morceaux chargés à la demande prévu en phase 17.
- Le jeton est stocké dans `localStorage`. C'est simple, mais exposé en cas de faille XSS ; l'alternative par cookie `httpOnly` sera discutée en phase 17.

## 4 bis. Incident signalé : page Chat blanche (bug réel, corrigé)

**Symptôme** (signalé par l'étudiant) : un clic sur « Chat IA » affichait une page entièrement blanche.

**1er diagnostic, erroné** : la page avait été testée dans un navigateur simulé (Vitest + jsdom), même avec le vrai backend, **sans erreur**. J'en avais conclu à un état périmé du navigateur. Ce diagnostic était faux, car mon test **ne reproduisait pas** deux conditions réelles.

**Barrière d'erreur** : ajoutée entre-temps (`ErrorBoundary` autour de l'application et de chaque page), elle a affiché le vrai message au lieu d'une page blanche : **`destroy is not a function`**.

**Vraie cause (bug de mon code)** :
```ts
useEffect(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), [messages, busy])
```
La flèche sans accolades **renvoie** le résultat de `scrollIntoView`, et React traite ce qu'un effet renvoie comme sa fonction de nettoyage. Dans les navigateurs Chromium récents, `scrollIntoView` renvoie une **Promise**. Au démontage de l'effet (immédiat en développement, puisque `StrictMode` monte, démonte puis remonte chaque composant), React a appelé la Promise comme une fonction, d'où le plantage.

**Pourquoi le test ne l'avait pas vu** : (1) `scrollIntoView` était remplacé par une fausse fonction renvoyant `undefined` ; (2) le test n'utilisait pas `StrictMode`, donc l'effet n'était jamais démonté.

**Corrections** :
1. Effet écrit avec des accolades (il ne renvoie plus rien) ; aucun autre effet du projet n'a ce défaut (vérifié).
2. Test corrigé : `StrictMode` + `scrollIntoView` qui renvoie une Promise, comme dans un vrai navigateur. **Vérifié : le test échoue avec l'ancien code (`destroy is not a function`) et passe avec la correction.**
3. La barrière d'erreur reste en place : plus jamais de page blanche, et un message exploitable pour diagnostiquer.

**Leçons pour le rapport** : un test n'a de valeur que s'il reproduit les **conditions réelles** (navigateur, mode strict) ; les **doublures** trop simples peuvent masquer un bug ; une **barrière d'erreur** transforme une page blanche en diagnostic.

**Tests du frontend** mis en place à cette occasion (Vitest + Testing Library, `npm test`) : affichage de la page Chat en `StrictMode` ; barrière d'erreur. Ils seront complétés en phase 16.

## 5. Lancement

Trois terminaux :
```powershell
# 1. Bases de données
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor"; docker compose up -d

# 2. Backend
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"; .\.venv\Scripts\Activate.ps1; uvicorn app.main:app --reload

# 3. Frontend
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\frontend"; npm install; npm run dev
```
➡️ Ouvre **http://localhost:5173** et crée un compte.

**Pour voir la page Administration** : crée un admin (`python -m scripts.create_user --email admin@emsi.ma --name "Admin" --role admin`), puis connecte-toi avec ce compte.

## 6. Parcours de démonstration (pour la soutenance)

1. Inscription → tableau de bord vide.
2. **Bibliothèque** → Python → *Programmation orientée objet* : lire le cours.
3. **M'entraîner sur ce chapitre** → QCM, moyen, 3 questions → **Générer**.
4. Répondre (une erreur volontaire) → **Soumettre** → correction détaillée.
5. **Chat** → « Quelle est la différence entre un attribut de classe et un attribut d'instance ? » → réponse avec sources.
6. **Chat** → « Quelle est la recette du couscous ? » → badge « Hors cours ».
7. Retour au **tableau de bord** : statistiques et graphique mis à jour.
8. (Compte admin) **Administration** : consommation du LLM.

## 7. Critères de validation avant la phase 13

- [x] Les 12 pages du cahier des charges
- [x] Authentification complète (inscription, connexion, expiration, déconnexion)
- [x] Chat avec sources, exercices de bout en bout, correction détaillée
- [x] TypeScript strict, linter propre, build OK
- [ ] **Tu as fait le parcours de démonstration du § 6 dans ton navigateur et signalé ce qui ne va pas**
