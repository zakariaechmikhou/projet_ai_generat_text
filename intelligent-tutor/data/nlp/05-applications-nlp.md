---
subject: nlp
chapter: applications-nlp
title: "Applications : classification, NER, RAG"
level: avance
concepts:
  - name: Classification de textes
    description: Sentiment, spam, intention, approches classiques et Transformers
  - name: Reconnaissance d'entités nommées
    description: Extraire personnes, lieux, organisations, dates
  - name: Recherche sémantique
    description: Retrouver des passages par le sens grâce aux embeddings
  - name: Bases de données vectorielles
    description: Stocker et interroger des embeddings efficacement
  - name: Retrieval-Augmented Generation
    description: Pipeline d'ingestion, de recherche et de génération
  - name: Reranking
    description: Réordonner les passages avec un cross-encoder
  - name: Évaluation d'un système RAG
    description: Precision@K, Recall@K, MRR, nDCG et fidélité aux sources
authoring: assiste-ia
reviewed: false
---

# Applications : classification, NER, RAG

## La classification de textes

La **classification de textes** attribue une ou plusieurs catégories à un texte. Exemples : détection de spam, analyse de sentiment (positif, négatif, neutre), classement de tickets de support, **détection de l'intention** d'une question (demande d'explication, demande d'exercice, demande de correction…).

Deux grandes approches :
- **classique** : vectorisation TF-IDF puis classifieur linéaire (régression logistique, SVM). Rapide, efficace avec peu de données, interprétable : c'est le bon **point de départ** ;
- **Transformers** : on affine un modèle pré-entraîné (CamemBERT pour le français, ou un modèle multilingue) en ajoutant une couche de classification. Plus performant sur les textes complexes, mais plus coûteux.

Une alternative sans entraînement consiste à demander directement la classe à un LLM (classification *zero-shot*), au prix d'un coût par requête et d'un contrôle plus difficile.

On évalue avec la **précision**, le **rappel**, le **F1-score** (macro si les classes sont déséquilibrées) et la **matrice de confusion**, qui montre quelles classes sont confondues.

## La reconnaissance d'entités nommées

La **reconnaissance d'entités nommées** (NER, *Named Entity Recognition*) repère dans un texte les **entités** et leur type : personnes (PER), lieux (LOC), organisations (ORG), dates, montants…

« **Sara** a intégré l'**EMSI** à **Casablanca** en **septembre 2024**. »
→ Sara : PER ; EMSI : ORG ; Casablanca : LOC ; septembre 2024 : DATE.

C'est une tâche d'**étiquetage de séquence** : chaque token reçoit une étiquette. On utilise souvent le schéma **BIO** : B- marque le début d'une entité, I- l'intérieur, O un token hors entité (« septembre » : B-DATE, « 2024 » : I-DATE).

```python
import spacy

nlp = spacy.load("fr_core_news_md")
doc = nlp("Sara a intégré l'EMSI à Casablanca en septembre 2024.")
[(ent.text, ent.label_) for ent in doc.ents]
```

La NER sert à l'extraction d'informations, à l'anonymisation de documents, à l'indexation et à l'enrichissement des métadonnées.

## La recherche sémantique

La **recherche par mots-clés** (comme TF-IDF ou BM25) retrouve les documents qui contiennent les **mêmes mots** que la requête. Elle échoue si la question est formulée avec d'autres mots : « Comment un réseau apprend-il ses poids ? » ne contient pas le mot « rétropropagation ».

La **recherche sémantique** compare le **sens** grâce aux **embeddings** :
1. chaque passage de la base est transformé en vecteur par un modèle d'embeddings ;
2. la requête est transformée en vecteur avec le **même** modèle ;
3. on renvoie les passages dont les vecteurs sont les plus proches de celui de la requête (similarité cosinus).

Les deux approches sont complémentaires : la recherche par mots-clés est précise pour les termes exacts (noms propres, codes, fonctions comme `train_test_split`), la recherche sémantique pour les reformulations. La **recherche hybride** combine leurs scores.

## Les bases de données vectorielles

Comparer la requête à des millions de vecteurs un par un serait trop lent. Une **base de données vectorielle** (Qdrant, Milvus, Weaviate, pgvector, ou la bibliothèque FAISS) stocke les embeddings et permet une **recherche des plus proches voisins approximative** (ANN) très rapide, grâce à des index spécialisés comme **HNSW** (graphe de navigation hiérarchique).

Chaque point stocké contient :
- le **vecteur** ;
- un **payload** de métadonnées : texte du passage, document d'origine, matière, chapitre, section…

Les métadonnées permettent de **filtrer** la recherche, par exemple pour ne chercher que dans les passages d'une matière ou d'un chapitre donnés, ce qui améliore la pertinence. La dimension des vecteurs de la collection doit correspondre au modèle d'embeddings utilisé.

## Le Retrieval-Augmented Generation (RAG)

