---
subject: intelligence-artificielle
chapter: introduction-ia
title: Introduction à l'IA
level: debutant
concepts:
  - name: Définitions de l'intelligence artificielle
    description: Agir et penser comme un humain ou de manière rationnelle
  - name: Histoire de l'IA
    description: Grandes périodes, hivers de l'IA et essor récent
  - name: IA symbolique et IA connexionniste
    description: Règles et logique contre apprentissage à partir de données
  - name: IA faible et IA forte
    description: IA spécialisée, IA générale et leurs différences
  - name: Domaines de l'IA
    description: Vision, langage, robotique, planification, systèmes de recommandation
  - name: Test de Turing
    description: Critère proposé pour évaluer l'intelligence d'une machine
authoring: assiste-ia
reviewed: false
---

# Introduction à l'IA

## Qu'est-ce que l'intelligence artificielle ?

L'**intelligence artificielle** (IA) est le domaine de l'informatique qui cherche à concevoir des systèmes capables de réaliser des tâches qui demandent habituellement de l'intelligence humaine : comprendre le langage, reconnaître des images, raisonner, planifier, apprendre, prendre des décisions.

Le terme a été proposé en **1956** lors de la conférence de **Dartmouth**, organisée notamment par John McCarthy et Marvin Minsky.

Dans leur ouvrage de référence, Stuart Russell et Peter Norvig classent les définitions de l'IA selon deux axes :

| | Comme un humain | Rationnellement |
|---|---|---|
| **Penser** | Modéliser les processus cognitifs humains | Raisonner selon les lois de la logique |
| **Agir** | Se comporter comme un humain (test de Turing) | **Agir de façon à atteindre au mieux ses objectifs** |

L'approche dominante aujourd'hui est celle de l'**agent rationnel** : un système qui perçoit son environnement et agit de manière à maximiser ses chances d'atteindre ses objectifs, compte tenu de ce qu'il sait.

## Le test de Turing

En **1950**, dans l'article « *Computing Machinery and Intelligence* », Alan Turing propose de remplacer la question « les machines peuvent-elles penser ? » par un test pratique, le **jeu de l'imitation** : un évaluateur humain dialogue par écrit avec un humain et une machine sans savoir qui est qui. Si l'évaluateur ne parvient pas à distinguer la machine de l'humain de façon fiable, on considère que la machine a réussi le test.

Le test de Turing a eu une grande influence, mais il est critiqué :
- il mesure la capacité à **imiter** un humain, pas l'intelligence elle-même ;
- une machine peut tromper un évaluateur par des astuces sans rien comprendre ;
- l'argument de la **chambre chinoise** de John Searle (1980) soutient qu'un système peut manipuler des symboles correctement sans en comprendre le sens.

Les grands modèles de langage actuels produisent des dialogues souvent difficiles à distinguer de ceux d'un humain, ce qui relance le débat sur ce que « comprendre » signifie.

## Histoire de l'IA

- **Années 1940-1950 : les fondations.** Modèle du neurone formel de McCulloch et Pitts (1943), article de Turing (1950), conférence de Dartmouth (1956).
- **1956-1974 : l'optimisme.** Premiers programmes de démonstration de théorèmes, de jeu de dames, de dialogue (ELIZA, 1966) ; le perceptron de Rosenblatt (1958).
- **1974-1980 : premier hiver de l'IA.** Les promesses ne sont pas tenues, les limites du perceptron sont démontrées (1969), les financements diminuent.
- **Années 1980 : les systèmes experts.** Des programmes à base de règles capturent la connaissance d'experts (diagnostic médical, configuration informatique). La rétropropagation est popularisée (1986).
- **Fin des années 1980-1990 : second hiver.** Les systèmes experts s'avèrent coûteux à maintenir et fragiles.
- **Années 1990-2000 : l'essor des méthodes statistiques et du Machine Learning.** Deep Blue bat le champion du monde d'échecs Garry Kasparov (1997) ; SVM, forêts aléatoires.
- **Depuis 2012 : la révolution du Deep Learning.** AlexNet remporte ImageNet (2012), AlphaGo bat Lee Sedol au jeu de go (2016), le Transformer est proposé (2017).
- **Depuis 2020 : l'IA générative.** Les grands modèles de langage et les modèles de génération d'images se diffusent largement auprès du public.

