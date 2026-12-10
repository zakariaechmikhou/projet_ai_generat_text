# PHASE 1 — Analyse fonctionnelle et conception

**Projet** : Tuteur Pédagogique Intelligent — PFE EMSI, option IA & Data Science
**Statut** : brouillon à valider
**Date** : 2026-12-10

> Les diagrammes sont écrits en **Mermaid**. Pour les voir dans VS Code, installe l'extension *Markdown Preview Mermaid Support* puis ouvre l'aperçu (`Ctrl+Shift+V`). Ils s'affichent aussi directement sur GitHub et GitLab.

---

## Sommaire

1. Cahier des charges fonctionnel
2. Acteurs et rôles
3. Cas d'utilisation
4. Architecture technique complète
5. Diagramme de composants
6. Diagramme de séquence du chatbot RAG
7. Modèle conceptuel de données
8. Technologies retenues et justification
9. Découpage MVP / fonctionnalités avancées
10. Planning prévisionnel
11. Checklist de validation de la conception

---

## 1. Cahier des charges fonctionnel

### 1.1 Contexte et problématique

Les étudiants en informatique ont besoin d'aide en dehors des cours : explications reformulées, exercices adaptés à leur niveau, correction détaillée. Un enseignant ne peut pas assurer ce suivi individuel en permanence. Les chatbots généralistes répondent sans s'appuyer sur le contenu du cours, sans citer de sources et sans suivre la progression de l'étudiant.

**Problématique** : comment concevoir un tuteur disponible en permanence qui répond **à partir des documents du cours** (avec ses sources), génère et corrige des exercices, et adapte ses recommandations au **niveau mesuré** de chaque étudiant ?

### 1.2 Objectifs

| Code | Objectif | Mesure de réussite |
|------|----------|--------------------|
| O1 | Répondre aux questions à partir des documents pédagogiques | Réponses citant leurs sources ; Precision@5 et fidélité aux sources mesurées (phase 16) |
| O2 | Générer des exercices structurés et personnalisés | JSON valide selon le schéma Pydantic dans plus de 95 % des cas |
| O3 | Corriger automatiquement, avec une explication | QCM : 100 % exact. Questions ouvertes : MAE mesurée face à des notes humaines |
| O4 | Suivre la progression et recommander | Tableau de bord par matière et chapitre, recommandations justifiées |
| O5 | Estimer le niveau de maîtrise par ML | Modèle évalué (F1, ROC-AUC) sur un jeu de données documenté |
| O6 | Montrer une vraie démarche Data Science | Classifieur d'intentions, évaluation du RAG, expérimentations Deep Learning documentées |

### 1.3 Périmètre

**Inclus** : domaine informatique (Python, ML, DL, NLP, IA), interface en français, trois espaces (étudiant, enseignant, administrateur), documents de cours au format Markdown.

**Exclus de la V1** : autres langues (l'architecture est prévue pour), exécution de code étudiant (on la conçoit mais on ne l'active pas), application mobile native (le site est responsive), import de PDF (seul le Markdown est accepté en V1, le PDF viendra en extension).

### 1.4 Exigences fonctionnelles

| ID | Exigence | Acteur | Priorité |
|----|----------|--------|----------|
| EF01 | S'inscrire, se connecter, se déconnecter | Tous | MVP |
| EF02 | Consulter les matières, chapitres et contenus | Étudiant | MVP |
| EF03 | Poser une question au tuteur (chat RAG avec sources) | Étudiant | MVP |
| EF04 | Retrouver l'historique des conversations | Étudiant | MVP |
| EF05 | Générer des exercices (matière, chapitre, niveau, type, nombre) | Étudiant | MVP |
| EF06 | Répondre à un exercice et le soumettre | Étudiant | MVP |
| EF07 | Recevoir une correction notée et commentée | Étudiant | MVP |
| EF08 | Consulter ses notes et sa progression | Étudiant | MVP |
| EF09 | Recevoir des recommandations d'exercices | Étudiant | MVP (par règles) puis ML |
| EF10 | Gérer son profil | Étudiant | MVP |
| EF11 | Gérer les matières, chapitres et documents | Enseignant | Avancé |
| EF12 | Consulter les résultats et difficultés des étudiants | Enseignant | Avancé |
| EF13 | Gérer les utilisateurs, rôles et paramètres | Admin | Avancé |
| EF14 | Voir des statistiques globales | Admin | Avancé |
| EF15 | Lancer ou mettre à jour l'indexation des documents | Admin, Enseignant | MVP (script), puis Avancé (interface) |

### 1.5 Exigences non fonctionnelles

| ID | Exigence |
|----|----------|
| ENF01 | **Sécurité** : JWT, mots de passe hachés (bcrypt/argon2), contrôle d'accès par rôle, secrets dans `.env` |
| ENF02 | **Intégrité pédagogique** : les réponses de référence ne sont jamais envoyées au client avant la soumission |
| ENF03 | **Honnêteté du RAG** : aucune source inventée ; le tuteur dit quand les documents ne suffisent pas |
| ENF04 | **Performance** : réponse du chat en moins de 10 s avec une API LLM (moins de 30 s en local sur CPU) |
| ENF05 | **Coûts** : quotas de requêtes LLM par utilisateur et par jour, journalisation des tokens consommés |
| ENF06 | **Extensibilité** : ajouter une matière ou une langue sans toucher au code des modules IA |
| ENF07 | **Portabilité** : lancement local avec `docker compose up`, procédure documentée pour Windows |
| ENF08 | **Qualité** : tests automatisés, code typé (type hints en Python, TypeScript strict), modules découplés |
| ENF09 | **Données personnelles** : consentement avant toute collecte de réponses pour l'évaluation, anonymisation des jeux de test |

