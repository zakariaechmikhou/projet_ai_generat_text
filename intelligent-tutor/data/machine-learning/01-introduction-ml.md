---
subject: machine-learning
chapter: introduction-ml
title: Introduction au Machine Learning
level: debutant
concepts:
  - name: Définition du Machine Learning
    description: Apprendre à partir de données plutôt que programmer des règles
  - name: Types d'apprentissage
    description: Supervisé, non supervisé, par renforcement
  - name: Données, features et labels
    description: Exemples, variables explicatives et variable cible
  - name: Jeux d'entraînement, de validation et de test
    description: Séparer les données pour évaluer honnêtement un modèle
  - name: Surapprentissage et sous-apprentissage
    description: Overfitting, underfitting et généralisation
  - name: Pipeline d'un projet de Machine Learning
    description: Étapes de la collecte des données au déploiement
authoring: assiste-ia
reviewed: false
---

# Introduction au Machine Learning

## Qu'est-ce que le Machine Learning ?

Le **Machine Learning** (apprentissage automatique) est une branche de l'intelligence artificielle dans laquelle un programme **apprend à partir de données** au lieu d'être explicitement programmé avec des règles.

Dans la programmation classique, le développeur écrit les règles : *données + règles → résultats*. En Machine Learning, on fournit des données et les résultats attendus, et l'algorithme déduit lui-même les règles : *données + résultats → modèle*. Ce modèle peut ensuite faire des prédictions sur de nouvelles données.

Une définition classique, due à Tom Mitchell (1997) : un programme apprend d'une expérience E pour une tâche T, mesurée par une performance P, si sa performance sur T, mesurée par P, s'améliore avec l'expérience E. Exemple : pour un filtre anti-spam, T est « classer les emails », E est « un ensemble d'emails étiquetés spam ou non », P est « le pourcentage d'emails bien classés ».

Le Machine Learning est utile quand les règles sont trop complexes à écrire à la main (reconnaître un visage), quand elles changent souvent (détection de fraude) ou quand on veut découvrir des structures cachées dans les données.

## Les types d'apprentissage

**Apprentissage supervisé** : les données d'entraînement contiennent la **réponse attendue** (le *label*). Le modèle apprend la relation entre les entrées et la sortie.
- **Régression** : la sortie est une valeur numérique continue (prédire le prix d'un appartement).
- **Classification** : la sortie est une catégorie (prédire si un email est un spam).

**Apprentissage non supervisé** : les données n'ont **pas de label**. Le modèle cherche des structures par lui-même.
- **Clustering** : regrouper des éléments similaires (segmenter des clients).
- **Réduction de dimension** : résumer des données à nombreuses variables (ACP).

**Apprentissage par renforcement** : un **agent** agit dans un **environnement** et reçoit des **récompenses** ou des pénalités. Il apprend une stratégie qui maximise la récompense cumulée (jeux, robotique).

On parle aussi d'apprentissage **semi-supervisé** (peu de données étiquetées et beaucoup de données non étiquetées) et **auto-supervisé** (le label est construit à partir des données elles-mêmes, comme prédire le mot suivant d'un texte, ce qui est à la base des grands modèles de langage).

## Données, features et labels

Un jeu de données est souvent représenté sous forme de tableau :
- chaque **ligne** est un **exemple** (ou observation, échantillon) ;
- chaque **colonne** est une **feature** (variable explicative, caractéristique) ;
- la **cible** (*target* ou *label*) est la variable à prédire en apprentissage supervisé.

| surface (m²) | nb_pièces | quartier | prix (cible) |
|--------------|-----------|----------|--------------|
| 80 | 3 | centre | 1 200 000 |
| 55 | 2 | périphérie | 650 000 |

Par convention, on note **X** la matrice des features (n exemples × p features) et **y** le vecteur des cibles.

Les features peuvent être **numériques** (surface) ou **catégorielles** (quartier). Les algorithmes travaillant sur des nombres, les variables catégorielles doivent être encodées, par exemple avec un **encodage one-hot** (une colonne binaire par catégorie).

La qualité des données est déterminante : des données bruitées, incomplètes ou biaisées produisent un mauvais modèle (« *garbage in, garbage out* »).

## Jeux d'entraînement, de validation et de test

