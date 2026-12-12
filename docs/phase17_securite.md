# PHASE 17 — Sécurisation et optimisation

**Objectif** : combler les manques de sécurité restants, auditer les dépendances et alléger le frontend (cahier des charges § 11).

| Étape | Contenu | Statut |
|---|---|---|
| 17.1 | Revue de sécurité : état des lieux | ✅ |
| 17.2 | Protection contre la force brute sur la connexion | ✅ |
| 17.3 | En-têtes de sécurité HTTP ; documentation `/docs` coupée en production | ✅ |
| 17.4 | Audit des dépendances Python et npm | ✅ 0 vulnérabilité |
| 17.5 | Script `reset_password` (règle de mot de passe unique) | ✅ |
| 17.6 | Découpage du code frontend (942 Ko → 335 Ko) | ✅ |
| 17.7 | Décision : où stocker le jeton de connexion | ✅ décidé |

---

## 17.1 État des lieux (avant la phase 17)

| Exigence (§ 11) | Déjà en place | Phase |
|---|---|---|
| Hachage des mots de passe | Argon2id ; le mot de passe n'est jamais stocké ni journalisé | 11 |
| Authentification | JWT HS256 de 120 min ; refus au démarrage si le secret fait moins de 32 caractères | 11 |
| Rôles et isolation | `require_role` ; la ressource d'un autre étudiant renvoie 404 (son existence n'est pas révélée) | 11 |
| Validation des entrées | Pydantic sur toutes les routes (message ≤ 2 000 caractères, mot de passe de 8 à 128 caractères…) | 11 |
| Injection SQL | SQLAlchemy et requêtes paramétrées ; aucune requête SQL construite par concaténation | 3 |
| Injection de prompt | Copie de l'étudiant isolée entre balises, note calculée par le code | 10 |
| Réponses de référence | Jamais envoyées avant la soumission (3 protections, testées) | 9 |
| XSS | `react-markdown` **sans** HTML brut | 12 |
| Coûts du LLM | Quotas de 100 requêtes et 200 000 tokens par étudiant et par jour (erreur 429) | 8 |
| Secrets | `.env` hors Git ; `.env.example` sans aucune valeur réelle | 2 |
| Exécution de code étudiant | **Aucune** (exercices de programmation non activés) | 9 |

**Manques identifiés** :
1. Rien n'empêchait d'essayer des milliers de mots de passe sur la connexion.
2. Aucun en-tête de sécurité HTTP.
3. `/docs` restait ouvert dans tous les environnements.
4. Les dépendances n'avaient jamais été auditées.
5. Aucun moyen de réinitialiser un mot de passe oublié.
6. Le paquet JS faisait 942 Ko.

## 17.2 Protection contre la force brute

Le fichier [app/core/rate_limit.py](../intelligent-tutor/backend/app/core/rate_limit.py) compte les **échecs** de connexion sur une fenêtre glissante de 15 minutes :
- au-delà de **5 échecs pour un même couple (IP, email)**, ce couple est bloqué ;
- au-delà de **20 échecs pour une même IP**, l'IP est bloquée (essais sur plusieurs comptes).

Le blocage renvoie **HTTP 429** avec l'en-tête `Retry-After`. **Même le bon mot de passe est alors refusé**, sinon l'attaquant saurait qu'il a trouvé le bon. Une connexion réussie remet à zéro le compteur du couple.

**Pourquoi ne pas bloquer l'email pour toutes les IP ?** Un attaquant pourrait alors empêcher la victime de se connecter (déni de service sur son compte).

**Limites** :
- Le compteur est **en mémoire d'un seul processus** : il est perdu au redémarrage et n'est pas partagé entre plusieurs instances. Avec plusieurs instances, il faudrait Redis.
- ⚠️ **Phase 18** : derrière un proxy (nginx), `request.client.host` serait l'IP du proxy, et tous les utilisateurs partageraient le compteur d'IP. Il faudra lancer uvicorn avec `--proxy-headers --forwarded-allow-ips=<IP du proxy>`.

## 17.3 En-têtes de sécurité et documentation de l'API

Un middleware ajoute ces en-têtes sur toutes les réponses `/api` :

