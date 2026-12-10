---
subject: nlp
chapter: transformers
title: Transformers et mécanisme d'attention
level: avance
concepts:
  - name: Mécanisme d'attention
    description: Pondérer les éléments d'une séquence selon leur pertinence
  - name: Self-attention
    description: Requêtes, clés et valeurs, attention par produit scalaire
  - name: Attention multi-têtes
    description: Plusieurs attentions en parallèle
  - name: Architecture du Transformer
    description: Encodeur, décodeur, encodage positionnel, connexions résiduelles
  - name: Familles de modèles
    description: Encodeurs (BERT), décodeurs (GPT), encodeur-décodeur (T5)
  - name: Pré-entraînement et fine-tuning
    description: Apprentissage sur de grands corpus puis adaptation à une tâche
  - name: Grands modèles de langage
    description: LLM, génération de texte et limites
authoring: assiste-ia
reviewed: false
---

# Transformers et mécanisme d'attention

## Les limites des réseaux récurrents

Avant 2017, les meilleurs modèles de traitement du langage étaient des réseaux récurrents (RNN, LSTM). Ils présentaient deux limites importantes :
- ils traitent les mots **un par un**, dans l'ordre : le calcul ne peut pas être parallélisé, ce qui rend l'entraînement lent sur de grands corpus ;
- l'information doit traverser de nombreux pas de temps pour relier deux mots éloignés, ce qui rend les **dépendances longues** difficiles à apprendre.

Le **Transformer**, présenté dans l'article « *Attention Is All You Need* » (Vaswani et al., Google, 2017), supprime complètement la récurrence et repose uniquement sur le **mécanisme d'attention**. Il est à la base de presque tous les modèles de langage actuels : BERT, GPT, Llama, Mistral, Gemma, Qwen…

## Le principe de l'attention

L'**attention** permet à un modèle, pour traiter un élément, de **regarder tous les autres éléments** de la séquence et de leur attribuer un **poids** selon leur pertinence.

Exemple : dans la phrase « L'étudiant a rendu son devoir car **il** était terminé », pour comprendre à quoi renvoie « il », le modèle doit donner beaucoup d'attention à « devoir ». Dans « L'étudiant a rendu son devoir car **il** était pressé », il doit au contraire se concentrer sur « étudiant ».

La représentation d'un mot devient ainsi une **moyenne pondérée** des représentations de tous les mots de la phrase, où les poids dépendent du contexte. C'est ce qui permet aux Transformers de produire des **embeddings contextuels**.

## La self-attention

Dans la **self-attention** (auto-attention), chaque mot de la séquence est mis en relation avec tous les mots de la **même** séquence. À partir de l'embedding de chaque mot, on calcule trois vecteurs grâce à trois matrices de poids apprises :
- une **requête** Q (*query*) : ce que le mot recherche ;
- une **clé** K (*key*) : ce que le mot offre, ce qui permet de le retrouver ;
- une **valeur** V (*value*) : l'information que le mot transmet.

Le score d'attention entre deux mots est le **produit scalaire** entre la requête de l'un et la clé de l'autre. On obtient la formule de l'**attention par produit scalaire mis à l'échelle** :

**Attention(Q, K, V) = softmax(Q Kᵀ / √dₖ) V**

- Q Kᵀ calcule les scores de compatibilité entre tous les couples de mots ;
- la division par √dₖ (dₖ étant la dimension des clés) évite que les scores deviennent trop grands, ce qui saturerait la softmax ;
- la **softmax** transforme les scores en poids positifs dont la somme vaut 1 ;
- on multiplie par V pour obtenir la moyenne pondérée des valeurs.

Tous les mots sont traités **en parallèle** par des multiplications de matrices, ce qui exploite très bien les GPU. En contrepartie, le coût de calcul croît avec le **carré** de la longueur de la séquence, ce qui explique la limite de taille de contexte des modèles.

## L'attention multi-têtes

Une seule attention ne peut capturer qu'un type de relation à la fois. L'**attention multi-têtes** (*multi-head attention*) exécute **plusieurs attentions en parallèle** (par exemple 12 têtes), chacune avec ses propres matrices Q, K et V. Chaque tête peut se spécialiser : l'une sur les relations syntaxiques (sujet-verbe), une autre sur les références (pronoms), une autre sur la proximité.

Les sorties des différentes têtes sont **concaténées** puis projetées par une couche linéaire.

## L'architecture du Transformer

Le Transformer original comprend un **encodeur** et un **décodeur**, chacun formé d'un empilement de blocs identiques.

Un **bloc d'encodeur** contient :
1. une couche d'**attention multi-têtes** ;
2. un **réseau feed-forward** (deux couches denses avec une activation) appliqué à chaque position ;
3. autour de chaque sous-couche, une **connexion résiduelle** et une **normalisation de couche** (*layer normalization*), qui permettent d'empiler de nombreux blocs.

Un **bloc de décodeur** contient en plus :
- une self-attention **masquée** : chaque position ne peut regarder que les positions **précédentes**, pour ne pas « voir » les mots qu'elle doit prédire ;
- une **attention croisée** (*cross-attention*) vers les sorties de l'encodeur.

