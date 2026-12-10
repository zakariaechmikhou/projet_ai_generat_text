---
subject: intelligence-artificielle
chapter: agents
title: Agents intelligents
level: intermediaire
concepts:
  - name: Agent et environnement
    description: Capteurs, actionneurs, perceptions et actions
  - name: Rationalité et cadre PEAS
    description: Mesure de performance, environnement, actionneurs, capteurs
  - name: Propriétés des environnements
    description: Observable, déterministe, épisodique, statique, discret, multi-agent
  - name: Architectures d'agents
    description: Réflexe simple, à modèle, à but, à utilité, apprenant
  - name: Apprentissage par renforcement
    description: Récompense, politique, Q-learning, exploration et exploitation
  - name: Agents basés sur les LLM
    description: Modèles de langage qui planifient et utilisent des outils
authoring: assiste-ia
reviewed: false
---

# Agents intelligents

## Agent et environnement

Un **agent** est une entité qui **perçoit** son environnement à l'aide de **capteurs** et **agit** sur cet environnement à l'aide d'**actionneurs**.

- Un robot aspirateur perçoit avec des capteurs de contact et de poussière, et agit avec ses roues et son aspirateur.
- Un agent logiciel perçoit des fichiers, des messages ou des requêtes, et agit en affichant des résultats ou en envoyant des données.
- Un tuteur intelligent perçoit les questions et les réponses de l'étudiant, et agit en expliquant, en proposant des exercices et en corrigeant.

Ce que l'agent perçoit à un instant donné s'appelle une **perception** ; l'historique complet de ses perceptions est sa **séquence de perceptions**. Le comportement d'un agent est décrit par sa **fonction d'agent**, qui associe une action à chaque séquence de perceptions ; le **programme d'agent** est son implémentation concrète.

## Rationalité et cadre PEAS

Un **agent rationnel** choisit, pour chaque séquence de perceptions, l'action qui **maximise l'espérance de sa mesure de performance**, compte tenu de ses perceptions et de ses connaissances.

La rationalité n'est pas l'omniscience : un agent rationnel peut se tromper s'il lui manque de l'information. Elle n'est pas non plus la perfection : elle vise la meilleure décision **attendue**, pas le meilleur résultat réel. Un agent rationnel doit aussi **collecter de l'information** quand c'est utile et **apprendre** de son expérience.

Pour spécifier un agent, on utilise le cadre **PEAS** :

| Élément | Signification | Exemple : tuteur intelligent |
|---------|---------------|------------------------------|
| **P**erformance | Critères de réussite | Progression des notes, maîtrise des notions, exactitude des réponses |
| **E**nvironnement | Monde dans lequel l'agent agit | Étudiants, cours, exercices, plateforme web |
| **A**ctionneurs | Moyens d'agir | Afficher explications, exercices, corrections, recommandations |
| **S**enseurs (capteurs) | Moyens de percevoir | Questions saisies, réponses aux exercices, temps passé |

Le choix de la mesure de performance est délicat : un tuteur évalué uniquement sur la satisfaction immédiate pourrait donner les réponses directement, au détriment de l'apprentissage réel.

## Propriétés des environnements

La difficulté de conception d'un agent dépend des caractéristiques de son environnement :

| Propriété | Opposition | Exemple |
|-----------|-----------|---------|
| **Observabilité** | Totalement / partiellement observable | Les échecs sont totalement observables ; le poker ne l'est que partiellement (cartes cachées) |
| **Déterminisme** | Déterministe / stochastique | Le taquin est déterministe ; la conduite automobile est stochastique |
| **Épisodicité** | Épisodique / séquentiel | Classer des images une par une est épisodique ; une partie d'échecs est séquentielle (chaque coup influence la suite) |
| **Dynamisme** | Statique / dynamique | Un mot croisé est statique ; la circulation change pendant que l'agent réfléchit |
| **Discrétion** | Discret / continu | Les échecs ont un nombre fini d'états ; la conduite manipule des vitesses continues |
| **Nombre d'agents** | Mono-agent / multi-agent | Résoudre un sudoku est mono-agent ; un jeu ou un marché est multi-agent (coopératif ou compétitif) |

Le cas le plus difficile est un environnement partiellement observable, stochastique, séquentiel, dynamique, continu et multi-agent, comme la conduite autonome.

## Les architectures d'agents

On distingue plusieurs types d'agents, du plus simple au plus élaboré :

