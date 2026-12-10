---
subject: machine-learning
chapter: classification
title: Classification
level: intermediaire
concepts:
  - name: Problème de classification
    description: Classification binaire et multiclasse
  - name: Régression logistique
    description: Fonction sigmoïde, probabilités et frontière de décision
  - name: k plus proches voisins
    description: Classement par vote des voisins et choix de k
  - name: Arbres de décision
    description: Divisions successives, impureté de Gini et entropie
  - name: Méthodes d'ensemble
    description: Random Forest et boosting
  - name: Machines à vecteurs de support
    description: Marge maximale et noyaux
  - name: Classes déséquilibrées
    description: Problèmes posés et solutions
authoring: assiste-ia
reviewed: false
---

# Classification

## Le problème de classification

La **classification** est une tâche d'apprentissage supervisé où l'on prédit une **catégorie** (une classe) à partir de variables explicatives.

- **Classification binaire** : deux classes (spam / non spam, malade / sain).
- **Classification multiclasse** : plus de deux classes exclusives (reconnaître un chiffre de 0 à 9, identifier l'intention d'une question).
- **Classification multilabel** : un exemple peut appartenir à plusieurs classes à la fois (les thèmes d'un article).

Beaucoup de classifieurs produisent une **probabilité** pour chaque classe ; la classe prédite est celle dont la probabilité est la plus élevée, ou, en binaire, celle qui dépasse un **seuil** (0,5 par défaut).

## Régression logistique

Malgré son nom, la **régression logistique** est un algorithme de **classification**. Elle calcule une combinaison linéaire des variables, puis la transforme en probabilité avec la **fonction sigmoïde** :

**z = b + w₁x₁ + … + wₚxₚ**
**P(y = 1 | x) = σ(z) = 1 / (1 + e⁻ᶻ)**

La sigmoïde transforme n'importe quel nombre réel en une valeur entre 0 et 1. Si σ(z) ≥ 0,5 (c'est-à-dire z ≥ 0), on prédit la classe 1.

L'ensemble des points où z = 0 forme la **frontière de décision**, qui est linéaire (une droite en 2D, un hyperplan en dimension supérieure).

Le modèle est entraîné en minimisant la **perte logistique** (*log loss* ou entropie croisée binaire), et non la MSE :

**L = −(1/n) Σ [yᵢ log(pᵢ) + (1 − yᵢ) log(1 − pᵢ)]**

Cette perte pénalise fortement une prédiction confiante mais fausse.

```python
from sklearn.linear_model import LogisticRegression

clf = LogisticRegression(max_iter=1000)
clf.fit(X_train, y_train)
clf.predict_proba(X_test)[:, 1]   # probabilité de la classe 1
```

Pour le multiclasse, on utilise la fonction **softmax** (régression logistique multinomiale), qui produit une probabilité par classe dont la somme vaut 1. La régression logistique est rapide, interprétable, et constitue un excellent modèle de référence, notamment en classification de textes avec des features TF-IDF.

## k plus proches voisins

L'algorithme des **k plus proches voisins** (k-NN) classe un nouvel exemple selon la classe **majoritaire parmi ses k voisins les plus proches** dans les données d'entraînement.

- Il n'y a pas de véritable phase d'entraînement : le modèle mémorise les données (apprentissage dit « paresseux »).
- La proximité est mesurée par une **distance**, souvent la distance euclidienne.
- Le choix de **k** est déterminant : un k petit rend le modèle sensible au bruit (surapprentissage), un k grand lisse trop la frontière (sous-apprentissage).

Les k-NN exigent des variables **normalisées**, sinon les variables de grande amplitude dominent le calcul des distances. Ils deviennent lents sur de gros jeux de données et perdent en efficacité en grande dimension (**malédiction de la dimension**).

## Arbres de décision

Un **arbre de décision** pose une suite de questions sur les variables (« surface > 70 ? ») et descend dans l'arbre jusqu'à une **feuille** qui donne la prédiction.

