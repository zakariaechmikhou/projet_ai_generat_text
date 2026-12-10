---
subject: nlp
chapter: representation-texte
title: Représentation du texte (BoW, TF-IDF)
level: intermediaire
concepts:
  - name: Représentation vectorielle du texte
    description: Transformer un document en vecteur de nombres
  - name: Encodage one-hot
    description: Un vecteur binaire par mot du vocabulaire
  - name: Sac de mots
    description: Compter les occurrences des mots d'un document
  - name: N-grammes
    description: Prendre en compte des suites de mots
  - name: TF-IDF
    description: Pondérer les mots par leur fréquence et leur rareté
  - name: Similarité cosinus
    description: Mesurer la proximité entre deux documents
  - name: Classification de textes avec TF-IDF
    description: Pipeline TF-IDF et classifieur linéaire
authoring: assiste-ia
reviewed: false
---

# Représentation du texte (BoW, TF-IDF)

## Pourquoi représenter le texte par des vecteurs ?

Les algorithmes de Machine Learning travaillent sur des **nombres**. Pour classer un texte, le comparer à un autre ou le rechercher, il faut d'abord le transformer en **vecteur numérique**. Cette étape s'appelle la **vectorisation**.

Une bonne représentation doit faire en sorte que des textes au **sens proche** aient des **vecteurs proches**. On distingue :
- les représentations **creuses** (*sparse*), fondées sur le comptage des mots : one-hot, sac de mots, TF-IDF ;
- les représentations **denses**, apprises par des réseaux de neurones : word embeddings et embeddings de phrases (traités dans les chapitres suivants).

## L'encodage one-hot

On construit d'abord un **vocabulaire** : la liste de tous les mots distincts du corpus, chacun associé à un indice. L'**encodage one-hot** représente un mot par un vecteur de la taille du vocabulaire, rempli de 0, avec un seul 1 à l'indice du mot.

Avec le vocabulaire [chat, chien, mange, poisson] :
- « chat » → [1, 0, 0, 0]
- « chien » → [0, 1, 0, 0]

Limites :
- les vecteurs sont **énormes** (un vocabulaire réel compte des dizaines de milliers de mots) et presque entièrement nuls ;
- tous les mots sont **équidistants** : « chat » est aussi éloigné de « chien » que de « mange ». L'encodage ne capture **aucune similarité de sens**.

## Le sac de mots

Le **sac de mots** (*Bag of Words*, BoW) représente un **document** par le nombre d'occurrences de chaque mot du vocabulaire. L'ordre des mots est ignoré : le document est vu comme un « sac » de mots.

| Document | chat | chien | mange | poisson |
|----------|------|-------|-------|---------|
| « le chat mange le poisson » | 1 | 0 | 1 | 1 |
| « le chien mange » | 0 | 1 | 1 | 0 |

```python
from sklearn.feature_extraction.text import CountVectorizer

docs = ["le chat mange le poisson", "le chien mange"]
vec = CountVectorizer()
X = vec.fit_transform(docs)          # matrice creuse (documents × vocabulaire)
vec.get_feature_names_out()
```

Le sac de mots est simple, rapide et souvent efficace pour la classification. Ses limites : il **perd l'ordre** des mots (« le chien mord l'homme » et « l'homme mord le chien » ont la même représentation), il ne capture pas les synonymes, et les mots très fréquents dominent la représentation.

## Les n-grammes

Pour conserver une partie de l'ordre, on peut compter des **n-grammes**, c'est-à-dire des suites de n mots consécutifs :
- **unigrammes** (n = 1) : « machine », « learning » ;
- **bigrammes** (n = 2) : « machine learning », « pas bon » ;
- **trigrammes** (n = 3) : « réseau de neurones ».

Les bigrammes capturent des expressions et des négations (« pas intéressant ») qu'un sac d'unigrammes ne voit pas. En contrepartie, la taille du vocabulaire **augmente fortement**. On combine souvent unigrammes et bigrammes avec `ngram_range=(1, 2)`.

Il existe aussi des **n-grammes de caractères** (par exemple des séquences de 3 à 5 lettres), robustes aux fautes de frappe et aux variations morphologiques.

## TF-IDF

**TF-IDF** (*Term Frequency – Inverse Document Frequency*) améliore le sac de mots en pondérant chaque mot selon son **importance**. Un mot est important pour un document s'il y apparaît **souvent** mais qu'il est **rare** dans l'ensemble du corpus.