Un LLM seul peut **halluciner**, ne connaît pas les documents privés d'une organisation et ses connaissances s'arrêtent à la date de son entraînement. Le **RAG** (génération augmentée par la recherche, Lewis et al., 2020) combine un système de **recherche** et un **LLM** : on retrouve d'abord les passages pertinents, puis on demande au LLM de répondre **en s'appuyant sur ces passages**.

**Pipeline d'ingestion** (réalisé une fois, puis à chaque mise à jour des documents) :
1. charger les documents ;
2. les nettoyer ;
3. les **découper en chunks** (passages), par exemple par section, avec un léger **chevauchement** pour ne pas couper une idée en deux ;
4. calculer l'**embedding** de chaque chunk ;
5. stocker les vecteurs et les métadonnées dans la base vectorielle.

**Pipeline de requête** :
1. calculer l'embedding de la question ;
2. rechercher les k chunks les plus proches, avec des filtres éventuels ;
3. (optionnel) les **réordonner** avec un reranker ;
4. construire un **prompt** contenant des instructions, les passages numérotés et la question ;
5. le LLM génère une réponse qui **cite ses sources** ;
6. renvoyer la réponse avec les références des passages utilisés.

Le prompt doit demander explicitement de répondre **uniquement** à partir du contexte fourni et de dire quand les documents ne contiennent pas l'information. La **taille des chunks** est un compromis : trop petits, ils manquent de contexte ; trop grands, ils diluent l'information pertinente et consomment de la place dans le prompt.

Le RAG permet de mettre à jour les connaissances du système **sans réentraîner** le modèle : il suffit de réindexer les documents.

## Le reranking

La recherche vectorielle utilise un **bi-encodeur** : la question et les passages sont encodés **séparément**, ce qui est rapide, puisque les vecteurs des passages sont calculés à l'avance, mais moins précis.

Un **reranker** est généralement un **cross-encoder** : il reçoit la question **et** un passage **ensemble** en entrée, et produit directement un score de pertinence. Comme il voit les deux textes en même temps, l'attention peut relier finement les mots de la question à ceux du passage : il est beaucoup plus précis, mais trop lent pour comparer la question à toute la base.

On combine donc les deux en deux étapes :
1. la recherche vectorielle récupère rapidement, par exemple, les **20** meilleurs candidats ;
2. le cross-encoder les **réordonne**, et on garde les **5** meilleurs pour le prompt.

Exemple de modèle de reranking multilingue : `BAAI/bge-reranker-v2-m3`.

## Évaluer un système RAG

On évalue séparément la **recherche** et la **génération**.

**Évaluation de la recherche**, sur un jeu de questions dont on connaît les passages pertinents :

| Métrique | Définition |
|----------|------------|
| **Precision@K** | Proportion de passages pertinents parmi les K premiers résultats |
| **Recall@K** | Proportion des passages pertinents retrouvés dans les K premiers résultats |
| **MRR** (*Mean Reciprocal Rank*) | Moyenne de 1 / rang du premier passage pertinent |
| **nDCG@K** | Tient compte de la position des passages pertinents : un passage pertinent en tête compte plus |

Ces métriques permettent par exemple de **comparer** la recherche vectorielle seule avec la recherche vectorielle suivie d'un reranking, ou deux modèles d'embeddings.

**Évaluation de la génération** :
- **fidélité** (*faithfulness*) : la réponse est-elle entièrement justifiée par les passages fournis, sans information inventée ?
- **pertinence** de la réponse par rapport à la question ;
- **exactitude des citations** : les sources citées existent-elles et contiennent-elles vraiment l'information ?

Ces critères s'évaluent par annotation humaine sur un échantillon, ou à l'aide d'un LLM utilisé comme évaluateur, dont il faut alors vérifier la fiabilité.

## Erreurs fréquentes

- **Utiliser des modèles d'embeddings différents** pour indexer les passages et encoder les questions.
- **Chunks mal découpés** : une définition coupée en deux devient introuvable.
- **Ne pas demander au LLM de s'en tenir au contexte** : il complète avec ses propres connaissances, éventuellement fausses.
- **Ne pas évaluer la recherche séparément** : une mauvaise réponse peut venir de passages mal retrouvés, pas du LLM.
- **Réindexer tous les documents à chaque modification** au lieu de traiter seulement ceux qui ont changé.

## Résumé

- La classification de textes et la NER sont des tâches clés du NLP, réalisables avec TF-IDF et des modèles linéaires ou avec des Transformers.
- La recherche sémantique compare le sens grâce aux embeddings ; les bases vectorielles la rendent rapide et filtrable.
- Le RAG retrouve des passages fiables puis demande au LLM de répondre à partir de ces passages, en citant ses sources.
- Un cross-encoder réordonne les meilleurs candidats pour améliorer la précision.
- On évalue la recherche (Precision@K, Recall@K, MRR, nDCG) et la génération (fidélité, pertinence, citations).
