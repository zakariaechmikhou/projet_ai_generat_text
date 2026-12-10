---
subject: machine-learning
chapter: regression
title: Régression
level: intermediaire
concepts:
  - name: Régression linéaire simple
    description: Modéliser y comme une droite en fonction d'une variable
  - name: Régression linéaire multiple
    description: Plusieurs variables explicatives et interprétation des coefficients
  - name: Fonction de coût et moindres carrés
    description: Erreur quadratique moyenne et minimisation
  - name: Descente de gradient
    description: Algorithme itératif d'optimisation et taux d'apprentissage
  - name: Régression polynomiale
    description: Modéliser des relations non linéaires avec des features polynomiales
  - name: Régularisation Ridge et Lasso
    description: Pénaliser les coefficients pour limiter le surapprentissage
  - name: Métriques de régression
    description: MAE, MSE, RMSE et R²
authoring: assiste-ia
reviewed: false
---

# Régression

## Le problème de régression

La **régression** est une tâche d'apprentissage supervisé dans laquelle on prédit une **valeur numérique continue** à partir de variables explicatives. Exemples : prédire le prix d'un logement à partir de sa surface, prédire la température de demain, estimer la note finale d'un étudiant à partir de ses notes intermédiaires.

On cherche une fonction f telle que **ŷ = f(x)** soit le plus proche possible de la vraie valeur **y**. La différence **y − ŷ** est appelée **résidu** ou erreur de prédiction.

## Régression linéaire simple

La **régression linéaire simple** modélise la relation entre une variable explicative x et la cible y par une droite :

**ŷ = w·x + b**

- **w** est la **pente** (ou coefficient) : de combien ŷ augmente quand x augmente d'une unité ;
- **b** est l'**ordonnée à l'origine** (*intercept* ou biais) : la valeur de ŷ quand x = 0.

Exemple : si le modèle du prix d'un logement est *prix = 12 000 × surface + 50 000*, chaque m² supplémentaire ajoute 12 000 au prix prédit.

L'entraînement consiste à trouver les valeurs de w et b qui rendent les prédictions les plus proches possible des valeurs réelles sur les données d'entraînement.

## Fonction de coût et moindres carrés

Pour mesurer la qualité d'une droite, on utilise une **fonction de coût**. La plus courante en régression est l'**erreur quadratique moyenne** (*Mean Squared Error*, MSE) :

**MSE = (1/n) Σ (yᵢ − ŷᵢ)²**

On élève les erreurs au carré pour que les erreurs positives et négatives ne se compensent pas, et pour pénaliser davantage les grandes erreurs.

La méthode des **moindres carrés ordinaires** (MCO, *OLS*) consiste à choisir les paramètres qui **minimisent** cette somme des carrés. Pour la régression linéaire, il existe une solution exacte, l'**équation normale** :

**w = (XᵀX)⁻¹ Xᵀ y**

Cette formule est efficace pour un nombre modéré de variables, mais l'inversion de matrice devient coûteuse quand le nombre de variables est très grand. On utilise alors la descente de gradient.

## Descente de gradient

La **descente de gradient** est un algorithme d'optimisation itératif qui minimise une fonction de coût. L'idée : partir de valeurs initiales des paramètres, puis les modifier pas à pas dans la direction qui fait **diminuer** le coût le plus vite, c'est-à-dire dans le sens opposé au **gradient**.

À chaque itération :

**w ← w − α · ∂J/∂w**

- **J** est la fonction de coût (par exemple la MSE) ;
- **∂J/∂w** est la dérivée partielle du coût par rapport à w (le gradient) ;
- **α** est le **taux d'apprentissage** (*learning rate*).

Le choix du taux d'apprentissage est crucial :
- trop **petit** : la convergence est très lente ;
- trop **grand** : l'algorithme fait des pas trop grands, oscille et peut **diverger**.

Variantes :
- **Batch** : le gradient est calculé sur toutes les données à chaque pas (précis mais lent) ;
- **Stochastique (SGD)** : sur un seul exemple à la fois (rapide mais bruité) ;
- **Mini-batch** : sur un petit lot d'exemples, le compromis utilisé en pratique, notamment en Deep Learning.

La descente de gradient est sensible à l'échelle des variables : il faut **normaliser** les features (par exemple avec `StandardScaler`) pour une convergence rapide.

## Régression linéaire multiple

La **régression linéaire multiple** utilise plusieurs variables explicatives :

**ŷ = b + w₁x₁ + w₂x₂ + … + wₚxₚ**