---

## 2. Acteurs et rôles

| Acteur | Type | Rôle | Permissions principales |
|--------|------|------|-------------------------|
| **Étudiant** | Humain, principal | Apprend avec le tuteur | Chat, exercices, voir **ses** résultats et **son** profil |
| **Enseignant** | Humain | Fournit les contenus et suit les étudiants | Gérer matières, chapitres et documents ; voir les résultats de ses matières |
| **Administrateur** | Humain | Gère la plateforme | Tout ce qui précède, plus utilisateurs, rôles, paramètres et statistiques globales |
| **Fournisseur LLM** | Système externe | Génère les textes (réponses, exercices, corrections) | Appelé uniquement par le backend |
| **Modèles d'embeddings et de reranking** | Système interne | Représentation sémantique et tri des passages | Utilisés par le module RAG |

**Contrôle d'accès (RBAC)** : chaque utilisateur a **un** rôle (`student`, `teacher` ou `admin`). Les permissions sont vérifiées côté backend, par une dépendance FastAPI ajoutée à chaque route. Le frontend ne fait que masquer les menus : ce n'est jamais lui qui sécurise.

---

## 3. Cas d'utilisation

### 3.1 Diagramme global

```mermaid
flowchart LR
    E((Étudiant))
    T((Enseignant))
    A((Administrateur))
    LLM[[Fournisseur LLM]]

    subgraph Système["Tuteur Pédagogique Intelligent"]
        UC1([S'authentifier])
        UC2([Consulter matières / chapitres])
        UC3([Poser une question au tuteur])
        UC4([Générer des exercices])
        UC5([Soumettre ses réponses])
        UC6([Consulter la correction])
        UC7([Consulter sa progression])
        UC8([Recevoir des recommandations])
        UC9([Gérer son profil])
        UC10([Gérer matières / chapitres])
        UC11([Déposer des documents])
        UC12([Analyser les résultats étudiants])
        UC13([Gérer utilisateurs et rôles])
        UC14([Consulter statistiques globales])
        UC15([Indexer / réindexer les documents])
    end

    E --- UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7 & UC8 & UC9
    T --- UC1 & UC10 & UC11 & UC12 & UC15
    A --- UC1 & UC13 & UC14 & UC15 & UC10

    UC3 -.-> LLM
    UC4 -.-> LLM
    UC5 -.->|questions ouvertes| LLM
    UC11 -.->|include| UC15
    UC5 -.->|include| UC6
```

### 3.2 Fiches des cas d'utilisation principaux

**UC3 — Poser une question au tuteur**

| Élément | Description |
|---------|-------------|
| Acteur | Étudiant (authentifié) |
| Pré-condition | Documents indexés dans Qdrant |
| Scénario nominal | 1. L'étudiant choisit, s'il le veut, une matière ou un chapitre, puis écrit sa question. 2. Le système détecte l'intention. 3. Il cherche les passages pertinents (filtrés par matière et chapitre). 4. Il construit le contexte et appelle le LLM. 5. Il affiche la réponse **avec ses sources**. 6. Il enregistre l'échange. |
| Alternative A1 | Aucun passage assez pertinent : le tuteur répond « les documents du cours ne couvrent pas suffisamment ce sujet » et peut proposer une explication générale **clairement signalée comme hors cours**. |
| Alternative A2 | Intention `EXERCISE_GENERATION` : le système propose de basculer vers le générateur d'exercices. |
| Exception | LLM indisponible ou quota atteint : message d'erreur clair, rien n'est enregistré à moitié. |

**UC4 — Générer des exercices**

| Élément | Description |
|---------|-------------|
| Acteur | Étudiant |
| Entrées | Matière, chapitre, niveau (facile, moyen, difficile), type (QCM, question ouverte, programmation, étude de cas), nombre de questions (1 à 10) |
| Scénario | 1. Le système récupère des passages du chapitre (RAG) pour **ancrer** les exercices dans le cours. 2. Le LLM produit du JSON. 3. Pydantic valide ce JSON ; en cas d'échec, une nouvelle tentative est faite (2 au maximum). 4. Les questions et les réponses de référence sont enregistrées dans **des tables séparées**. 5. Seuls les énoncés (et les choix des QCM) sont renvoyés à l'étudiant. |
| Règle | Les réponses de référence ne sont jamais renvoyées avant la soumission (ENF02). |

**UC5 et UC6 — Soumettre ses réponses et recevoir la correction**

