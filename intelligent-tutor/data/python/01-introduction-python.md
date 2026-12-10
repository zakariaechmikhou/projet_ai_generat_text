---
subject: python
chapter: introduction-python
title: Introduction et syntaxe de base
level: debutant
concepts:
  - name: Exécution d'un programme Python
    description: Interpréteur, scripts .py et mode interactif
  - name: Variables et affectation
    description: Nommer une valeur avec l'opérateur =, typage dynamique
  - name: Types de base
    description: int, float, str, bool et conversions
  - name: Opérateurs
    description: Opérateurs arithmétiques, de comparaison et logiques
  - name: Structures conditionnelles
    description: if, elif, else et indentation
  - name: Boucles
    description: for, while, range, break et continue
authoring: assiste-ia
reviewed: false
---

# Introduction et syntaxe de base

## Qu'est-ce que Python ?

Python est un langage de programmation **interprété**, **de haut niveau** et **à typage dynamique**, créé par Guido van Rossum et publié pour la première fois en 1991.

- **Interprété** : le code est exécuté par un programme appelé interpréteur (`python`), sans étape de compilation manuelle.
- **De haut niveau** : on manipule des notions proches de la pensée humaine (listes, textes, objets) plutôt que la mémoire de la machine.
- **Typage dynamique** : le type d'une variable est déterminé à l'exécution, on ne le déclare pas.

Python est très utilisé en science des données, en intelligence artificielle, en automatisation et en développement web, grâce à sa syntaxe lisible et à ses nombreuses bibliothèques (NumPy, pandas, scikit-learn, PyTorch…).

## Exécuter un programme Python

Il existe deux façons principales d'exécuter du code Python.

**Le mode interactif** : on tape `python` dans un terminal et on obtient l'invite `>>>`. Chaque instruction est exécutée immédiatement, ce qui est pratique pour tester.

```python
>>> 2 + 3
5
```

**Le script** : on écrit le code dans un fichier d'extension `.py`, puis on l'exécute.

```python
# fichier bonjour.py
print("Bonjour le monde")
```

```
python bonjour.py
```

La fonction `print()` affiche une valeur à l'écran. La fonction `input()` lit un texte saisi par l'utilisateur et le renvoie toujours sous forme de chaîne de caractères.

## Variables et affectation

Une **variable** est un nom qui fait référence à une valeur stockée en mémoire. On crée une variable par **affectation** avec l'opérateur `=`.

```python
age = 21
nom = "Sara"
moyenne = 15.5
```

Règles de nommage :
- un nom commence par une lettre ou `_`, puis contient lettres, chiffres ou `_` ;
- Python distingue majuscules et minuscules (`age` et `Age` sont deux variables différentes) ;
- on ne peut pas utiliser un mot réservé (`if`, `for`, `class`…) ;
- par convention, on écrit en `snake_case` : `note_finale`.

Grâce au typage dynamique, une même variable peut référencer successivement des valeurs de types différents :

```python
x = 10      # x référence un entier
x = "dix"   # x référence maintenant une chaîne
```

L'**affectation multiple** permet d'affecter plusieurs variables en une ligne, et d'échanger deux valeurs sans variable temporaire :

```python
a, b = 1, 2
a, b = b, a   # a vaut 2, b vaut 1
```

## Types de base

Python propose plusieurs types de base :

| Type | Description | Exemple |
|------|-------------|---------|
| `int` | Entier, de taille illimitée | `42`, `-7` |
| `float` | Nombre à virgule flottante | `3.14`, `1e-3` |
| `str` | Chaîne de caractères | `"bonjour"`, `'IA'` |
| `bool` | Booléen | `True`, `False` |
| `NoneType` | Absence de valeur | `None` |

La fonction `type()` renvoie le type d'une valeur : `type(3.0)` renvoie `<class 'float'>`.

**Conversions de type** : `int()`, `float()`, `str()` et `bool()` convertissent une valeur.

```python
age = int(input("Votre âge : "))   # input() renvoie un str, on le convertit en int
texte = str(3.5)                    # "3.5"
```

Attention : `int("3.5")` provoque une erreur `ValueError`, alors que `int(3.5)` renvoie `3` (la partie décimale est tronquée).