L'arbre est construit en choisissant, à chaque nœud, la division qui sépare le mieux les classes, c'est-à-dire qui réduit le plus l'**impureté** :
- **indice de Gini** : Gini = 1 − Σ pₖ² (vaut 0 si le nœud ne contient qu'une seule classe) ;
- **entropie** : H = −Σ pₖ log₂ pₖ ; la réduction d'entropie s'appelle le **gain d'information**.

Avantages : très **interprétable**, pas besoin de normaliser les données, gère les variables numériques et catégorielles.

Inconvénient majeur : un arbre profond **surapprend** facilement. On limite sa complexité avec des hyperparamètres comme `max_depth` (profondeur maximale) ou `min_samples_leaf` (nombre minimal d'exemples par feuille).

```python
from sklearn.tree import DecisionTreeClassifier

tree = DecisionTreeClassifier(max_depth=4, random_state=42).fit(X_train, y_train)
```

## Méthodes d'ensemble : Random Forest et boosting

Les **méthodes d'ensemble** combinent plusieurs modèles pour obtenir de meilleures performances qu'un modèle seul.

**Random Forest (forêt aléatoire)** : on entraîne de nombreux arbres de décision, chacun sur un **échantillon bootstrap** des données (tirage avec remise) et en ne considérant qu'un **sous-ensemble aléatoire de variables** à chaque division. La prédiction finale est le **vote majoritaire** des arbres. Ce principe, appelé **bagging**, réduit fortement la variance et donc le surapprentissage. Une Random Forest fournit aussi une mesure de l'**importance des variables**.

**Boosting** : les modèles sont entraînés **séquentiellement**, chaque nouveau modèle se concentrant sur les erreurs des précédents. Le **Gradient Boosting** (et ses implémentations XGBoost, LightGBM, CatBoost) est souvent parmi les meilleurs algorithmes sur des données tabulaires. Il demande un réglage plus soigneux (taux d'apprentissage, nombre d'arbres, profondeur).

```python
from sklearn.ensemble import RandomForestClassifier

rf = RandomForestClassifier(n_estimators=200, random_state=42).fit(X_train, y_train)
rf.feature_importances_
```

## Machines à vecteurs de support (SVM)

Une **SVM** (*Support Vector Machine*) cherche l'hyperplan qui sépare les classes avec la **marge maximale**, c'est-à-dire la plus grande distance possible entre l'hyperplan et les points les plus proches de chaque classe. Ces points les plus proches sont les **vecteurs de support** : ils sont les seuls à déterminer la frontière.

- Le paramètre **C** contrôle le compromis entre une marge large et le nombre d'erreurs tolérées : un C grand tolère peu d'erreurs (risque de surapprentissage), un C petit accepte plus d'erreurs pour une marge plus large.
- L'**astuce du noyau** (*kernel trick*) permet de séparer des données non linéairement séparables en les projetant implicitement dans un espace de plus grande dimension : noyau linéaire, polynomial ou **RBF** (gaussien).

Les SVM linéaires sont très efficaces en **classification de textes**, où les données sont en grande dimension. Comme les k-NN, les SVM nécessitent des variables normalisées.

## Classes déséquilibrées

Un jeu de données est **déséquilibré** quand une classe est beaucoup plus fréquente que les autres (par exemple 98 % de transactions normales et 2 % de fraudes). Un modèle qui prédit toujours « normal » obtient alors 98 % d'exactitude tout en étant inutile.

Solutions :
- utiliser des **métriques adaptées** : précision, rappel, F1-score, plutôt que l'exactitude seule ;
- **pondérer les classes** pendant l'entraînement (`class_weight="balanced"` dans scikit-learn) ;
- **rééchantillonner** : sur-échantillonner la classe minoritaire (par exemple avec SMOTE) ou sous-échantillonner la classe majoritaire, uniquement sur le jeu d'entraînement ;
- **ajuster le seuil de décision** selon le coût des erreurs ;
- utiliser une séparation **stratifiée** des données.

## Erreurs fréquentes

- **Confondre régression logistique et régression** : c'est un modèle de classification.
- **Oublier de normaliser** pour les k-NN, les SVM et la régression logistique régularisée.
- **Arbre de décision sans limite de profondeur** : surapprentissage.
- **Se fier à l'exactitude sur des classes déséquilibrées**.
- **Rééchantillonner avant la séparation train/test** : fuite de données.

## Résumé

- La classification prédit une catégorie : binaire, multiclasse ou multilabel.
- La régression logistique applique une sigmoïde (ou softmax) à une combinaison linéaire.
- Les k-NN votent parmi les k voisins les plus proches ; les arbres posent des questions successives.
- Random Forest (bagging) et Gradient Boosting combinent de nombreux arbres.
- Les SVM maximisent la marge et utilisent des noyaux pour les frontières non linéaires.
- Les classes déséquilibrées demandent des métriques et des techniques adaptées.