| Élément | Description |
|---------|-------------|
| Scénario | 1. L'étudiant soumet ses réponses : une `attempt` est créée. 2. Les QCM sont corrigés de façon déterministe (comparaison des choix). 3. Les questions ouvertes sont corrigées par le LLM à partir du barème, avec une sortie JSON validée (note par critère, erreurs, commentaire). 4. Les notes, la progression et les recommandations sont mises à jour. 5. La correction s'affiche avec la réponse de référence. |
| Règle | La similarité sémantique n'est jamais le seul critère de note. Un échantillon de corrections est validé par un humain (phase 16). |

**UC11 et UC15 — Déposer et indexer des documents**

| Élément | Description |
|---------|-------------|
| Scénario | 1. Dépôt d'un fichier `.md` rattaché à une matière et un chapitre. 2. Calcul d'une empreinte (hash SHA-256) du contenu. 3. Si l'empreinte n'a pas changé, rien n'est fait. 4. Sinon : nettoyage, découpage en chunks, embeddings, suppression des anciens vecteurs du document, puis insertion des nouveaux dans Qdrant. 5. Le statut du document passe à `indexed`. |

---

## 4. Architecture technique complète

### 4.1 Vue d'ensemble

L'architecture compte **trois niveaux** et **deux bases de données** spécialisées. Le backend est un **monolithe modulaire** : une seule application FastAPI, découpée en couches (API, services, repositories) et en modules IA indépendants.

```mermaid
flowchart TB
    subgraph Client["Navigateur"]
        FE["Frontend React + TypeScript<br/>Tailwind · React Router · Axios · Recharts"]
    end

    subgraph Backend["Backend FastAPI (monolithe modulaire)"]
        API["Couche API<br/>routers REST + validation Pydantic + JWT/RBAC"]
        SVC["Couche Services<br/>logique métier"]
        REPO["Couche Repositories<br/>accès données SQLAlchemy"]
        subgraph AI["Moteur IA (app/ai)"]
            NLP["nlp/<br/>intentions"]
            RAG["rag/<br/>ingestion + recherche"]
            LLMM["llm/<br/>abstraction fournisseurs"]
            EXO["exercises/<br/>génération"]
            EVAL["evaluation/<br/>correction"]
            ML["ml/<br/>maîtrise + recommandations"]
        end
    end

    PG[("PostgreSQL<br/>données métier")]
    QD[("Qdrant<br/>vecteurs + chunks")]
    EXT[["LLM<br/>API ou local"]]
    MOD[["Modèles locaux<br/>embeddings · reranker · sklearn"]]

    FE -- "HTTPS / JSON" --> API
    API --> SVC
    SVC --> REPO --> PG
    SVC --> AI
    RAG --> QD
    RAG --> MOD
    NLP --> MOD
    ML --> MOD
    LLMM --> EXT
    EXO --> RAG & LLMM
    EVAL --> LLMM
```

### 4.2 Rôle de chaque couche du backend

| Couche | Dossier | Responsabilité | Ne fait **pas** |
|--------|---------|----------------|-----------------|
| API | `app/api/` | Routes, validation des entrées et sorties, authentification, codes HTTP | Pas de logique métier, pas de SQL |
| Schémas | `app/schemas/` | Modèles Pydantic des requêtes et réponses (**schémas étudiant ≠ schémas internes**) | — |
| Services | `app/services/` | Logique métier et orchestration (ex. : soumettre une tentative → corriger → mettre à jour la progression) | Pas de SQL direct |
| Repositories | `app/repositories/` | Requêtes SQLAlchemy | Pas de règles métier |
| Modèles | `app/models/` | Tables SQLAlchemy | — |
| IA | `app/ai/` | Modules IA **sans dépendance à FastAPI**, testables seuls | Ne connaît pas HTTP |
| Core | `app/core/` | Configuration (`pydantic-settings`), sécurité, journalisation | — |

### 4.3 Principes de conception

1. **Abstraction du LLM** : une interface `LLMProvider` avec `generate()` et `generate_json()`, et une implémentation par fournisseur (Ollama, Groq, OpenAI, Anthropic…). Le fournisseur se choisit dans le `.env`. On peut ainsi changer de LLM sans toucher au reste du code, et comparer les fournisseurs en phase 16.
2. **Sorties structurées** : toute sortie LLM exploitée par le code (exercices, corrections) passe par un schéma Pydantic, avec 2 nouvelles tentatives au maximum.
3. **Prompts versionnés** : les prompts sont des fichiers modèles dans `app/ai/llm/prompts/`, pas des chaînes éparpillées dans le code.
4. **Séparation stricte des réponses de référence** : une table `answer_keys` à part, des schémas Pydantic `QuestionPublic` (sans réponse) et `QuestionWithKey` (interne), et des tests qui vérifient qu'aucune route étudiant ne renvoie de clé avant la soumission.
5. **Indexation idempotente** : on recalcule les embeddings seulement si l'empreinte du contenu a changé.
6. **Traitements longs** : en V1, l'indexation se lance par un script en ligne de commande. Un worker asynchrone (`arq`/`Celery` avec Redis) ne sera ajouté que si le besoin est mesuré.

### 4.4 Infrastructure locale (Docker Compose)

| Service | Image | Port | Rôle |
|---------|-------|------|------|
| `postgres` | `postgres:16` | 5432 | Données métier |
| `qdrant` | `qdrant/qdrant` | 6333 | Base vectorielle |
| `backend` | build local (Python 3.12) | 8000 | API FastAPI |
| `frontend` | build local (Node 22) | 5173 (dev) / 80 (prod) | Interface React |

