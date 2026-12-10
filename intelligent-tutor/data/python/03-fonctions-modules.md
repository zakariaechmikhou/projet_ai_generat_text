---
subject: python
chapter: fonctions-modules
title: Fonctions et modules
level: debutant
concepts:
  - name: Définition et appel de fonctions
    description: def, paramètres, return
  - name: Paramètres et arguments
    description: Arguments positionnels, nommés, valeurs par défaut, *args et **kwargs
  - name: Portée des variables
    description: Variables locales et globales, règle LEGB
  - name: Fonctions lambda et fonctions d'ordre supérieur
    description: lambda, map, filter, sorted avec key
  - name: Récursivité
    description: Fonction qui s'appelle elle-même, cas de base
  - name: Modules et paquets
    description: import, création de modules, bibliothèque standard, pip
authoring: assiste-ia
reviewed: false
---

# Fonctions et modules

## Définir et appeler une fonction

Une **fonction** est un bloc de code nommé et réutilisable qui réalise une tâche précise. Les fonctions évitent de répéter du code, rendent le programme plus lisible et facilitent les tests.

On définit une fonction avec le mot-clé `def`, suivi de son nom, de ses paramètres entre parenthèses et de deux-points :

```python
def moyenne(notes):
    """Renvoie la moyenne d'une liste de notes."""
    return sum(notes) / len(notes)

resultat = moyenne([12, 15, 18])   # appel de la fonction → 15.0
```

- Les **paramètres** sont les noms déclarés dans la définition (`notes`).
- Les **arguments** sont les valeurs passées lors de l'appel (`[12, 15, 18]`).
- L'instruction `return` renvoie une valeur et termine la fonction.
- Une fonction sans `return` renvoie `None`.
- La chaîne entre triples guillemets juste après `def` est la **docstring** : elle documente la fonction et s'affiche avec `help(moyenne)`.

Une fonction peut renvoyer plusieurs valeurs sous forme de tuple :

```python
def min_max(valeurs):
    return min(valeurs), max(valeurs)

bas, haut = min_max([4, 9, 1])   # bas = 1, haut = 9
```

## Paramètres et arguments

**Arguments positionnels et nommés** :

```python
def presenter(nom, age):
    return f"{nom} a {age} ans"

presenter("Sara", 21)            # positionnels : l'ordre compte
presenter(age=21, nom="Sara")    # nommés : l'ordre ne compte pas
```

**Valeurs par défaut** : un paramètre peut avoir une valeur utilisée si l'argument est omis. Les paramètres avec valeur par défaut doivent être placés après les autres.

```python
def saluer(nom, message="Bonjour"):
    return f"{message} {nom}"

saluer("Ali")              # 'Bonjour Ali'
saluer("Ali", "Salut")     # 'Salut Ali'
```

**Piège important** : ne jamais utiliser un objet modifiable (liste, dictionnaire) comme valeur par défaut, car il est créé **une seule fois** et partagé entre les appels.

```python
def ajouter(x, liste=None):   # bonne pratique
    if liste is None:
        liste = []
    liste.append(x)
    return liste
```

**Nombre variable d'arguments** :
- `*args` regroupe les arguments positionnels supplémentaires dans un **tuple** ;
- `**kwargs` regroupe les arguments nommés supplémentaires dans un **dictionnaire**.

```python
def somme(*args):
    return sum(args)

somme(1, 2, 3)   # 6

def afficher(**kwargs):
    for cle, valeur in kwargs.items():
        print(cle, "=", valeur)

afficher(nom="Sara", ville="Rabat")
```

**Annotations de type** : on peut indiquer les types attendus, ce qui améliore la lisibilité et permet la vérification par des outils, sans effet à l'exécution.

```python
def carre(x: float) -> float:
    return x * x
```

## Portée des variables

La **portée** d'une variable est la partie du programme où elle est accessible.

- Une variable créée **dans** une fonction est **locale** : elle n'existe que pendant l'exécution de la fonction.
- Une variable créée au niveau principal du fichier est **globale** : elle peut être lue dans les fonctions.

```python
taux = 0.2            # globale

def prix_ttc(prix_ht):
    tva = prix_ht * taux   # tva est locale, taux est lue depuis la portée globale
    return prix_ht + tva

print(tva)   # NameError : tva n'existe pas en dehors de la fonction
```