1. **Agent réflexe simple** : il réagit uniquement à la **perception actuelle**, avec des règles condition-action (« si sale, alors aspirer »). Simple et rapide, mais il échoue dès que l'environnement n'est pas totalement observable.
2. **Agent réflexe fondé sur un modèle** : il maintient un **état interne** qui représente la partie du monde qu'il ne perçoit pas directement, mis à jour grâce à un modèle de l'évolution du monde.
3. **Agent fondé sur des buts** : il connaît un **but** à atteindre et choisit ses actions en anticipant leurs conséquences, par **recherche** ou **planification**.
4. **Agent fondé sur l'utilité** : il compare les états possibles grâce à une **fonction d'utilité** qui mesure leur désirabilité. Il peut arbitrer entre des buts contradictoires ou incertains (arriver vite mais en sécurité).
5. **Agent apprenant** : il **améliore** ses performances avec l'expérience. Il comporte un élément de performance (qui choisit les actions), un **critique** (qui évalue les résultats), un élément d'apprentissage (qui modifie le comportement) et un générateur de problèmes (qui suggère des actions exploratoires).

## L'apprentissage par renforcement

L'**apprentissage par renforcement** permet à un agent d'apprendre à agir par **essais et erreurs**. À chaque étape :
1. l'agent observe l'**état** s de l'environnement ;
2. il choisit une **action** a ;
3. l'environnement passe dans un nouvel état et renvoie une **récompense** r (positive ou négative).

L'objectif de l'agent est d'apprendre une **politique** π (une règle qui associe une action à chaque état) qui maximise la **récompense cumulée** à long terme. Les récompenses futures sont souvent pondérées par un **facteur d'actualisation** γ compris entre 0 et 1 : une récompense immédiate vaut plus qu'une récompense lointaine.

Le cadre mathématique est le **processus de décision markovien** (MDP) : états, actions, probabilités de transition et récompenses.

**Le Q-learning** apprend une fonction Q(s, a) qui estime la récompense cumulée attendue en faisant l'action a dans l'état s, puis en agissant au mieux. Après chaque expérience, il met à jour :

**Q(s, a) ← Q(s, a) + α [r + γ · max Q(s', a') − Q(s, a)]**

où α est le taux d'apprentissage et s' le nouvel état.

**Le dilemme exploration / exploitation** : l'agent doit **exploiter** ce qu'il sait déjà (choisir l'action qui semble la meilleure) tout en **explorant** de nouvelles actions qui pourraient être meilleures. La stratégie **ε-greedy** choisit une action aléatoire avec une probabilité ε, et la meilleure action connue sinon.

Le **Deep Reinforcement Learning** remplace la table Q par un réseau de neurones (DQN). Il a permis des résultats marquants comme AlphaGo ou des agents qui jouent à des jeux vidéo à partir des pixels de l'écran. L'apprentissage par renforcement sert aussi à aligner les grands modèles de langage sur les préférences humaines (RLHF).

## Les agents basés sur les LLM

Depuis l'essor des grands modèles de langage, on construit des **agents** dont le « cerveau » est un **LLM** :
- le LLM **planifie** : il décompose une tâche complexe en étapes ;
- il **utilise des outils** : moteur de recherche, base de données, calculatrice, exécution de code, API ;
- il **observe** le résultat de chaque action et décide de l'étape suivante, en boucle, jusqu'à atteindre l'objectif ;
- il peut disposer d'une **mémoire** (historique de la conversation, documents retrouvés par RAG).

Ces agents reprennent les notions classiques (perception, action, but, environnement) avec un modèle de langage comme moteur de décision. Ils posent des questions importantes de **fiabilité** (le LLM peut se tromper ou halluciner), de **sécurité** (limiter les actions autorisées) et de **contrôle humain** sur les actions sensibles.

## Erreurs fréquentes

- **Confondre rationalité et omniscience** : un agent rationnel décide au mieux avec l'information disponible.
- **Choisir une mauvaise mesure de performance** : l'agent optimise ce qu'on mesure, pas ce qu'on souhaite.
- **Utiliser un agent réflexe simple dans un environnement partiellement observable**.
- **Négliger l'exploration** en apprentissage par renforcement : l'agent reste bloqué sur une stratégie sous-optimale.
- **Donner trop d'autonomie à un agent LLM** sans contrôle sur ses actions.

## Résumé

- Un agent perçoit son environnement par des capteurs et agit par des actionneurs.
- Un agent rationnel maximise l'espérance de sa mesure de performance ; le cadre PEAS spécifie un agent.
- Les environnements diffèrent par leur observabilité, leur déterminisme, leur caractère séquentiel, dynamique, continu et multi-agent.
- Les architectures vont de l'agent réflexe simple à l'agent apprenant, en passant par les agents à modèle, à but et à utilité.
- L'apprentissage par renforcement apprend une politique qui maximise la récompense cumulée, par exemple avec le Q-learning.
- Les agents basés sur les LLM planifient et utilisent des outils, ce qui demande des garde-fous.