**L'encodage positionnel** : l'attention ne tient pas compte de l'ordre des mots par elle-même. On ajoute donc à chaque embedding un vecteur qui encode sa **position** dans la séquence (fonctions sinusoïdales dans l'article original, positions apprises ou encodages rotatifs comme RoPE dans les modèles récents).

## Les familles de modèles

| Famille | Architecture | Pré-entraînement | Exemples | Usages |
|---------|--------------|------------------|----------|--------|
| **Encodeurs** | Encodeur seul, attention bidirectionnelle | Prédire des mots masqués | BERT, RoBERTa, CamemBERT | Classification, extraction d'entités, embeddings |
| **Décodeurs** | Décodeur seul, attention masquée | Prédire le mot suivant | GPT, Llama, Mistral, Gemma, Qwen | Génération de texte, chatbots, LLM |
| **Encodeur-décodeur** | Les deux | Reconstruire du texte corrompu | T5, BART | Traduction, résumé |

**BERT** (2018) est pré-entraîné à retrouver des mots **masqués** dans une phrase (*Masked Language Modeling*) : il voit le contexte à gauche et à droite du mot. Il excelle dans la **compréhension** du texte.

Les modèles **GPT** sont pré-entraînés à prédire le **mot suivant** (modélisation **causale** du langage). Ils génèrent du texte token par token : à chaque étape, le modèle calcule une probabilité pour chaque token du vocabulaire, en choisit un, l'ajoute au texte et recommence.

## Pré-entraînement et fine-tuning

Les Transformers s'utilisent selon le paradigme **pré-entraînement puis adaptation** :

1. **Pré-entraînement** : le modèle apprend sur d'**immenses corpus** de textes non annotés, par une tâche auto-supervisée (mots masqués ou mot suivant). Il acquiert des connaissances générales sur la langue et sur le monde. Cette étape coûte extrêmement cher en calcul et n'est réalisée que par de grandes organisations.
2. **Adaptation** à une tâche précise :
   - **fine-tuning** complet : on continue l'entraînement de tous les poids sur un jeu de données annoté plus petit ;
   - **fine-tuning efficace** (PEFT), comme **LoRA** : on gèle les poids d'origine et on n'entraîne que de petites matrices supplémentaires, ce qui demande beaucoup moins de mémoire ;
   - **utilisation directe sans entraînement**, par des instructions (*prompting*), éventuellement avec quelques exemples dans le prompt (*few-shot*).

Il faut bien distinguer l'**entraînement** (ajuster les poids) et l'**inférence** (utiliser le modèle pour prédire, sans modifier ses poids). Utiliser un modèle pré-entraîné par une API, c'est faire de l'inférence : on n'a pas entraîné le modèle.

## Les grands modèles de langage

Les **grands modèles de langage** (LLM, *Large Language Models*) sont des Transformers décodeurs comptant des milliards de paramètres, pré-entraînés sur des milliers de milliards de tokens. Après le pré-entraînement, ils sont généralement **ajustés aux instructions** (*instruction tuning*) puis alignés sur les préférences humaines (par exemple par RLHF), pour suivre des consignes et dialoguer.

Ils savent répondre à des questions, résumer, traduire, générer du code ou des exercices. Le comportement de la génération se règle par des paramètres comme la **température** (une température basse donne des réponses plus déterministes, une température élevée des réponses plus variées).

**Limites importantes** :
- **hallucinations** : un LLM peut produire avec assurance des informations fausses ou inventer des sources, car il génère le texte le plus plausible, pas le plus vrai ;
- **connaissances figées** à la date de fin de son entraînement ;
- **taille de contexte limitée** ;
- **coût** de calcul et dépendance à un fournisseur.

Le **RAG** (*Retrieval-Augmented Generation*) réduit les hallucinations en fournissant au LLM des passages de documents fiables avec la question : le modèle doit s'appuyer sur ces sources et peut les citer.

## Erreurs fréquentes

- **Confondre attention et self-attention** : la self-attention relie les éléments d'une même séquence.
- **Oublier l'encodage positionnel** : sans lui, l'ordre des mots est perdu.
- **Utiliser BERT pour générer du texte** : c'est un encodeur, fait pour la compréhension.
- **Dire qu'on a entraîné un modèle** quand on l'utilise seulement en inférence via une API.
- **Faire confiance aveuglément aux réponses d'un LLM** : vérifier les faits et les sources.

## Résumé

- Le Transformer remplace la récurrence par l'attention et traite toute la séquence en parallèle.
- La self-attention calcule softmax(QKᵀ/√dₖ)V à partir de requêtes, clés et valeurs.
- L'attention multi-têtes capture plusieurs types de relations ; l'encodage positionnel apporte l'ordre.
- BERT (encodeur) sert à la compréhension, GPT et les LLM (décodeurs) à la génération, T5 (encodeur-décodeur) à la traduction et au résumé.
- Les modèles sont pré-entraînés sur d'immenses corpus puis adaptés par fine-tuning, LoRA ou prompting.
- Les LLM peuvent halluciner ; le RAG les ancre dans des documents fiables.