- **TF** (fréquence du terme) : nombre d'occurrences du mot t dans le document d, éventuellement normalisé par la longueur du document.
- **IDF** (fréquence inverse de document) : **idf(t) = log(N / df(t))**, où N est le nombre total de documents et df(t) le nombre de documents contenant t.
- **tf-idf(t, d) = tf(t, d) × idf(t)**

Interprétation :
- un mot présent dans **tous** les documents (« le », « de ») a un IDF proche de 0 : son poids devient très faible ;
- un mot **spécifique** (« rétropropagation ») a un IDF élevé : il est fortement pondéré dans les documents qui le contiennent.

TF-IDF réduit donc automatiquement l'influence des mots vides, sans avoir à les supprimer explicitement. Scikit-learn utilise une version lissée de l'IDF et normalise chaque vecteur (norme L2).

```python
from sklearn.feature_extraction.text import TfidfVectorizer

vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
X_train_tfidf = vec.fit_transform(textes_train)   # fit uniquement sur l'entraînement
X_test_tfidf = vec.transform(textes_test)
```

Paramètres utiles : `min_df` (ignorer les mots trop rares), `max_df` (ignorer les mots présents dans trop de documents), `max_features` (limiter la taille du vocabulaire), `sublinear_tf` (utiliser 1 + log(tf) pour atténuer les répétitions).

## La similarité cosinus

Pour comparer deux documents représentés par des vecteurs A et B, on utilise la **similarité cosinus**, le cosinus de l'angle entre les deux vecteurs :

**cos(A, B) = (A · B) / (‖A‖ × ‖B‖)**

- elle vaut **1** si les vecteurs pointent dans la même direction (documents très similaires) ;
- elle vaut **0** si les vecteurs sont orthogonaux (aucun mot en commun pour TF-IDF) ;
- elle ne dépend pas de la **longueur** des documents, seulement de la répartition des mots.

```python
from sklearn.metrics.pairwise import cosine_similarity

cosine_similarity(X_tfidf[0], X_tfidf[1])
```

La similarité cosinus est à la base de la **recherche d'information** : on vectorise la requête de l'utilisateur et on renvoie les documents dont le vecteur est le plus proche. C'est aussi la mesure utilisée pour comparer des embeddings dans un système RAG.

## Classification de textes avec TF-IDF

Une approche classique et très efficace pour classer des textes consiste à combiner **TF-IDF** et un **classifieur linéaire**, comme la régression logistique ou une SVM linéaire. Les vecteurs TF-IDF sont en très grande dimension et creux, situation dans laquelle les modèles linéaires fonctionnent bien.

```python
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

pipe = make_pipeline(
    TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
    LogisticRegression(max_iter=1000, class_weight="balanced"),
)
pipe.fit(questions_train, intentions_train)
print(classification_report(intentions_test, pipe.predict(questions_test)))
```

Cette approche est rapide à entraîner, fonctionne avec peu de données, et ses décisions sont **interprétables** : les coefficients du modèle indiquent quels mots poussent vers chaque classe. Elle constitue un excellent **modèle de référence** avant d'essayer des modèles de Deep Learning plus coûteux.

## Erreurs fréquentes

- **Ajuster le vectoriseur sur toutes les données** (`fit` sur train + test) : fuite de données ; on fait `fit` sur l'entraînement et `transform` sur le test.
- **Croire que TF-IDF comprend les synonymes** : « voiture » et « automobile » n'ont rien en commun.
- **Vocabulaire trop grand avec les n-grammes** : utiliser `min_df` ou `max_features`.
- **Convertir la matrice creuse en matrice dense** sur un gros corpus : saturation de la mémoire.
- **Oublier un mot jamais vu à l'entraînement** : il est simplement ignoré à la prédiction.

## Résumé

- Le texte doit être vectorisé pour être traité par un algorithme.
- Le one-hot représente un mot, le sac de mots compte les mots d'un document en ignorant leur ordre.
- Les n-grammes conservent une partie de l'ordre au prix d'un vocabulaire plus grand.
- TF-IDF pondère les mots fréquents dans un document mais rares dans le corpus.
- La similarité cosinus mesure la proximité entre deux vecteurs.
- TF-IDF associé à une régression logistique ou une SVM est une base solide pour la classification de textes.
