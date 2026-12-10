---
subject: nlp
chapter: word-embeddings
title: Word embeddings
level: intermediaire
concepts:
  - name: Représentations denses
    description: Vecteurs courts et continus qui capturent le sens
  - name: Hypothèse distributionnelle
    description: Un mot se définit par les mots qui l'entourent
  - name: Word2Vec
    description: Modèles CBOW et Skip-gram
  - name: GloVe et FastText
    description: Co-occurrences globales et sous-mots
  - name: Propriétés des embeddings
    description: Similarité sémantique et analogies vectorielles
  - name: Embeddings contextuels
    description: Un vecteur différent selon le contexte du mot
  - name: Embeddings de phrases
    description: Représenter une phrase ou un document entier
authoring: assiste-ia
reviewed: false
---

# Word embeddings

## Des représentations creuses aux représentations denses

Avec le one-hot ou le sac de mots, chaque mot est une dimension indépendante : les vecteurs sont **immenses**, presque entièrement nuls, et **aucune similarité de sens** n'est capturée (« chat » et « chien » sont aussi éloignés que « chat » et « algèbre »).

Un **word embedding** (plongement de mot) représente chaque mot par un **vecteur dense** de quelques centaines de dimensions (souvent 100 à 300), dont les valeurs sont **apprises** à partir de grands corpus de textes. Dans cet espace, les mots de sens proche ont des vecteurs proches : « chat » est proche de « chien », « Paris » de « Rabat », « rapide » de « véloce ».

| | One-hot / BoW | Embedding |
|---|---|---|
| Dimension | Taille du vocabulaire (dizaines de milliers) | Quelques centaines |
| Valeurs | 0 et 1 (ou comptes), creux | Réels, denses |
| Similarité de sens | Non | Oui |
| Obtenu par | Comptage | Apprentissage |

## L'hypothèse distributionnelle

Les word embeddings reposent sur l'**hypothèse distributionnelle**, formulée par le linguiste John Firth (1957) : « on connaît un mot à la compagnie qu'il fréquente ». Des mots qui apparaissent dans des **contextes similaires** ont tendance à avoir des **sens similaires**.

Par exemple, « café » et « thé » apparaissent dans des phrases comme « je bois un ___ chaud le matin ». Un modèle qui apprend à prédire les mots à partir de leur contexte va donc leur attribuer des vecteurs proches. Aucune annotation humaine n'est nécessaire : le texte brut suffit, ce qui en fait une forme d'apprentissage **auto-supervisé**.

## Word2Vec

**Word2Vec** (Mikolov et al., Google, 2013) apprend des embeddings avec un réseau de neurones peu profond, entraîné sur une tâche de prédiction de mots. Il existe deux variantes :

- **CBOW** (*Continuous Bag of Words*) : prédire un **mot central** à partir des mots de son contexte (« je bois un ___ chaud » → « café »). Rapide, efficace pour les mots fréquents.
- **Skip-gram** : prédire les **mots du contexte** à partir du mot central (« café » → « bois », « chaud »…). Plus lent, mais meilleur pour les mots rares.

La **fenêtre de contexte** définit combien de mots autour du mot central sont pris en compte (par exemple 5 de chaque côté). Pour accélérer l'entraînement, on utilise le **negative sampling** : au lieu de calculer une probabilité sur tout le vocabulaire, le modèle apprend à distinguer les vrais mots de contexte de quelques mots tirés au hasard.

Une fois l'entraînement terminé, on n'utilise pas les prédictions du réseau : on garde seulement la **matrice de poids** de la couche cachée, dont chaque ligne est l'embedding d'un mot.

```python
from gensim.models import Word2Vec

model = Word2Vec(sentences=phrases_tokenisees, vector_size=100, window=5, min_count=2, sg=1)  # sg=1 : Skip-gram
model.wv.most_similar("python")
```

## GloVe et FastText

**GloVe** (*Global Vectors*, Stanford, 2014) construit d'abord une **matrice de co-occurrence** globale (combien de fois chaque paire de mots apparaît ensemble dans le corpus), puis apprend des vecteurs dont le produit scalaire reflète ces statistiques de co-occurrence. Il combine les avantages des méthodes de comptage et des méthodes prédictives.