> **Pendant le développement** : PostgreSQL et Qdrant tournent dans Docker, tandis que le backend et le frontend tournent directement sous Windows (rechargement à chaud plus rapide). Les quatre services ne passent tous dans Docker qu'à la phase 18.

---

## 5. Diagramme de composants

```mermaid
flowchart LR
    subgraph Frontend
        direction TB
        P[Pages<br/>Login · Dashboard · Chat · Cours<br/>Exercices · Correction · Résultats · Profil · Admin]
        C[Composants réutilisables<br/>ChatWindow · ExerciseCard · StatCard · ProgressChart · Sidebar]
        CTX[AuthContext]
        S[services/api.ts<br/>Axios + intercepteur JWT]
        P --> C
        P --> CTX
        P --> S
    end

    subgraph Backend
        direction TB
        R_AUTH[auth router]
        R_SUB[subjects router]
        R_CHAT[chat router]
        R_EXO[exercises router]
        R_COR[correction router]
        R_PROG[progress router]
        R_ADM[admin router]

        S_AUTH[AuthService]
        S_CHAT[ChatService]
        S_EXO[ExerciseService]
        S_COR[CorrectionService]
        S_PROG[ProgressService]
        S_DOC[DocumentService]

        I_INT[IntentClassifier]
        I_RET[Retriever + Reranker]
        I_ING[IngestionPipeline]
        I_GEN[ExerciseGenerator]
        I_GRD[Grader]
        I_MAS[MasteryPredictor]
        I_LLM[LLMProvider]

        R_AUTH --> S_AUTH
        R_CHAT --> S_CHAT
        R_EXO --> S_EXO
        R_COR --> S_COR
        R_PROG --> S_PROG
        R_ADM --> S_DOC
        R_SUB --> S_DOC

        S_CHAT --> I_INT & I_RET & I_LLM
        S_EXO --> I_GEN
        I_GEN --> I_RET & I_LLM
        S_COR --> I_GRD
        I_GRD --> I_LLM
        S_COR --> S_PROG
        S_PROG --> I_MAS
        S_DOC --> I_ING
    end

    S -- REST/JSON --> R_AUTH & R_SUB & R_CHAT & R_EXO & R_COR & R_PROG & R_ADM
    Backend -- SQLAlchemy --> PG[(PostgreSQL)]
    I_RET & I_ING -- qdrant-client --> QD[(Qdrant)]
    I_LLM -- HTTP --> LLM[[LLM]]
```

---

## 6. Diagramme de séquence du chatbot RAG

```mermaid
sequenceDiagram
    autonumber
    actor E as Étudiant
    participant FE as Frontend React
    participant API as FastAPI /api/chat
    participant CS as ChatService
    participant IC as IntentClassifier
    participant EM as Embedder (Transformer)
    participant QD as Qdrant
    participant RR as Reranker (Cross-Encoder)
    participant LLM as LLMProvider
    participant DB as PostgreSQL

    E->>FE: Saisit la question (+ matière/chapitre optionnels)
    FE->>API: POST /api/chat {message, conversation_id, subject_id?, chapter_id?} + JWT
    API->>API: Vérifie JWT + valide l'entrée (Pydantic) + quota LLM
    API->>CS: handle_message(user, payload)
    CS->>DB: Charge les derniers messages (contexte conversationnel)
    CS->>IC: predict(question)
    IC-->>CS: intention (ex. EXPLANATION, conf. 0.87)

    alt intention = EXERCISE_GENERATION
        CS-->>FE: Suggestion « ouvrir le générateur d'exercices »
    else intention de type question de cours
        CS->>EM: embed(question, input_type="query")
        EM-->>CS: vecteur (2048 dimensions)
        CS->>QD: search(vecteur, top_k=20, filtre subject/chapter)
        QD-->>CS: 20 chunks + scores + métadonnées
        opt reranking activé
            CS->>RR: score(question, chunk) × 20
            RR-->>CS: chunks triés
        end
        CS->>CS: Garde les top 5 au-dessus du seuil de pertinence
        alt aucun chunk pertinent
            CS->>LLM: Prompt « hors documents » (réponse signalée comme non sourcée)
        else chunks pertinents
            CS->>LLM: Prompt système + contexte numéroté [1]..[5] + question
        end
        LLM-->>CS: Réponse avec citations [n]
        CS->>CS: Vérifie que chaque [n] cité existe dans le contexte
        CS->>DB: INSERT messages (question, réponse, sources, intention, tokens)
        CS-->>API: {answer, sources[], intent, grounded: true/false}
    end
    API-->>FE: 200 OK (JSON)
    FE-->>E: Affiche la réponse + cartes « Sources »
```

**Point important pour le jury** : à l'étape 15, le code vérifie que les numéros de sources cités par le LLM existent vraiment dans le contexte fourni. C'est un garde-fou concret contre les sources inventées (ENF03).

---

## 7. Modèle conceptuel de données

### 7.1 Diagramme entité-association

