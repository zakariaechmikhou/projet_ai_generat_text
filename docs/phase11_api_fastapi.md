# PHASE 11 — API FastAPI et authentification

**Objectif** : exposer toutes les fonctionnalités par une API REST sécurisée (authentification JWT, rôles, isolation des données entre étudiants), documentée automatiquement (Swagger), prête pour l'interface React.

## 1. Fichiers créés ou modifiés

```
backend/app/
├── main.py                    ← routeurs + traduction des erreurs métier en codes HTTP
├── core/security.py           ← Argon2 (mots de passe) + JWT (jetons)
├── core/config.py             ← + JWT_SECRET_KEY, JWT_EXPIRE_MINUTES
├── api/deps.py                ← get_current_user, require_role, services IA injectables
├── api/routes/
│   ├── auth.py                ← /auth/register, /auth/login, /auth/me
│   ├── subjects.py            ← /subjects, /subjects/{id}/chapters
│   ├── chat.py                ← /chat, /chat/history, /chat/conversations/{id}
│   ├── exercises.py           ← /exercises/*, /correction/{attempt_id}
│   └── admin.py               ← /admin/users, /admin/llm-usage (rôle admin)
├── schemas/auth.py, schemas/chat.py, schemas/exercise.py (+ ExerciseSummary)
└── services/auth_service.py, chat_service.py, exercise_service.py (+ list_exercises)
backend/scripts/create_user.py ← création de comptes enseignant ou admin (mot de passe masqué)
tests/test_api/conftest.py, test_endpoints.py ← 20 tests
```

Nouvelles dépendances : `pyjwt`, `argon2-cffi`, `python-multipart` (formulaire de connexion), `email-validator`.

## 2. Les routes

| Méthode | Route | Accès | Rôle |
|---------|-------|-------|------|
| GET | `/api/health` | public | État de l'API et des bases |
| POST | `/api/auth/register` | public | Inscription (rôle **étudiant** uniquement) |
| POST | `/api/auth/login` | public | Connexion (formulaire OAuth2 : `username` = email) → jeton JWT |
| GET | `/api/auth/me` | connecté | Profil |
| GET | `/api/subjects` | connecté | Matières et nombre de chapitres |
| GET | `/api/subjects/{id}/chapters` | connecté | Chapitres et leurs notions |
| POST | `/api/chat` | connecté | Question au tuteur (RAG), conversation créée ou poursuivie |
| GET | `/api/chat/history` | connecté | Mes conversations |
| GET | `/api/chat/conversations/{id}` | propriétaire | Messages d'une conversation, avec sources |
| POST | `/api/exercises/generate` | connecté | Génère un exercice → **vue sans réponses** |
| GET | `/api/exercises` | connecté | Mes exercices (tentatives, meilleur score) |
| GET | `/api/exercises/{id}` | propriétaire | Exercice **sans réponses** |
| POST | `/api/exercises/{id}/submit` | propriétaire | Soumission → correction, réponses révélées |
| GET | `/api/correction/{attempt_id}` | propriétaire | Relire une correction |
| GET | `/api/admin/users` | **admin** | Liste des comptes |
| GET | `/api/admin/llm-usage` | **admin** | Consommation du LLM par fonctionnalité et par modèle |

Écarts avec les exemples du cahier des charges : `POST /api/correction/evaluate` est remplacé par `POST /api/exercises/{id}/submit` (une soumission = une correction) ; les routes de **progression** arrivent en phase 13 ; `POST /api/admin/documents` arrivera avec l'espace administrateur.

## 3. Sécurité

| Mesure | Mise en œuvre |
|--------|---------------|
| **Mots de passe hachés** | Argon2id (`argon2-cffi`) : lent et coûteux en mémoire exprès, contre la force brute. Le mot de passe en clair n'est jamais stocké (testé) |
| **Mot de passe robuste** | 8 caractères minimum, au moins une lettre et un chiffre |
| **Jetons JWT** | Signés HS256, avec une clé secrète aléatoire de 64 caractères dans `.env`, expiration après 120 min, vérifiés à chaque requête |
| **Pas de fuite d'information à la connexion** | Même message et temps de réponse comparable pour un email inconnu et un mauvais mot de passe (vérification factice) |
| **Rôles (RBAC)** | `require_role(ADMIN)` sur tout le routeur admin → 403 pour un étudiant. L'inscription publique ne crée que des étudiants |
| **Isolation des données** | Conversations, exercices et tentatives : un étudiant n'accède qu'aux siens → 404, sans révéler qu'ils existent |
| **Réponses de référence** | Jamais dans `/exercises/generate` ni `/exercises/{id}`, seulement après soumission |
| **Quotas LLM** | Dépassement → **429 Too Many Requests** avec un message clair |
| **Erreurs maîtrisées** | Panne du LLM → 503 avec un message compréhensible, sans détail technique pour l'utilisateur |
| **Validation des entrées** | Pydantic sur toutes les routes → 422 si une donnée est invalide |
| **Injection SQL** | Impossible par construction : SQLAlchemy utilise des requêtes paramétrées, aucune requête n'est construite par concaténation |