Pour savoir si un modèle **généralise** (fonctionne sur des données qu'il n'a jamais vues), on sépare les données :

- **Jeu d'entraînement** (*train*, souvent 60 à 80 %) : sert à ajuster les paramètres du modèle.
- **Jeu de validation** : sert à comparer des modèles et à choisir les **hyperparamètres** (réglages fixés avant l'entraînement, comme la profondeur d'un arbre).
- **Jeu de test** (souvent 10 à 20 %) : sert **uniquement à la fin**, pour estimer la performance réelle. Il ne doit jamais influencer les choix.

```python
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y   # stratify : garde les proportions des classes
)
```

Utiliser le jeu de test pendant la mise au point provoque une **fuite de données** (*data leakage*) : la performance mesurée devient trop optimiste. Une autre forme de fuite consiste à calculer une normalisation sur toutes les données avant la séparation ; il faut l'ajuster sur le jeu d'entraînement seulement.

## Surapprentissage et sous-apprentissage

- Le **sous-apprentissage** (*underfitting*) se produit quand le modèle est **trop simple** pour capturer la relation : il est mauvais sur l'entraînement comme sur le test.
- Le **surapprentissage** (*overfitting*) se produit quand le modèle est **trop complexe** : il apprend par cœur les données d'entraînement, y compris leur bruit. Il est excellent sur l'entraînement mais mauvais sur le test.

| Situation | Erreur d'entraînement | Erreur de test |
|-----------|----------------------|----------------|
| Sous-apprentissage | Élevée | Élevée |
| Bon modèle | Faible | Faible |
| Surapprentissage | Très faible | Élevée |

Ce phénomène est lié au **compromis biais-variance** : un modèle simple a un **biais** élevé (hypothèses trop fortes), un modèle complexe a une **variance** élevée (très sensible aux données d'entraînement).

Solutions contre le surapprentissage : ajouter des données, simplifier le modèle, utiliser la **régularisation**, la **validation croisée**, ou arrêter l'entraînement plus tôt. Contre le sous-apprentissage : un modèle plus complexe, de meilleures features, moins de régularisation.

## Le pipeline d'un projet de Machine Learning

Un projet de Machine Learning suit généralement ces étapes :

1. **Définir le problème** : quelle tâche, quelle métrique de succès, quelles contraintes.
2. **Collecter les données**.
3. **Explorer les données** (EDA) : statistiques, visualisations, valeurs manquantes, déséquilibre des classes.
4. **Préparer les données** : nettoyage, traitement des valeurs manquantes, encodage, normalisation, création de features.
5. **Séparer** en jeux d'entraînement, de validation et de test.
6. **Entraîner** plusieurs modèles, en commençant par un modèle de référence simple (*baseline*).
7. **Évaluer et ajuster** les hyperparamètres sur la validation.
8. **Évaluer une seule fois sur le jeu de test**.
9. **Déployer** le modèle et **surveiller** ses performances dans le temps.

Avec scikit-learn, l'interface est commune à tous les modèles :

```python
from sklearn.linear_model import LogisticRegression

model = LogisticRegression()
model.fit(X_train, y_train)          # entraînement
y_pred = model.predict(X_test)       # prédiction
score = model.score(X_test, y_test)  # performance
```

## Erreurs fréquentes

- **Évaluer le modèle sur les données d'entraînement** : la performance paraît excellente mais ne dit rien de la généralisation.
- **Fuite de données** : utiliser le jeu de test pour faire des choix, ou normaliser avant de séparer.
- **Oublier un modèle de référence** : un modèle à 95 % de précision n'est pas bon si 95 % des exemples appartiennent à la même classe.
- **Négliger la préparation des données** : c'est souvent l'étape qui a le plus d'impact.
- **Confondre paramètres et hyperparamètres** : les paramètres sont appris (`fit`), les hyperparamètres sont choisis par le data scientist.

## Résumé

- Le Machine Learning apprend des règles à partir de données au lieu de les programmer.
- Supervisé (régression, classification), non supervisé (clustering, réduction de dimension), par renforcement.
- X désigne les features, y la cible.
- On sépare les données en entraînement, validation et test ; le test ne sert qu'à la fin.
- Le but est la généralisation : éviter le sous-apprentissage et le surapprentissage.
