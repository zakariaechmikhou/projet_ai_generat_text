# Suivi d'avancement — Tuteur Pédagogique Intelligent

> À lire au début de chaque session, et à mettre à jour à la fin de chaque phase.

## Phase en cours

**PHASE 13 — Suivi de progression** — ✅ terminée : [phase13_suivi_progression.md](phase13_suivi_progression.md). **🎯 MVP TERMINÉ** (phases 1 à 13). Prochaine : **phase 14 — ML avancé** (classifieur d'intentions, prédiction de maîtrise).

## État des phases

| # | Phase | Statut | Date de validation |
|---|-------|--------|--------------------|
| 1 | Analyse fonctionnelle et conception | ✅ Validée | 2026-12-10 |
| 2 | Initialisation du projet et de l'environnement | ✅ Validée (test LLM en attente du token) | 2026-12-10 |
| 3 | Modélisation PostgreSQL | ✅ Validée | 2026-12-10 |
| 4 | Création de la base documentaire | ✅ Terminée (relecture à faire) | 2026-12-10 |
| 5 | Pipeline d'ingestion et embeddings | ✅ Validée | 2026-12-11 |
| 6 | Intégration Qdrant | ✅ Validée | 2026-12-11 |
| 7 | Développement du RAG | ✅ Validée | 2026-12-11 |
| 8 | Intégration du LLM | ✅ Validée | 2026-12-11 |
| 9 | Génération d'exercices | ✅ Validée | 2026-12-11 |
| 10 | Correction intelligente | ✅ Validée | 2026-12-11 |
| 11 | API FastAPI | ✅ Validée | 2026-12-11 |
| 12 | Frontend React | ✅ Validée (testée par l'étudiant, bug Chat corrigé) | 2026-12-11 |
| 13 | Suivi des performances | ✅ Terminée — **fin du MVP** | 2026-12-11 |
| 14 | Intégration ML avancée | ⏳ À faire | |
| 15 | Expérimentations Deep Learning | ⏳ À faire | |
| 16 | Tests et évaluation scientifique | ⏳ À faire | |
| 17 | Sécurisation et optimisation | ⏳ À faire | |
| 18 | Docker et déploiement | ⏳ À faire | |
| 19 | Documentation technique et rapport PFE | ⏳ À faire | |

Légende : ⏳ À faire · 🔄 En cours · ✅ Validée

## Décisions techniques

| Date | Décision | Raison |
|------|----------|--------|
| 2026-12-10 | Python 3.12 pour le backend (✅ appliqué : venv 3.12.10) | Compatibilité PyTorch / sentence-transformers |
| 2026-12-10 | ~~Embeddings `multilingual-e5-base`~~ → **API NVIDIA `nvidia/nemotron-3.5-embed-1b` (2048 dim)**, e5-base en local pour comparaison (✅ décidé) | Choix de l'étudiant ; pas de CUDA ; testé : bon pertinent 0,66 vs hors-sujet 0,08. Le modèle `llama-nemotron-embed-vl-1b-v2` de l'ancien projet est retiré depuis le 16/11/2026 |
| 2026-12-10 | RAG en code maison, sans LangChain (✅ validé) | Simplicité, explicable au jury |
| 2026-12-10 | ~~LLM : Hugging Face Inference Providers~~ | Choix initial |
| 2026-12-11 | **LLM : API NVIDIA NIM, `nvidia/nemotron-3.5-lightning-30b-a3b`** (✅ décidé par l'étudiant : « NVIDIA uniquement ») | Token HF valide mais crédit épuisé (402) ; NVIDIA gratuit, testé : français + JSON OK, 0,8-2 s ; une seule clé pour LLM + embeddings. `enable_thinking: false` obligatoire |
| 2026-12-10 | Ajout de la table `concepts` (✅ validé) | Nécessaire pour la maîtrise par notion (module 6) |
| 2026-12-10 | Stack installée : FastAPI + Postgres 16 + Qdrant 1.20 (Docker, version fixée = client), Vite 8 + React 19 + TS + Tailwind v4 | Versions actuelles stables |
| 2026-12-10 | Dépôt Git à la racine `projet/` (code dans `intelligent-tutor/`) | Versionner aussi docs/ et CLAUDE.md |
| 2026-12-10 | Enums en VARCHAR + CHECK (pas d'ENUM natif PostgreSQL) | Migrations Alembic plus simples |
| 2026-12-10 | `Question.answer_key` en `lazy="raise"` | Empêche toute fuite accidentelle des réponses (ENF02) |
| 2026-12-10 | Qdrant serveur et client fixés en 1.20 | `latest` donnait 1.18 → incompatibilité |
| 2026-12-10 | Notions déclarées dans l'en-tête YAML des cours, chargées par le seed | Source unique, pas de double saisie |
| 2026-12-10 | Cours marqués `authoring: assiste-ia` + `reviewed` | Honnêteté du corpus, relecture humaine obligatoire |
| 2026-12-11 | Chunking « structure d'abord » : 1 chunk par section `##`, redécoupage par paragraphes (max 1 800 car.), code jamais coupé, en-tête de contexte | Sections autonomes ; 224 chunks, médiane ~224 tokens |
| 2026-12-11 | Ids de chunks déterministes (uuid5) | Remplacement des vecteurs sans doublon en phase 6 |
| 2026-12-11 | Tests d'API externes marqués `integration`, exclus par défaut | Tests rapides, gratuits, sans réseau |
| 2026-12-11 | Indexation incrémentale : table `documents` = registre (empreinte, nb de chunks, statut) ; réindexation si empreinte ≠, échec, ou Qdrant incohérent | 2e passage : 0,8 s, aucun appel API |
| 2026-12-11 | Embeddings calculés AVANT suppression des anciens points | Une panne de l'API ne vide pas l'index |
| 2026-12-11 | Tests RAG avec Qdrant en mémoire + faux embeddings | Ne touchent ni la vraie collection ni l'API |
| 2026-12-11 | Seuil de pertinence RAG = 0,35 (contexte ≥ 0,28), top 5 | Calibré : questions du cours ≥ 0,387, hors cours ≤ 0,345 (18 questions) |
| 2026-12-11 | Contrôle des citations dans le code (retire les [n] inventés, ignore le code) + avertissement hors cours forcé | Ne pas se fier uniquement au LLM |
| 2026-12-11 | Module LLM minimal en phase 7 (texte seul), complété en phase 8 | Le RAG a besoin du LLM pour être testé de bout en bout |
| 2026-12-11 | Sorties JSON : schéma Pydantic dans le prompt + validation + renvoi de l'erreur au LLM (3 essais max) | Indépendant du fournisseur |
| 2026-12-11 | `TrackedLLM` (décorateur) : quota avant l'appel, journal `llm_usage` après (succès et échecs) ; 100 requêtes et 200 000 tokens par étudiant et par jour | ENF05 ; pipeline inchangé |
| 2026-12-11 | LLM par défaut : lightning conservé ; bolt = alternative | Banc d'essai : citations 100 % pour les deux, JSON 83 % au 1er coup pour les deux ; bolt plus rapide (3,7 s contre 5,1 s) ; échantillon trop petit pour trancher, qualité mesurée en phase 16 |
| 2026-12-11 | Exercices : tous les passages du chapitre en contexte (pas de recherche) ; schéma de sortie dynamique (nombre, notions en liste fermée, sources, type) | Couvrir le chapitre ; rejeter toute incohérence |
| 2026-12-11 | MVP exercices = QCM + questions ouvertes ; programmation et études de cas en extension | Programmation : bac à sable nécessaire |
| 2026-12-11 | Vue publique `ExercisePublic` sans aucun champ de réponse (3e protection ENF02) | Testé par recherche de mots interdits |
| 2026-12-11 | Correction ouverte : note calculée par le code (somme des critères bornés), copie isolée entre balises (anti-injection) | Le LLM ne fixe pas la note globale |
| 2026-12-11 | Auto-cohérence : 3 corrections, médiane par critère, arrondi au demi-point (GRADING_SAMPLES=3) | Mesuré : 1 correction → 0,3/0,6/0,7/0,8 pour la même copie ; médiane de 3 → 1,0/1,0/0,5 |
| 2026-12-11 | Corriger toutes les questions AVANT d'enregistrer la tentative | Panne du LLM → rien d'enregistré, l'étudiant resoumet |
| 2026-12-11 | Auth : Argon2id (argon2-cffi) + JWT HS256 (PyJWT), 120 min ; inscription publique = étudiant uniquement ; comptes admin via scripts.create_user | passlib non maintenu ; rôles attribués par un admin |
| 2026-12-11 | Isolation : ressource d'un autre étudiant → 404 (pas 403) | Ne pas révéler l'existence de la ressource |
| 2026-12-11 | Services IA injectés par dépendances FastAPI (lru_cache) | Tests de la vraie application avec des doublures |
| 2026-12-11 | Frontend : types TS alignés sur Pydantic, intercepteur Axios (JWT + 401), Layout protecteur, react-markdown sans HTML brut | Détection des erreurs à la compilation ; XSS évitée |
| 2026-12-11 | Jeton JWT en localStorage (MVP) | Simple ; cookie httpOnly à discuter en phase 17 |
| 2026-12-11 | Maîtrise (règle) = EWMA α = 0,3 × confiance n/(n+2) ; seuils 40 % / 70 % | Modèle de référence transparent, comparé au ML en phase 14 |
| 2026-12-11 | Recommandations par règles (notions faibles, chapitres faibles, chapitre suivant), recalculées après chaque tentative, 5 max | Simples, explicables |
| 2026-12-11 | Niveau du chat « automatique » déduit de la maîtrise | Adaptation au niveau de l'étudiant |

## Problèmes ouverts / à faire

- [x] Fournisseur LLM : API NVIDIA (LLM + embeddings, une seule clé) — testé avec `python -m scripts.test_llm`
- [ ] 🔒 Régénérer les clés NVIDIA et HF (collées dans le chat, donc présentes dans l'historique) et les remplacer dans `.env`
- [x] Clé NVIDIA embeddings dans `.env`, testée OK
- [ ] Donner la date de soutenance pour recaler le planning
- [ ] Choisir la piste pour le jeu de données de maîtrise (§ 9.3)
- [ ] Relire les 25 cours (au moins un par matière) et passer `reviewed: true` après vérification
- [ ] Exercices générés : relecture humaine nécessaire (fautes et incohérences de chiffres observées) → espace enseignant + évaluation en phase 16
- [ ] Phase 16 : comparer les notes LLM à des notes humaines (MAE, RMSE) ; sévérité observée ; signaler les copies à `score_spread` élevé
- [ ] Phase 16 : base de données de TEST séparée (les tests tournent aujourd'hui sur la base de dev) ; compléter les tests frontend (Vitest) + Playwright
- [ ] Phase 17 : découper le paquet JS (938 Ko) ; jeton en cookie httpOnly ?
- [ ] Plus tard : reformuler la question avec l'historique pour la recherche (relances du type « et pour les tuples ? »)

## Journal des sessions

- **2026-12-10** : conversion du prompt maître (PDF) en `Etapes_projet_complet.md` et création de ce fichier de suivi.
- **2026-12-10** : rédaction du document de conception de la phase 1 (`docs/phase1_conception.md`).
- **2026-12-10** : phase 1 validée. Phase 2 : Docker (Postgres + Qdrant), backend FastAPI + `/api/health`, frontend Vite/React/Tailwind, test pytest OK.
- **2026-12-10** : phase 3 — 16 modèles SQLAlchemy, migration Alembic initiale, seed (3 rôles, 5 matières, 25 chapitres), 8 tests OK. Qdrant fixé en 1.20.
- **2026-12-10** : phase 3 validée. Phase 4 : format des cours + loader + validate_docs, matière Python (5 chapitres, 32 notions), 16 tests OK.
- **2026-12-10** : ancien token HF invalide ; modèle LLM par défaut → google/gemma-4-31B-it. Embeddings → API NVIDIA nemotron-3.5-embed-1b (testé, 2048 dim).
- **2026-12-10** : phase 4 terminée — 20 chapitres ajoutés (ML, DL, NLP, IA) ; corpus 25/25, 159 notions, ~32 000 mots ; validate_docs OK ; 16 tests OK.
- **2026-12-11** : phase 5 — chunker (224 chunks), EmbeddingProvider + NVIDIA (lots, nouvelles tentatives, contrôle de dimension), démonstration de recherche sémantique, 28 tests + 1 intégration OK. Token HF toujours invalide.
- **2026-12-11** : nouveau token HF valide mais crédit épuisé (402) → décision « NVIDIA uniquement » : LLM `nemotron-3.5-lightning-30b-a3b` (testé 0,8 s). `test_hf_llm.py` remplacé par `test_llm.py`, `huggingface_hub` retiré, config `NVIDIA_BASE_URL`/`LLM_PROVIDER`. 28 tests OK.
- **2026-12-11** : phase 6 — vector_store (collection cosinus 2048, index de payload, recherche filtrée), indexer incrémental, scripts index_documents et search ; 25 cours / 224 chunks indexés en 14 s ; 43 tests OK.
- **2026-12-11** : phase 7 — LLMProvider + NVIDIA, prompts rag-v2, RAGPipeline (seuil 0,35, contrôle des citations), scripts.ask ; 2 bugs corrigés (code abîmé par le contrôle des citations, recette du couscous) ; 56 tests + 2 intégration OK.
- **2026-12-11** : phase 8 — generate_structured (JSON validé + correction), table llm_usage (migration n° 2), TrackedLLM + quotas, banc d'essai compare_llm (lightning vs bolt) ; échec JSON intermittent → ajout de last_error et de la journalisation ; 68 tests OK.
- **2026-12-11** : premier commit et push GitHub (b806291, phases 1-8). Phase 9 — schéma d'exercice dynamique, ExerciseGenerator, ExerciseService (answer_keys séparées, vue publique), scripts.generate_exercise ; 5 problèmes corrigés (schéma recopié, max_points, explanation, erreurs verbeuses, type) ; défauts de qualité notés ; 91 tests OK.
- **2026-12-11** : phase 10 — correcteurs QCM (déterministe) et ouvert (barème, auto-cohérence), migration n° 3 (corrections.improvement), correction_service (validation, transaction), scripts.submit_answers ; injection testée (0/3) ; variabilité mesurée et réduite ; 116 tests OK.
- **2026-12-11** : phase 11 — 16 routes (auth, subjects, chat, exercises, correction, admin), sécurité (Argon2, JWT, RBAC, isolation, 429/503), chat persistant ; 2 bugs corrigés (EmailStr en sortie, now() de transaction) ; test réel de bout en bout OK ; 136 tests OK.
- **2026-12-11** : phase 12 — 12 pages React (auth, tableau de bord, chat, bibliothèque, chapitre, génération, résolution, correction, résultats, profil, admin), route GET /api/chapters/{id} ; 5 avertissements du linter corrigés ; build OK ; 137 tests backend OK.
- **2026-12-11** : bug signalé par l'étudiant (page Chat blanche) → ErrorBoundary ajoutée → message « destroy is not a function » → cause : effet renvoyant la Promise de scrollIntoView (Chromium récent) + StrictMode. Corrigé ; test de non-régression en StrictMode (échoue avec l'ancien code). Vitest installé (`npm test`).
- **2026-12-11** : phase 13 — progress_service (maîtrise EWMA × confiance, notions faibles, recommandations), 5 routes, niveau du chat adaptatif, tableau de bord refait + page Ma progression ; bug « chapitre suivant » corrigé ; serveurs Vite/uvicorn figés → redémarrés ; essai réel OK ; 151 tests backend + 3 frontend. **MVP terminé.**
