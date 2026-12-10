---
subject: machine-learning
chapter: evaluation-modeles
title: Évaluation et validation des modèles
level: intermediaire
concepts:
  - name: Matrice de confusion
    description: Vrais et faux positifs, vrais et faux négatifs
  - name: Exactitude, précision, rappel et F1-score
    description: Métriques de classification et leur interprétation
  - name: Courbe ROC et AUC
    description: Performance selon le seuil de décision
  - name: Validation croisée
    description: k-fold et validation croisée stratifiée
  - name: Optimisation des hyperparamètres
    description: Grid search et random search
  - name: Préparation des données sans fuite
    description: Normalisation, pipelines et data leakage
authoring: assiste-ia
reviewed: false
---

# Évaluation et validation des modèles

## Pourquoi évaluer rigoureusement ?

Un modèle n'a de valeur que s'il **généralise**, c'est-à-dire s'il fonctionne sur des données qu'il n'a jamais vues. L'évaluation doit donc toujours se faire sur des données **non utilisées pour l'entraînement**, avec des **métriques adaptées** au problème et au coût des erreurs.

Le choix de la métrique dépend du contexte. Pour un test de dépistage médical, rater un malade (faux négatif) est grave : on privilégie le **rappel**. Pour un filtre anti-spam, envoyer un email important dans les spams (faux positif) est gênant : on privilégie la **précision**.

## La matrice de confusion

En classification binaire, la **matrice de confusion** croise les classes réelles et les classes prédites :

| | Prédit positif | Prédit négatif |
|---|---|---|
| **Réellement positif** | Vrai positif (VP / TP) | Faux négatif (FN) |
| **Réellement négatif** | Faux positif (FP) | Vrai négatif (VN / TN) |

- **Vrai positif** : un positif correctement détecté.
- **Faux positif** (erreur de type I) : un négatif prédit à tort positif (fausse alarme).
- **Faux négatif** (erreur de type II) : un positif raté.
- **Vrai négatif** : un négatif correctement reconnu.

En multiclasse, la matrice a une ligne et une colonne par classe ; les valeurs hors de la diagonale montrent quelles classes sont confondues entre elles.

```python
from sklearn.metrics import confusion_matrix, ConfusionMatrixDisplay

cm = confusion_matrix(y_test, y_pred)
ConfusionMatrixDisplay(cm).plot()
```

## Exactitude, précision, rappel et F1-score

| Métrique | Formule | Question à laquelle elle répond |
|----------|---------|----------------------------------|
| **Exactitude** (*accuracy*) | (VP + VN) / total | Quelle proportion de prédictions est correcte ? |
| **Précision** (*precision*) | VP / (VP + FP) | Parmi les exemples prédits positifs, combien le sont vraiment ? |
| **Rappel** (*recall*, sensibilité) | VP / (VP + FN) | Parmi les vrais positifs, combien ont été détectés ? |
| **F1-score** | 2 × (précision × rappel) / (précision + rappel) | Compromis entre précision et rappel |

- L'**exactitude** est trompeuse quand les classes sont déséquilibrées.
- Il existe un **compromis** entre précision et rappel : abaisser le seuil de décision augmente le rappel mais diminue la précision, et inversement.
- Le **F1-score** est la moyenne harmonique de la précision et du rappel : il n'est élevé que si les deux le sont.

En multiclasse, on agrège les scores par classe :
- **macro** : moyenne simple des scores de chaque classe (chaque classe compte autant) ;
- **weighted** : moyenne pondérée par le nombre d'exemples de chaque classe ;
- **micro** : calcul global sur tous les exemples.

```python
from sklearn.metrics import classification_report

print(classification_report(y_test, y_pred))   # précision, rappel, F1 par classe
```

## Courbe ROC et AUC

La plupart des classifieurs produisent un **score** ou une probabilité. En faisant varier le seuil de décision de 0 à 1, on obtient différents compromis.

La **courbe ROC** trace le **taux de vrais positifs** (le rappel) en fonction du **taux de faux positifs** (FP / (FP + VN)) pour tous les seuils possibles.

L'**AUC** (*Area Under the Curve*) est l'aire sous cette courbe :
- **AUC = 1** : classifieur parfait ;
- **AUC = 0,5** : classifieur équivalent au hasard (la diagonale) ;
- l'AUC s'interprète comme la probabilité qu'un exemple positif tiré au hasard reçoive un score plus élevé qu'un exemple négatif tiré au hasard.