```mermaid
erDiagram
    ROLES ||--o{ USERS : "attribué à"
    USERS ||--o{ CONVERSATIONS : "possède"
    CONVERSATIONS ||--o{ MESSAGES : "contient"
    SUBJECTS ||--o{ CHAPTERS : "se divise en"
    CHAPTERS ||--o{ CONCEPTS : "couvre"
    CHAPTERS ||--o{ DOCUMENTS : "documenté par"
    USERS ||--o{ DOCUMENTS : "dépose"
    USERS ||--o{ EXERCISES : "génère"
    CHAPTERS ||--o{ EXERCISES : "porte sur"
    EXERCISES ||--|{ QUESTIONS : "comprend"
    QUESTIONS ||--|| ANSWER_KEYS : "a pour clé"
    CONCEPTS ||--o{ QUESTIONS : "évaluée par"
    EXERCISES ||--o{ ATTEMPTS : "tenté via"
    USERS ||--o{ ATTEMPTS : "réalise"
    ATTEMPTS ||--|{ STUDENT_ANSWERS : "regroupe"
    QUESTIONS ||--o{ STUDENT_ANSWERS : "reçoit"
    STUDENT_ANSWERS ||--|| CORRECTIONS : "corrigée par"
    USERS ||--o{ PROGRESS : "suivi"
    CHAPTERS ||--o{ PROGRESS : "mesuré sur"
    USERS ||--o{ RECOMMENDATIONS : "reçoit"
    CHAPTERS ||--o{ RECOMMENDATIONS : "cible"

    ROLES { int id PK
        string name UK "student|teacher|admin" }
    USERS { uuid id PK
        string email UK
        string password_hash
        string full_name
        int role_id FK
        string locale "fr"
        bool is_active
        timestamp created_at }
    SUBJECTS { int id PK
        string slug UK
        string name
        text description
        string locale }
    CHAPTERS { int id PK
        int subject_id FK
        string slug
        string title
        int position }
    CONCEPTS { int id PK
        int chapter_id FK
        string name
        text description }
    DOCUMENTS { uuid id PK
        int chapter_id FK
        uuid uploaded_by FK
        string title
        string file_path
        string content_hash "SHA-256"
        string status "pending|indexed|failed"
        int chunk_count
        timestamp indexed_at }
    CONVERSATIONS { uuid id PK
        uuid user_id FK
        int subject_id FK "nullable"
        string title
        timestamp created_at }
    MESSAGES { uuid id PK
        uuid conversation_id FK
        string role "user|assistant"
        text content
        string intent
        jsonb sources
        int tokens_used
        timestamp created_at }
    EXERCISES { uuid id PK
        uuid created_by FK
        int chapter_id FK
        string difficulty "easy|medium|hard"
        string exercise_type
        string llm_model
        timestamp created_at }
    QUESTIONS { uuid id PK
        uuid exercise_id FK
        int concept_id FK "nullable"
        int position
        string question_type "mcq|open|code|case"
        text statement
        jsonb choices "si QCM"
        float max_points
        string skill }
    ANSWER_KEYS { uuid id PK
        uuid question_id FK "UK"
        jsonb correct_answer
        jsonb rubric "barème par critère"
        text explanation
        jsonb references }
    ATTEMPTS { uuid id PK
        uuid user_id FK
        uuid exercise_id FK
        timestamp started_at
        timestamp submitted_at
        float total_score
        float max_score }
    STUDENT_ANSWERS { uuid id PK
        uuid attempt_id FK
        uuid question_id FK
        jsonb answer
        int time_spent_sec }
    CORRECTIONS { uuid id PK
        uuid student_answer_id FK "UK"
        float score
        jsonb criteria_scores
        jsonb errors
        text feedback
        string grader "deterministic|llm|human"
        bool human_validated }
    PROGRESS { uuid id PK
        uuid user_id FK
        int chapter_id FK
        int exercises_done
        int correct_answers
        float avg_score
        float mastery_score "0..1"
        timestamp updated_at }
    RECOMMENDATIONS { uuid id PK
        uuid user_id FK
        int chapter_id FK
        string reason
        string source "rules|ml"
        bool is_done
        timestamp created_at }
```

### 7.2 Choix de modélisation à justifier devant le jury

| Choix | Justification |
|-------|---------------|
| `ANSWER_KEYS` séparée de `QUESTIONS` | Garantit ENF02 : une requête sur les questions ne peut pas renvoyer la réponse par accident. On peut même restreindre les droits SQL sur cette table. |
| Table **`CONCEPTS`** (ajoutée au minimum demandé) | Le module 6 doit prédire la maîtrise **par notion**. Le chapitre est trop large ; sans notion explicite, les variables de « historique par notion » n'existent pas. |
| `ATTEMPTS` séparée de `EXERCISES` | Un étudiant peut refaire un exercice. Le nombre de tentatives est une variable du modèle de maîtrise. |
| `CORRECTIONS.grader` et `human_validated` | Permettent de comparer correction LLM et correction humaine (MAE, RMSE en phase 16). |
| `DOCUMENTS.content_hash` | Évite de réindexer un document qui n'a pas changé. |
| `MESSAGES.sources` en `jsonb` | Garde une trace des sources affichées, pour l'audit et l'évaluation de la fidélité. |
| UUID pour les entités exposées à l'API | Évite qu'on devine les identifiants (`/exercises/1`, `/exercises/2`…). |