## IA symbolique et IA connexionniste

L'histoire de l'IA est marquée par deux grandes approches :

**L'IA symbolique** (ou « IA classique ») représente explicitement les connaissances sous forme de **symboles**, de **règles** et de **logique**, et raisonne dessus. Exemples : systèmes experts, moteurs d'inférence, planification, résolution de problèmes par recherche.
- Avantages : raisonnement **explicable**, connaissances contrôlables, peu de données nécessaires.
- Limites : il faut écrire les règles à la main, ce qui est long et difficile pour des tâches perceptives (reconnaître un visage) ; les systèmes sont fragiles face aux situations imprévues.

**L'IA connexionniste** (ou statistique) apprend à partir de **données**, notamment avec des réseaux de neurones. Exemples : reconnaissance d'images, traduction automatique, LLM.
- Avantages : excellente sur les tâches perceptives et le langage, s'améliore avec plus de données.
- Limites : besoin de grandes quantités de données et de calcul, décisions difficiles à **expliquer** (« boîte noire »), risque de biais.

Des approches **neuro-symboliques** cherchent à combiner les deux. Les systèmes RAG en sont une illustration simple : un modèle neuronal s'appuie sur une base de connaissances explicite.

## IA faible et IA forte

- L'**IA faible** (ou étroite, spécialisée) est conçue pour une **tâche précise** : jouer aux échecs, recommander des films, reconnaître la parole, traduire. Toutes les IA existantes aujourd'hui relèvent de cette catégorie, même lorsqu'elles sont très performantes et polyvalentes, comme les grands modèles de langage.
- L'**IA forte** ou **IA générale** (AGI, *Artificial General Intelligence*) désigne une IA hypothétique capable de comprendre, d'apprendre et de raisonner dans **n'importe quel domaine**, au moins au niveau d'un humain, et de transférer ses connaissances d'un domaine à l'autre.

La possibilité, les délais et les conséquences d'une IA générale font l'objet de débats importants entre chercheurs. Il faut distinguer les capacités réelles et mesurées des systèmes actuels des spéculations.

## Les domaines de l'IA

| Domaine | Exemples d'applications |
|---------|-------------------------|
| **Vision par ordinateur** | Reconnaissance faciale, imagerie médicale, véhicules autonomes |
| **Traitement du langage naturel** | Traduction, chatbots, résumé, recherche d'information |
| **Reconnaissance de la parole** | Assistants vocaux, sous-titrage automatique |
| **Robotique** | Robots industriels, drones, robots chirurgicaux |
| **Planification et optimisation** | Logistique, emplois du temps, itinéraires |
| **Systèmes de recommandation** | Suggestions de produits, de vidéos, d'exercices |
| **Jeux** | Échecs, go, jeux vidéo |
| **IA générative** | Génération de textes, d'images, de code, de musique |

En éducation, l'IA permet notamment les **tuteurs intelligents** : des systèmes qui expliquent, posent des exercices, corrigent et adaptent leur accompagnement au niveau de chaque apprenant.

## Erreurs fréquentes

- **Confondre IA, Machine Learning et Deep Learning** : le Deep Learning est une partie du Machine Learning, qui est lui-même une partie de l'IA. Un système expert à base de règles est de l'IA sans être du Machine Learning.
- **Croire que les IA actuelles sont des IA générales**.
- **Penser que réussir une conversation prouve une compréhension**.
- **Croire que l'IA est récente** : le domaine existe depuis 1956.
- **Attribuer des intentions ou des émotions** à un système qui n'en a pas.

## Résumé

- L'IA conçoit des systèmes capables de tâches qui demandent de l'intelligence ; l'approche dominante est celle de l'agent rationnel.
- Le test de Turing (1950) évalue la capacité d'imitation, mais ne mesure pas la compréhension.
- L'histoire de l'IA alterne périodes d'optimisme et « hivers », jusqu'à l'essor du Deep Learning après 2012 et de l'IA générative après 2020.
- L'IA symbolique raisonne sur des règles explicites, l'IA connexionniste apprend à partir de données.
- Toutes les IA actuelles sont des IA faibles (spécialisées) ; l'IA générale reste hypothétique.