L'AUC est **indépendante du seuil** choisi. Sur des données très déséquilibrées, la **courbe précision-rappel** est souvent plus informative que la courbe ROC.

```python
from sklearn.metrics import roc_auc_score

auc = roc_auc_score(y_test, clf.predict_proba(X_test)[:, 1])
```

## Validation croisée

Une seule séparation train/test donne une estimation qui dépend du hasard de la séparation. La **validation croisée à k plis** (*k-fold cross-validation*) est plus fiable :

1. on divise les données d'entraînement en k parties (souvent k = 5 ou 10) ;
2. on entraîne le modèle k fois, en utilisant à chaque fois k − 1 parties pour l'entraînement et la partie restante pour la validation ;
3. on calcule la **moyenne** et l'**écart-type** des k scores.

L'écart-type indique la **stabilité** du modèle. La validation croisée **stratifiée** conserve la proportion des classes dans chaque pli ; elle est recommandée en classification.

```python
from sklearn.model_selection import cross_val_score, StratifiedKFold

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(clf, X_train, y_train, cv=cv, scoring="f1_macro")
print(scores.mean(), scores.std())
```

Pour des données temporelles, on ne mélange pas les exemples : on utilise une validation qui respecte l'ordre chronologique (`TimeSeriesSplit`), afin de ne jamais prédire le passé avec le futur.

## Optimisation des hyperparamètres

Les **hyperparamètres** (profondeur d'un arbre, valeur de C d'une SVM, nombre de voisins k…) ne sont pas appris par le modèle : on les choisit en comparant les performances en **validation croisée**.

- **Grid search** : on teste toutes les combinaisons d'une grille de valeurs. Exhaustif mais coûteux.
- **Random search** : on teste un nombre fixé de combinaisons tirées au hasard. Souvent aussi efficace pour un coût bien moindre quand il y a beaucoup d'hyperparamètres.
- Des méthodes plus avancées (optimisation bayésienne, par exemple avec Optuna) choisissent les essais suivants en fonction des résultats précédents.

```python
from sklearn.model_selection import GridSearchCV

grid = GridSearchCV(
    LogisticRegression(max_iter=1000),
    param_grid={"C": [0.01, 0.1, 1, 10]},
    cv=5, scoring="f1_macro",
)
grid.fit(X_train, y_train)
print(grid.best_params_, grid.best_score_)
```

Le jeu de **test** reste intact pendant toute cette recherche : il ne sert qu'à évaluer le modèle final une seule fois.

## Préparer les données sans fuite

La **fuite de données** (*data leakage*) se produit quand une information issue des données de validation ou de test influence l'entraînement. Le modèle paraît alors meilleur qu'il ne l'est.

Exemples de fuites :
- normaliser (`StandardScaler`) ou imputer les valeurs manquantes sur **toutes** les données avant de les séparer ;
- sélectionner les variables en regardant le jeu de test ;
- utiliser une variable qui ne sera pas disponible au moment de la prédiction (une variable qui « contient » la réponse).

La bonne pratique consiste à regrouper la préparation et le modèle dans un **pipeline**. Ainsi, pendant la validation croisée, la normalisation est ajustée uniquement sur les plis d'entraînement :

```python
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

pipe = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
cross_val_score(pipe, X_train, y_train, cv=5)
```

## Erreurs fréquentes

- **Évaluer sur les données d'entraînement**.
- **Choisir les hyperparamètres sur le jeu de test** : la performance finale est surestimée.
- **Utiliser l'exactitude seule sur des classes déséquilibrées**.
- **Normaliser avant de séparer les données**.
- **Comparer des modèles avec une seule séparation aléatoire** sans regarder la variance des scores.
- **Ignorer le coût réel des erreurs** : un faux négatif et un faux positif n'ont pas toujours la même gravité.

## Résumé

- La matrice de confusion détaille les VP, FP, FN et VN.
- La précision mesure la fiabilité des prédictions positives, le rappel la capacité à détecter les positifs, le F1 leur compromis.
- La courbe ROC et l'AUC évaluent un classifieur indépendamment du seuil.
- La validation croisée k-fold donne une estimation plus fiable et mesure la stabilité.
- Les hyperparamètres se choisissent par grid search ou random search en validation croisée.
- Les pipelines évitent les fuites de données.