**Index prévus** : `users(email)`, `chapters(subject_id, position)`, `messages(conversation_id, created_at)`, `attempts(user_id, submitted_at)`, `progress(user_id, chapter_id)` UNIQUE, `documents(chapter_id, content_hash)`.

### 7.3 Données dans Qdrant (pas dans PostgreSQL)

Une collection `course_chunks`. Chaque point contient :
- `vector` : l'embedding du chunk (2048 dimensions avec `nemotron-3.5-embed-1b` ; 768 en local avec `multilingual-e5-base`) ;
- `payload` : `document_id`, `subject_slug`, `chapter_slug`, `section_title`, `chunk_index`, `text`, `content_hash`, `locale`.

Des index de payload sur `subject_slug` et `chapter_slug` rendent les recherches filtrées rapides. Le lien entre les deux bases se fait par `document_id`.

---

## 8. Technologies retenues et justification

### 8.1 Ta machine (vérifiée le 2026-12-10)

| Élément | Valeur | Conséquence |
|---------|--------|-------------|
| RAM | 16 Go | Suffit pour Docker + PostgreSQL + Qdrant + embeddings sur CPU. Un LLM local de 7-8B tient, mais juste. |
| GPU | AMD Radeon RX 5700 XT | **Pas de CUDA.** PyTorch tournera **sur CPU** sous Windows. Le support de ce GPU par Ollama sous Windows est **incertain** : à vérifier en phase 2 avec un test réel. |
| Python | 3.12 et 3.13 installés | On utilise **3.12** pour le backend : c'est la version la plus sûre pour PyTorch, sentence-transformers et scikit-learn. |
| Node.js | 22 | OK pour Vite et React. |
| Docker | 29.6, démon actif | OK. |

### 8.2 Choix techniques

| Domaine | Retenu | Alternatives écartées | Justification |
|---------|--------|-----------------------|---------------|
| Frontend | React + TypeScript + **Vite** | Create React App (abandonné), Next.js | Vite est l'outil standard actuel, rapide. Pas besoin de rendu serveur. |
| Style | Tailwind CSS | MUI, Bootstrap | Imposé par le cahier des charges, et rend facile la charte bleu marine / turquoise. |
| Graphiques | Recharts | Chart.js | Imposé, et pensé pour React. |
| Backend | FastAPI + Pydantic v2 | Django, Flask | Asynchrone, validation et Swagger générés automatiquement, très présent dans les projets IA. |
| ORM et migrations | SQLAlchemy 2 + Alembic | Django ORM, SQLModel | Imposé, et c'est le standard. |
| Base relationnelle | PostgreSQL 16 | MySQL | `jsonb`, robustesse, imposé. |
| Base vectorielle | Qdrant | Chroma, FAISS, pgvector | Imposé. Filtres sur le payload efficaces, image Docker simple, interface web pour la démo. |
| Embeddings | **API NVIDIA : `nvidia/nemotron-3.5-embed-1b`** (2048 dimensions), derrière une abstraction. En local, `intfloat/multilingual-e5-base` (sentence-transformers, 768 dimensions) sert de comparaison et de solution de secours | `nemotron-3.5-embed-8b` (4096 dimensions, légèrement meilleur mais vecteurs 2× plus gros), `paraphrase-multilingual-MiniLM` (local, léger) | **Mis à jour le 2026-12-10.** Ta machine n'a pas de CUDA, donc l'API évite de calculer les embeddings sur le CPU. Testé en français : similarité de 0,66 avec un passage pertinent contre 0,08 avec un passage hors sujet. Comparaison API vs local prévue en phase 16. |
| Reranker | `BAAI/bge-reranker-v2-m3` (Cross-Encoder, **facultatif**) | `bge-reranker-base` (anglais et chinois seulement) | Multilingue. Lent sur CPU, donc on ne reranke que les 20 meilleurs résultats, et on mesure le gain. |
| Classifieur d'intentions | Règles → TF-IDF + LogReg / SVM (scikit-learn) | Fine-tuning de CamemBERT | Imposé, interprétable. CamemBERT pourra servir de comparaison Deep Learning en phase 15. |
| Maîtrise | LogReg → Random Forest (scikit-learn) | DKT (LSTM) | Imposé. Présenté honnêtement comme un modèle « inspiré du Knowledge Tracing ». |
| LLM | **API NVIDIA NIM : `nvidia/nemotron-3.5-lightning-30b-a3b`**, derrière une abstraction `LLMProvider` (voir 8.3) | Hugging Face Inference Providers (choix initial, crédit épuisé : erreur 402), Ollama local (pas de CUDA), OpenAI, Anthropic | Gratuit avec la clé NVIDIA déjà utilisée pour les embeddings. Testé : bon français, JSON valide, 1 à 2 s. |
| Orchestration RAG | **Code maison** (qdrant-client + sentence-transformers) | LangChain, LlamaIndex | Le pipeline est simple. Le code maison est plus lisible, plus facile à expliquer au jury, et a moins de dépendances. |
| Authentification | JWT (`pyjwt`) + `passlib`/`argon2` | Sessions serveur | Standard pour une SPA avec une API REST. |
| Tests | pytest + httpx, Vitest + Testing Library, Playwright (E2E) | — | Standards de chaque écosystème. |
| Déploiement | Docker Compose | Kubernetes | Suffisant pour un PFE, imposé. |