| En-tête | Effet |
|---|---|
| `X-Content-Type-Options: nosniff` | Le navigateur n'« interprète » pas un JSON comme un script |
| `X-Frame-Options: DENY` et CSP `frame-ancestors 'none'` | Pas d'affichage dans une iframe (anti-clickjacking) |
| `Content-Security-Policy: default-src 'none'` | Une réponse JSON ne charge rien |
| `Referrer-Policy: no-referrer` | Aucune URL transmise à des sites tiers |
| `Cache-Control: no-store` | Les données personnelles ne sont jamais mises en cache |

`/docs`, `/redoc` et `/openapi.json` sont **désactivés si `APP_ENV=production`**, car ils décrivent toute la surface d'attaque. Ils restent actifs en développement.

## 17.4 Audit des dépendances

| Outil | Résultat |
|---|---|
| `pip-audit -r requirements.txt` | **0 vulnérabilité connue** |
| `pip-audit` (environnement installé) | 5 vulnérabilités dans **setuptools 78.1** (outil d'installation, non utilisé à l'exécution) → mis à jour : **0** |
| `npm audit` | **0 vulnérabilité** |

`torch 2.15.0+cpu` n'est pas audité, car il ne vient pas de PyPI mais de l'index PyTorch ; il ne sert qu'aux expériences de la phase 15.

Pour relancer l'audit : `pip install pip-audit`, puis `pip-audit -r requirements.txt` (backend) et `npm audit` (frontend). Seuls les **noms et versions** des paquets sont envoyés à la base de vulnérabilités.

## 17.5 Réinitialisation du mot de passe

```powershell
python -m scripts.reset_password --email admin@emsi.ma
```
- Le nouveau mot de passe est demandé **deux fois, de façon masquée**.
- La **règle de mot de passe est unique** (`check_password_strength`) et partagée avec l'inscription.
- L'email est insensible à la casse.
- Les jetons déjà émis restent valides jusqu'à leur expiration (120 min).
- 2 tests.

## 17.6 Découpage du code frontend

Les pages sont chargées **à la demande** avec `React.lazy` et `Suspense` ; le menu reste affiché pendant le chargement. Les pages de connexion restent dans le paquet principal.

| | Avant | Après |
|---|---|---|
| Premier téléchargement (JS) | 942 Ko (283 Ko gzip) | **335 Ko (109 Ko gzip)** |
| Tableau de bord (avec Recharts) | inclus | 416 Ko, chargé à l'ouverture, puis mis en cache |
| Markdown (cours, chat) | inclus | 164 Ko, partagé par les pages qui l'utilisent |

Les 7 tests Playwright vérifient que chaque page chargée à la demande s'affiche sans erreur.

## 17.7 Décision : où stocker le jeton de connexion ?

| | localStorage + en-tête `Authorization` (actuel) | Cookie `httpOnly` |
|---|---|---|
| Vol du jeton par une faille XSS | **Possible** | Impossible, car JavaScript ne lit pas le cookie |
| Actions faites par une faille XSS au nom de l'utilisateur | Possibles | **Possibles aussi** |
| Attaque CSRF | Impossible, car le navigateur n'envoie pas le jeton tout seul | Possible : il faut `SameSite` et un jeton anti-CSRF |
| Complexité | Simple | Cookie, déconnexion côté serveur, CORS avec identifiants, CSRF |

**Décision : on garde le jeton dans le localStorage**, et on réduit le risque XSS à la source :
1. Aucun HTML brut n'est affiché : `react-markdown` désactive le HTML, et React échappe tout le reste.
2. Le jeton expire au bout de 120 min.
3. En phase 18, une **Content-Security-Policy stricte** sera ajoutée sur le frontend, servi par nginx : scripts du même domaine uniquement.

**Justification** : le cookie `httpOnly` protège le **vol** du jeton, mais pas les **actions** d'une faille XSS, et il oblige à gérer le CSRF. Pour ce projet, empêcher l'XSS (points 1 et 3) protège mieux que de changer le stockage. C'est une perspective si l'application est déployée à grande échelle.

## Tests

| Suite | Nombre |
|---|---|
| Backend (pytest) | **197** ✅ (+5 sécurité, +2 réinitialisation) |
| Frontend (Vitest) | 3 ✅ |
| Bout en bout (Playwright) | 7 ✅ |
| Lint, types, build | 0 erreur |