**FastText** (Facebook, 2016) représente chaque mot comme la somme des embeddings de ses **n-grammes de caractères** (« apprendre » contient « app », « ppr », « pre »…). Avantages :
- il peut produire un vecteur pour un **mot jamais vu** à l'entraînement, à partir de ses morceaux ;
- il gère bien les langues à morphologie riche comme le français (conjugaisons, accords) et les fautes de frappe.

Des embeddings pré-entraînés sur de très grands corpus sont disponibles pour de nombreuses langues, dont le français.

## Propriétés des embeddings

**Similarité sémantique** : la similarité cosinus entre deux vecteurs reflète la proximité de sens des mots.

**Analogies** : certaines relations de sens correspondent à des **directions** dans l'espace vectoriel. L'exemple célèbre :

**vec(roi) − vec(homme) + vec(femme) ≈ vec(reine)**

De même, vec(Paris) − vec(France) + vec(Maroc) ≈ vec(Rabat). Ces régularités montrent que les embeddings capturent des relations de genre, de capitale, de temps verbal, etc.

**Limites** :
- les embeddings reproduisent les **biais** présents dans les textes d'entraînement (stéréotypes de genre ou d'origine, par exemple) ;
- un mot a **un seul vecteur**, quel que soit son sens : c'est le problème de la **polysémie**.

## Les embeddings contextuels

Avec Word2Vec, GloVe ou FastText, l'embedding est **statique** : « avocat » a le même vecteur dans « l'avocat plaide au tribunal » et « je mange un avocat ». Le sens dépendant pourtant du contexte, un seul vecteur mélange les différents sens.

Les **embeddings contextuels**, produits par des modèles comme **ELMo** (2018, à base de LSTM bidirectionnels) puis **BERT** (2018, à base de Transformers), calculent un vecteur **différent pour chaque occurrence** d'un mot, en fonction de toute la phrase. Le vecteur de « avocat » sera alors proche de « juge » dans la première phrase et de « fruit » dans la seconde.

Ces modèles sont **pré-entraînés** sur d'immenses corpus, puis réutilisés pour de nombreuses tâches. Pour le français, on peut citer **CamemBERT** et **FlauBERT**, ainsi que des modèles multilingues.

## Les embeddings de phrases

Pour comparer des **phrases** ou des **documents** entiers (recherche sémantique, regroupement de questions similaires, RAG), on a besoin d'un seul vecteur par texte.

- Une approche simple consiste à **moyenner** les embeddings des mots, mais on perd l'ordre et une partie du sens.
- Les modèles **Sentence-BERT** (bibliothèque *sentence-transformers*) sont des Transformers affinés spécialement pour que des phrases de sens proche aient des vecteurs proches. Ils sont entraînés sur des paires de phrases similaires et différentes (apprentissage **contrastif**).

```python
from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("intfloat/multilingual-e5-base")
q = model.encode("query: Comment fonctionne la rétropropagation ?")
p = model.encode("passage: La rétropropagation calcule les gradients couche par couche.")
util.cos_sim(q, p)
```

Ces embeddings sont au cœur des **systèmes RAG** : les passages de cours et la question de l'étudiant sont transformés en vecteurs, et on retrouve les passages les plus proches de la question par similarité cosinus, même s'ils n'utilisent pas exactement les mêmes mots. On parle de **recherche sémantique**, par opposition à la recherche par mots-clés.

## Erreurs fréquentes

- **Croire qu'un embedding statique distingue les sens d'un mot** : il faut un modèle contextuel.
- **Comparer des embeddings issus de modèles différents** : chaque modèle a son propre espace vectoriel.
- **Oublier les conventions du modèle** : certains modèles, comme E5, attendent des préfixes (« query: », « passage: »).
- **Ignorer les biais** contenus dans les embeddings.
- **Moyenner des embeddings de mots pour de longs documents** et s'attendre à une représentation précise.

## Résumé

- Les word embeddings sont des vecteurs denses appris, où les mots de sens proche sont proches.
- Ils reposent sur l'hypothèse distributionnelle : le sens d'un mot vient de ses contextes.
- Word2Vec (CBOW, Skip-gram), GloVe et FastText produisent des embeddings statiques ; FastText gère les mots inconnus grâce aux sous-mots.
- Les embeddings capturent des similarités et des analogies, mais aussi des biais.
- Les embeddings contextuels (ELMo, BERT) donnent un vecteur différent selon le contexte.
- Les embeddings de phrases (Sentence-BERT) permettent la recherche sémantique utilisée dans les systèmes RAG.