### 8.3 Choix du LLM — ✅ API NVIDIA NIM (mis à jour le 2026-12-11)

**Historique de la décision** (à mentionner dans le rapport, c'est une démarche réelle) :
1. **2026-12-10** : choix initial de **Hugging Face Inference Providers**.
2. **2026-12-11** : le token Hugging Face est valide, mais l'API répond **« 402 Payment Required »** : le crédit gratuit du compte est épuisé. Tous les modèles Hugging Face sont donc bloqués sans paiement.
3. La clé NVIDIA (déjà utilisée pour les embeddings) donne aussi accès **gratuitement** à des LLM. Après des tests comparatifs, **décision de l'étudiant : tout passer par NVIDIA** (LLM + embeddings, une seule clé).

**Tests du 2026-12-11** (explication en français + génération d'un QCM au format JSON) :

| Modèle | Français | JSON | Latence | Verdict |
|--------|----------|------|---------|---------|
| **`nvidia/nemotron-3.5-lightning-30b-a3b`** | ✅ | ✅ valide | **0,8 à 2 s** | **Retenu** |
| `nvidia/nemotron-3.5-bolt-e4b` | ✅ | ✅ valide | 1 à 2,6 s | Alternative plus petite (comparaison en phase 16) |
| `minimaxai/minimax-m3.1-flash` | ✅ | ✅ valide | 53 à 64 s | Trop lent |
| Mistral Large 4, GLM 5.3, Kimi K3.1, Gemma 3 | — | — | — | Erreur 400 / 404 / 503 ou délai dépassé |

**Points d'attention** :
- **Mode raisonnement** : les modèles Nemotron 3.5 « réfléchissent » avant de répondre. Sans le paramètre `chat_template_kwargs: {"enable_thinking": false}`, la réponse peut être **vide**, car tous les tokens sont consommés par le raisonnement. Ce réglage est indispensable.
- **Limites du service gratuit** : débit limité, et le catalogue de modèles change (le modèle d'embeddings de l'ancien projet a été retiré le 16/11/2026). → Quotas par utilisateur (ENF05), nouvelles tentatives automatiques, et modèles configurables dans `.env`.
- **Abstraction conservée** : l'interface `LLMProvider` (phase 8) isole le fournisseur. Changer de LLM se fait dans `.env` (`LLM_PROVIDER`, `LLM_MODEL`), sans toucher au code.
- **Sorties JSON** : validées avec Pydantic, avec nouvel essai en cas d'erreur (§ 4.3).
- **Données envoyées à un tiers** : les questions des étudiants et les passages de cours sont envoyés à l'API NVIDIA. À mentionner dans la partie « données personnelles » du rapport.
- **Honnêteté** : on **utilise** des modèles pré-entraînés en inférence, sans les entraîner nous-mêmes.

**Cohérence** : le LLM et les embeddings passent par la **même API NVIDIA**, avec une seule clé. Le reranker (`BAAI/bge-reranker-v2-m3`, facultatif) et les embeddings locaux de comparaison viendront du Hub Hugging Face (téléchargement gratuit de modèles publics) en phase 15.

---

## 9. Découpage MVP / fonctionnalités avancées

### 9.1 MVP (doit fonctionner de bout en bout avant toute extension)

| Bloc | Contenu du MVP |
|------|----------------|
| Authentification | Inscription et connexion de l'étudiant, JWT, rôles en base (`student` par défaut, `admin` créé par un script) |
| Contenus | 5 matières et leurs chapitres créés par un script. Documents Markdown rédigés dans `data/` |
| Ingestion | Script en ligne de commande : Markdown → chunks → embeddings → Qdrant, idempotent |
| Chat RAG | Recherche filtrée, réponse **avec sources**, détection « hors documents », historique |
| Intentions | **Routage par règles** (mots-clés), déjà en place pour accueillir le modèle ML |
| Exercices | Génération de **QCM et questions ouvertes**, JSON validé, clés séparées |
| Correction | QCM déterministes, questions ouvertes corrigées par le LLM avec un barème |
| Progression | Statistiques par matière et chapitre, graphiques simples, recommandations **par règles** (chapitres sous 50 %) |
| Frontend | Pages 1 à 11 (sans l'administration), responsive |
| Infrastructure | PostgreSQL et Qdrant dans Docker Compose, README de lancement |

### 9.2 Fonctionnalités avancées (après validation du MVP)

| Priorité | Fonctionnalité | Phase |
|----------|----------------|-------|
| ⭐⭐⭐ | Classifieur d'intentions ML (TF-IDF + LogReg/SVM) et son évaluation | 14 |
| ⭐⭐⭐ | Évaluation du RAG (Precision@K, MRR, nDCG) : vecteurs seuls vs vecteurs + reranking | 15–16 |
| ⭐⭐⭐ | Évaluation de la correction face à des notes humaines (MAE, RMSE) | 16 |
| ⭐⭐ | Reranker Cross-Encoder | 15 |
| ⭐⭐ | Prédiction de maîtrise (LogReg / Random Forest) **si un jeu de données existe** | 14 |
| ⭐⭐ | Espace enseignant (matières, documents, résultats) | après 13 |
| ⭐⭐ | Espace administrateur (utilisateurs, statistiques) | après 13 |
| ⭐⭐ | Dockerisation complète (frontend + backend) | 18 |
| ⭐ | Comparaison de CamemBERT avec TF-IDF pour les intentions | 15 |
| ⭐ | Exercices de programmation avec un bac à sable isolé | extension |
| ⭐ | Fine-tuning LoRA | extension, peu réaliste sans GPU CUDA |
| ⭐ | Worker asynchrone, import de PDF, autres langues | extension |

> ⭐⭐⭐ = indispensable pour la soutenance en IA et Data Science. Les évaluations scientifiques ne sont **pas facultatives** : c'est ce qui distingue un PFE de Data Science d'un simple projet web.

### 9.3 Risque sur le jeu de données de maîtrise

Le module 6 a besoin de données d'historique. Trois pistes, à présenter honnêtement :
1. Collecter de vraies données auprès de camarades volontaires (avec leur consentement).
2. Utiliser un jeu de données public de Knowledge Tracing (par ex. ASSISTments) pour **valider la méthode**, en le disant clairement.
3. Générer des données synthétiques, **annoncées comme synthétiques**, seulement pour tester le pipeline.

---

## 10. Planning prévisionnel

> ⚠️ **La date de soutenance n'est pas encore connue.** Le planning ci-dessous suppose **16 semaines**. Il sera recalé dès que la date sera fixée.

| Semaine | Phases | Livrable vérifiable |
|---------|--------|---------------------|
| S1 | 1 — Conception | Ce document validé |
| S2 | 2 — Environnement | venv Python 3.12, projet Vite, PostgreSQL et Qdrant dans Docker, `/health` répond |
| S3 | 3 — Modélisation PostgreSQL | Modèles SQLAlchemy, première migration Alembic, script de données initiales |
| S3–S4 | 4 — Base documentaire | 5 matières, environ 25 chapitres en Markdown dans `data/` |
| S4 | 5–6 — Ingestion + Qdrant | Script d'indexation idempotent, recherche testée en ligne de commande |
| S5 | 7–8 — RAG + LLM | Réponses sourcées en ligne de commande, abstraction LLM avec 2 fournisseurs |
| S6 | 9 — Exercices | Génération JSON validée (QCM et questions ouvertes) |
| S7 | 10 — Correction | Correction des QCM et des questions ouvertes, tests |
| S8 | 11 — API FastAPI | Toutes les routes du MVP, Swagger, tests d'API |
| S9–S10 | 12 — Frontend | Pages 1 à 11 connectées à l'API |
| S10 | 13 — Progression | Tableau de bord, recommandations par règles → **🎯 MVP TERMINÉ** |
| S11 | 14 — ML avancé | Classifieur d'intentions évalué, modèle de maîtrise si données |
| S12 | 15 — Expériences DL | Reranker, comparaison d'embeddings, CamemBERT |
| S13 | 16 — Évaluation | Métriques RAG, ML et correction, tableaux de résultats |
| S14 | 17–18 — Sécurité + Docker | Quotas, journaux, `docker compose up` complet |
| S15–S16 | 19 — Rapport | Rapport PFE, slides, répétition de la démo |

**Marge** : en cas de retard, on réduit d'abord les priorités ⭐, jamais l'évaluation scientifique.

---

## 11. Checklist de validation de la conception

Coche chaque point avant de passer à la phase 2 :

**Fonctionnel**
- [ ] Les exigences EF01 à EF15 correspondent à ce que je veux construire
- [ ] Le périmètre du MVP (§ 9.1) est réaliste pour moi
- [ ] Je sais expliquer chaque cas d'utilisation principal (UC3, UC4, UC5)

**Architecture**
- [ ] Je comprends la différence entre PostgreSQL (métier) et Qdrant (vecteurs)
- [ ] Je comprends les couches API → Services → Repositories et pourquoi `app/ai` ne dépend pas de FastAPI
- [ ] Je sais expliquer le diagramme de séquence RAG étape par étape

**Données**
- [ ] Le modèle de données me convient, y compris l'ajout de la table `CONCEPTS`
- [ ] Je comprends pourquoi `ANSWER_KEYS` est une table séparée

**Décisions à prendre (bloquantes pour la phase 2 ou 8)**
- [x] **Fournisseur LLM choisi** : API NVIDIA NIM, nemotron-3.5-lightning (§ 8.3)
- [x] Clé NVIDIA testée (LLM + embeddings)
- [ ] **Date de soutenance** connue → planning recalé
- [ ] Modèle d'embeddings `multilingual-e5-base` accepté
- [ ] Orchestration RAG en code maison (sans LangChain) acceptée
- [ ] Piste choisie pour le jeu de données de maîtrise (§ 9.3)

**Validation encadrant (conseillée)**
- [ ] Ce document présenté à mon encadrant EMSI, et ses remarques intégrées