### Traduction des erreurs métier
| Erreur métier | Code HTTP |
|---------------|-----------|
| `QuotaExceededError` | 429 |
| `CorrectionUnavailableError`, `ExerciseGenerationError`, `LLMError` | 503 |
| `…introuvable` / `…inconnu` | 404 |
| Soumission invalide (choix inexistant, doublon…) | 400 |

## 4. Injection des dépendances (testabilité)

Les services IA (Qdrant, embeddings, LLM) sont fournis aux routes par des **dépendances FastAPI** (`get_store`, `get_embedder`, `get_llm`), créées une seule fois. Les tests les remplacent par des doublures (`app.dependency_overrides`) : la **vraie application** est testée, sans réseau ni coût.

## 5. Test réel de bout en bout (vrai serveur, vraies API)

| Étape | Résultat |
|-------|----------|
| 1. Inscription | 201, rôle `student` |
| 2. Connexion | Jeton JWT |
| 3. Accès sans jeton | **401** |
| 4. Matières | Les 5 matières |
| 5. Chat « Pourquoi utilise-t-on la fonction softmax ? » (débutant) | Réponse fondée sur les cours, avec sources, **4,8 s** |
| 6. Génération de 2 QCM (NLP, représentation du texte) | 201, **9,4 s**, **aucune réponse visible** |
| 7. Soumission | Note, pourcentage, bonnes réponses révélées |
| 8. Mes exercices | 1 tentative, meilleur score |
| 9. Route admin en tant qu'étudiant | **403** |

## 6. Bugs trouvés et corrigés

1. **La liste des utilisateurs plantait (erreur 500)** à cause du compte de démonstration `demo@tuteur.local`. Le domaine `.local` est réservé, et le schéma de **sortie** revalidait les emails. **Correction** : validation stricte à l'**inscription** (entrée), simple texte en sortie.
2. **Ordre des messages indéterminé** : `now()` de PostgreSQL renvoie l'heure de **début de transaction**, donc la question et la réponse auraient eu la même heure. **Correction** : heures fixées par le code.

## 7. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
➡️ Ouvre **http://localhost:8000/docs** :
1. `POST /api/auth/register` → *Try it out* → crée ton compte ;
2. bouton **Authorize** (cadenas) → ton email dans *username* et ton mot de passe ;
3. essaie toutes les routes directement depuis le navigateur.

**Créer un administrateur** :
```powershell
python -m scripts.create_user --email admin@emsi.ma --name "Administrateur" --role admin
```

**Tests** : `cd ..` puis `pytest -q` → 136 tests.

## 8. Tests de l'API (20)

Inscription, connexion et profil ; mot de passe haché Argon2 ; email en double (sans tenir compte de la casse) ; 3 mots de passe faibles refusés ; même erreur pour un email inconnu et un mauvais mot de passe ; 4 routes protégées sans jeton ou avec un jeton invalide → 401 ; jeton expiré → 401 ; matières, chapitres et 404 ; chat : conversation créée, historique de 4 messages dans l'ordre ; conversation d'un autre étudiant → 404 ; quota → 429 ; génération sans réponses ; parcours complet génération → soumission → correction → liste ; exercice d'un autre étudiant → 404 ; requêtes invalides (422, 404, 400) ; admin interdit aux étudiants (403) ; admin : utilisateurs et statistiques LLM.

## 9. Critères de validation avant la phase 12

- [x] 16 routes REST, documentation Swagger automatique
- [x] Authentification JWT, mots de passe Argon2, rôles
- [x] Isolation des données entre étudiants (testée)
- [x] Erreurs métier traduites en codes HTTP clairs
- [x] Test réel de bout en bout réussi
- [x] 136 tests + 2 tests d'intégration passent
- [ ] Tu as créé un compte et essayé les routes depuis http://localhost:8000/docs