Les nombres à virgule flottante sont des approximations : `0.1 + 0.2` donne `0.30000000000000004`. Pour comparer des flottants, on utilise une tolérance, par exemple avec `math.isclose()`.

## Opérateurs

**Opérateurs arithmétiques** :

| Opérateur | Rôle | Exemple | Résultat |
|-----------|------|---------|----------|
| `+` `-` `*` | Addition, soustraction, multiplication | `7 * 2` | `14` |
| `/` | Division (toujours un float) | `7 / 2` | `3.5` |
| `//` | Division entière | `7 // 2` | `3` |
| `%` | Reste de la division (modulo) | `7 % 2` | `1` |
| `**` | Puissance | `2 ** 3` | `8` |

**Opérateurs de comparaison** : `==` (égal), `!=` (différent), `<`, `<=`, `>`, `>=`. Ils renvoient un booléen. Il ne faut pas confondre `=` (affectation) et `==` (comparaison).

**Opérateurs logiques** : `and`, `or`, `not`.

```python
note = 14
admis = note >= 10 and note <= 20   # True
```

Les opérateurs `and` et `or` sont évalués **en court-circuit** : dans `a and b`, si `a` est faux, `b` n'est pas évalué.

## Structures conditionnelles

Une structure conditionnelle exécute un bloc de code seulement si une condition est vraie.

```python
note = 13
if note >= 16:
    mention = "Très bien"
elif note >= 14:
    mention = "Bien"
elif note >= 12:
    mention = "Assez bien"
else:
    mention = "Passable ou insuffisant"
```

Points essentiels :
- la ligne `if` se termine par deux-points `:` ;
- le bloc est défini par l'**indentation** (4 espaces par convention), et non par des accolades ;
- `elif` (contraction de « else if ») et `else` sont facultatifs ;
- seule la première condition vraie est exécutée.

Une **expression conditionnelle** permet d'écrire un choix simple en une ligne :

```python
statut = "admis" if note >= 10 else "ajourné"
```

## Boucles

Une **boucle** répète un bloc d'instructions.

**La boucle `for`** parcourt les éléments d'une séquence (liste, chaîne, `range`…) :

```python
for i in range(5):        # i prend les valeurs 0, 1, 2, 3, 4
    print(i)

for lettre in "IA":
    print(lettre)
```

`range(debut, fin, pas)` génère des entiers de `debut` inclus à `fin` **exclu**. Par exemple `range(2, 10, 3)` donne 2, 5, 8.

**La boucle `while`** répète tant qu'une condition est vraie :

```python
n = 0
while n < 3:
    print(n)
    n += 1    # sans cette ligne, la boucle serait infinie
```

**Contrôle des boucles** :
- `break` sort immédiatement de la boucle ;
- `continue` passe directement à l'itération suivante.

```python
for x in range(10):
    if x % 2 == 0:
        continue      # ignore les nombres pairs
    if x > 7:
        break         # s'arrête après 7
    print(x)          # affiche 1, 3, 5, 7
```

## Erreurs fréquentes des débutants

- **`IndentationError`** : mélange d'espaces et de tabulations, ou bloc mal indenté après `if`, `for`, `while`.
- **Oubli des deux-points** à la fin d'une ligne `if`, `for`, `while`, `def` → `SyntaxError`.
- **Confondre `=` et `==`** dans une condition.
- **Oublier de convertir `input()`** : `input()` renvoie un `str`, donc `input() + 1` provoque une `TypeError`.
- **Boucle `while` infinie** : la variable de la condition n'est jamais modifiée.
- **Croire que `range(5)` va jusqu'à 5** : la borne de fin est exclue.

## Résumé

- Python est un langage interprété, lisible et à typage dynamique.
- Une variable est un nom associé à une valeur par l'opérateur `=`.
- Les types de base sont `int`, `float`, `str`, `bool` et `None`, avec des fonctions de conversion.
- L'indentation définit les blocs de code.
- `if/elif/else` permet de faire des choix ; `for` et `while` permettent de répéter des instructions, avec `break` et `continue` pour contrôler l'exécution.