Chaque coefficient wⱼ s'interprète comme l'effet de xⱼ sur ŷ **toutes les autres variables étant fixées**.

```python
from sklearn.linear_model import LinearRegression

model = LinearRegression()
model.fit(X_train, y_train)
print(model.coef_, model.intercept_)   # coefficients w et ordonnée b
y_pred = model.predict(X_test)
```

Points d'attention :
- Les coefficients ne sont comparables entre eux que si les variables sont à la **même échelle**.
- La **multicolinéarité** (variables explicatives très corrélées entre elles) rend les coefficients instables et difficiles à interpréter.
- La régression linéaire suppose une relation **linéaire** entre les variables et la cible.

## Régression polynomiale

Quand la relation n'est pas linéaire, on peut créer de **nouvelles features** à partir des puissances des variables : x², x³, et les produits entre variables. On applique ensuite une régression linéaire sur ces features. Le modèle reste linéaire **par rapport aux paramètres**, mais il peut représenter une courbe.

```python
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

model = make_pipeline(PolynomialFeatures(degree=3), LinearRegression())
model.fit(X_train, y_train)
```

Le **degré** du polynôme contrôle la complexité : un degré trop faible conduit au sous-apprentissage, un degré trop élevé au surapprentissage (la courbe passe par tous les points d'entraînement mais oscille fortement entre eux).

## Régularisation : Ridge et Lasso

La **régularisation** ajoute à la fonction de coût une **pénalité** sur la taille des coefficients, pour limiter le surapprentissage.

- **Ridge (régularisation L2)** : coût = MSE + λ Σ wⱼ². Elle réduit tous les coefficients vers zéro sans les annuler. Elle est utile en présence de multicolinéarité.
- **Lasso (régularisation L1)** : coût = MSE + λ Σ |wⱼ|. Elle peut mettre certains coefficients **exactement à zéro**, ce qui revient à faire une **sélection de variables**.
- **Elastic Net** combine L1 et L2.

L'hyperparamètre **λ** (appelé `alpha` dans scikit-learn) règle la force de la pénalité : λ = 0 redonne la régression linéaire classique, un λ très grand écrase tous les coefficients (sous-apprentissage). On le choisit par validation croisée.

```python
from sklearn.linear_model import Ridge, Lasso

ridge = Ridge(alpha=1.0).fit(X_train, y_train)
lasso = Lasso(alpha=0.1).fit(X_train, y_train)
```

La régularisation nécessite des variables **normalisées**, sinon la pénalité affecte les variables de façon inégale.

## Métriques de régression

| Métrique | Formule | Interprétation |
|----------|---------|----------------|
| **MAE** (erreur absolue moyenne) | (1/n) Σ \|yᵢ − ŷᵢ\| | Erreur moyenne dans l'unité de y ; peu sensible aux valeurs extrêmes |
| **MSE** (erreur quadratique moyenne) | (1/n) Σ (yᵢ − ŷᵢ)² | Pénalise fortement les grandes erreurs ; unité au carré |
| **RMSE** | √MSE | Dans l'unité de y ; sensible aux grandes erreurs |
| **R²** (coefficient de détermination) | 1 − Σ(yᵢ − ŷᵢ)² / Σ(yᵢ − ȳ)² | Part de la variance de y expliquée par le modèle |

Le **R²** vaut 1 pour un modèle parfait, 0 pour un modèle qui prédit toujours la moyenne, et peut être **négatif** pour un modèle pire que la moyenne.

```python
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

mae = mean_absolute_error(y_test, y_pred)
rmse = mean_squared_error(y_test, y_pred) ** 0.5
r2 = r2_score(y_test, y_pred)
```

## Erreurs fréquentes

- **Utiliser la régression pour une cible catégorielle** : c'est un problème de classification.
- **Oublier de normaliser** avant une descente de gradient ou une régularisation.
- **Interpréter un coefficient comme une causalité** : la régression mesure une association, pas une cause.
- **Augmenter le degré polynomial sans contrôle** : surapprentissage.
- **Juger un modèle uniquement sur son R² d'entraînement**.

## Résumé

- La régression prédit une valeur continue ; la régression linéaire utilise ŷ = b + Σ wⱼxⱼ.
- On minimise l'erreur quadratique moyenne, par l'équation normale ou par descente de gradient.
- Le taux d'apprentissage contrôle la taille des pas de la descente de gradient.
- La régression polynomiale capture des relations non linéaires, au risque du surapprentissage.
- Ridge (L2) et Lasso (L1) pénalisent les coefficients ; Lasso sélectionne des variables.
- On évalue avec MAE, RMSE et R².