Python cherche un nom selon la règle **LEGB** : **L**ocal, puis **E**nclosing (fonction englobante), puis **G**lobal, puis **B**uilt-in (noms intégrés comme `len`).

Pour **modifier** une variable globale dans une fonction, il faut la déclarer avec `global`. Cette pratique est déconseillée : il vaut mieux passer la valeur en paramètre et la renvoyer avec `return`.

## Fonctions lambda et fonctions d'ordre supérieur

Une **fonction lambda** est une petite fonction anonyme écrite en une seule expression :

```python
carre = lambda x: x ** 2
carre(4)   # 16
```

Une **fonction d'ordre supérieur** prend une fonction en argument ou en renvoie une. Les lambdas sont surtout utilisées avec elles :

```python
etudiants = [("Sara", 15), ("Ali", 12), ("Amal", 17)]
sorted(etudiants, key=lambda e: e[1])          # tri par note
list(map(lambda x: x * 2, [1, 2, 3]))          # [2, 4, 6]
list(filter(lambda x: x >= 10, [8, 12, 15]))   # [12, 15]
```

En pratique, les compréhensions de listes sont souvent plus lisibles que `map` et `filter` : `[x * 2 for x in valeurs]`.

## Récursivité

Une fonction **récursive** est une fonction qui s'appelle elle-même. Elle doit toujours comporter :
1. un **cas de base**, qui s'arrête sans appel récursif ;
2. un **appel récursif** qui se rapproche du cas de base.

```python
def factorielle(n):
    if n <= 1:                         # cas de base
        return 1
    return n * factorielle(n - 1)      # appel récursif

factorielle(5)   # 120
```

Sans cas de base, la fonction s'appelle indéfiniment et Python lève une `RecursionError` (la profondeur maximale est d'environ 1000 appels par défaut). La récursivité est naturelle pour les structures arborescentes, mais une boucle est souvent plus efficace pour des calculs simples.

## Modules et paquets

Un **module** est un fichier `.py` contenant des fonctions, des classes et des variables réutilisables. Un **paquet** est un dossier qui regroupe plusieurs modules.

**Importer un module** :

```python
import math
math.sqrt(16)                 # 4.0

from math import pi, sqrt     # importe des noms précis
import numpy as np            # alias, convention courante
```

Il faut éviter `from module import *`, qui importe tous les noms et peut écraser des noms existants.

**Créer son propre module** : un fichier `outils.py` contenant `def moyenne(...)` peut être importé depuis un autre fichier du même dossier avec `from outils import moyenne`.

**Le bloc `if __name__ == "__main__":`** contient le code exécuté uniquement quand le fichier est lancé directement, et non quand il est importé :

```python
def main():
    print("Programme principal")

if __name__ == "__main__":
    main()
```

**La bibliothèque standard** fournit de nombreux modules sans installation : `math`, `random`, `datetime`, `os`, `pathlib`, `json`, `collections`, `statistics`…

**Les bibliothèques externes** s'installent avec `pip`, de préférence dans un **environnement virtuel** propre à chaque projet :

```
python -m venv .venv
pip install numpy
```

## Erreurs fréquentes

- **Oublier `return`** : la fonction renvoie `None`, et une opération sur le résultat échoue.
- **Confondre `print` et `return`** : `print` affiche, `return` renvoie une valeur utilisable.
- **Liste comme valeur par défaut** : partagée entre les appels.
- **`NameError`** en utilisant une variable locale en dehors de sa fonction.
- **Récursivité sans cas de base** → `RecursionError`.
- **Nommer un fichier comme un module existant** (par exemple `random.py`) : l'import charge votre fichier au lieu du module standard.

## Résumé

- `def` définit une fonction, `return` renvoie une valeur.
- Les paramètres peuvent être positionnels, nommés, avoir des valeurs par défaut, ou être variables avec `*args` et `**kwargs`.
- Les variables d'une fonction sont locales ; la recherche des noms suit la règle LEGB.
- Les lambdas sont des fonctions anonymes courtes, utiles avec `sorted`, `map` et `filter`.
- Une fonction récursive doit avoir un cas de base.
- Les modules permettent d'organiser et de réutiliser le code ; `pip` installe les bibliothèques externes.
