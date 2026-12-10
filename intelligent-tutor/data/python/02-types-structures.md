---
subject: python
chapter: types-structures
title: Types et structures de données
level: debutant
concepts:
  - name: Chaînes de caractères
    description: Indexation, slicing, méthodes et f-strings
  - name: Listes
    description: Séquences modifiables, méthodes et parcours
  - name: Tuples
    description: Séquences non modifiables et déballage
  - name: Dictionnaires
    description: Associations clé-valeur
  - name: Ensembles
    description: Collections sans doublons et opérations ensemblistes
  - name: Mutabilité
    description: Différence entre objets modifiables et non modifiables, références
  - name: Compréhensions
    description: Création concise de listes, dictionnaires et ensembles
authoring: assiste-ia
reviewed: false
---

# Types et structures de données

## Vue d'ensemble des structures de données

Python fournit plusieurs structures de données intégrées pour regrouper des valeurs :

| Structure | Syntaxe | Ordonnée | Modifiable | Doublons |
|-----------|---------|----------|------------|----------|
| Liste `list` | `[1, 2, 3]` | Oui | Oui | Oui |
| Tuple `tuple` | `(1, 2, 3)` | Oui | Non | Oui |
| Dictionnaire `dict` | `{"a": 1}` | Oui (ordre d'insertion) | Oui | Clés uniques |
| Ensemble `set` | `{1, 2, 3}` | Non | Oui | Non |
| Chaîne `str` | `"abc"` | Oui | Non | Oui |

Le choix de la structure dépend de l'usage : une liste pour une séquence d'éléments, un dictionnaire pour retrouver une valeur par une clé, un ensemble pour tester l'appartenance ou éliminer les doublons.

## Chaînes de caractères

Une chaîne (`str`) est une séquence **non modifiable** de caractères. On l'écrit entre guillemets simples ou doubles ; les triples guillemets permettent d'écrire sur plusieurs lignes.

**Indexation et slicing** : le premier caractère a l'indice 0, et les indices négatifs partent de la fin.

```python
mot = "Python"
mot[0]      # 'P'
mot[-1]     # 'n'
mot[1:4]    # 'yth'  (de l'indice 1 inclus à 4 exclu)
mot[::-1]   # 'nohtyP' (chaîne inversée)
len(mot)    # 6
```

**Méthodes courantes** : `upper()`, `lower()`, `strip()` (supprime les espaces aux extrémités), `split()` (découpe en liste), `join()` (assemble une liste), `replace()`, `find()`, `startswith()`.

```python
"  bonjour  ".strip()          # 'bonjour'
"a,b,c".split(",")             # ['a', 'b', 'c']
"-".join(["2026", "12", "10"]) # '2026-12-10'
```

**Les f-strings** insèrent des valeurs dans un texte :

```python
nom, note = "Sara", 15.456
print(f"{nom} a obtenu {note:.2f}/20")   # Sara a obtenu 15.46/20
```

Comme une chaîne n'est pas modifiable, `mot[0] = "J"` provoque une `TypeError` ; il faut créer une nouvelle chaîne : `"J" + mot[1:]`.

## Listes

Une **liste** est une séquence ordonnée et **modifiable** d'éléments, qui peuvent être de types différents.

```python
notes = [12, 15, 9]
notes.append(17)        # ajoute à la fin → [12, 15, 9, 17]
notes.insert(0, 10)     # insère à l'indice 0
notes.remove(9)         # supprime la première occurrence de 9
dernier = notes.pop()   # retire et renvoie le dernier élément
notes.sort()            # trie la liste sur place
notes[1] = 14           # modification d'un élément
```

Fonctions utiles : `len(notes)`, `sum(notes)`, `min(notes)`, `max(notes)`, `sorted(notes)` (renvoie une **nouvelle** liste triée, sans modifier l'originale).

**Parcours** :

```python
for note in notes:
    print(note)

for i, note in enumerate(notes):   # indice et valeur
    print(i, note)
```

Le test d'appartenance s'écrit `15 in notes`. Le slicing fonctionne comme pour les chaînes : `notes[:2]` renvoie les deux premiers éléments.

Différence importante : `liste.sort()` modifie la liste et renvoie `None`, alors que `sorted(liste)` renvoie une nouvelle liste. Écrire `notes = notes.sort()` est donc une erreur : `notes` vaudrait `None`.

## Tuples

Un **tuple** est une séquence ordonnée **non modifiable**. On l'utilise pour des données qui ne doivent pas changer, comme des coordonnées, ou pour renvoyer plusieurs valeurs d'une fonction.

```python
point = (3, 4)
x, y = point          # déballage (unpacking)
singleton = (5,)      # la virgule est obligatoire pour un tuple d'un seul élément
```

Un tuple étant non modifiable, `point[0] = 1` provoque une `TypeError`. Les tuples sont un peu plus légers que les listes et peuvent servir de clés de dictionnaire, contrairement aux listes.

## Dictionnaires

Un **dictionnaire** associe des **clés** uniques à des **valeurs**. Les clés doivent être d'un type non modifiable (str, int, tuple…).

```python
etudiant = {"nom": "Sara", "age": 21, "notes": [15, 12]}
etudiant["nom"]               # 'Sara'
etudiant["ville"] = "Rabat"   # ajout d'une clé
etudiant["age"] = 22          # modification
del etudiant["notes"]         # suppression
```

Accéder à une clé absente avec `d[cle]` provoque une `KeyError`. La méthode `get()` renvoie une valeur par défaut à la place :

```python
etudiant.get("email", "inconnu")   # 'inconnu'
```

**Parcours** :

```python
for cle, valeur in etudiant.items():
    print(cle, valeur)
```

Les méthodes `keys()`, `values()` et `items()` renvoient respectivement les clés, les valeurs et les couples (clé, valeur). Depuis Python 3.7, les dictionnaires conservent l'ordre d'insertion.

Un dictionnaire permet un accès très rapide à une valeur par sa clé (en temps constant en moyenne), ce qui le rend idéal pour compter des occurrences :

```python
compteur = {}
for mot in ["ia", "nlp", "ia"]:
    compteur[mot] = compteur.get(mot, 0) + 1
# {'ia': 2, 'nlp': 1}
```

## Ensembles

Un **ensemble** (`set`) est une collection **non ordonnée** d'éléments **uniques**.

```python
s = {1, 2, 2, 3}          # {1, 2, 3} : les doublons sont supprimés
vide = set()              # attention : {} crée un dictionnaire vide, pas un ensemble
uniques = set([1, 1, 2])  # élimine les doublons d'une liste
```

Opérations ensemblistes :

```python
a, b = {1, 2, 3}, {2, 3, 4}
a | b     # union         {1, 2, 3, 4}
a & b     # intersection  {2, 3}
a - b     # différence    {1}
a ^ b     # différence symétrique {1, 4}
```

Le test d'appartenance `x in s` est très rapide sur un ensemble, beaucoup plus que sur une longue liste.

## Mutabilité et références

En Python, une variable est une **référence** vers un objet. Les objets **modifiables** (list, dict, set) peuvent changer de contenu ; les objets **non modifiables** (int, float, str, tuple, bool) ne le peuvent pas.

Conséquence importante : deux variables peuvent référencer la **même** liste.

```python
a = [1, 2, 3]
b = a          # b référence la même liste que a
b.append(4)
print(a)       # [1, 2, 3, 4] : a est aussi modifiée !
```

Pour obtenir une copie indépendante, on utilise `a.copy()`, `list(a)` ou `a[:]`. Pour une structure imbriquée (liste de listes), il faut une **copie profonde** avec `copy.deepcopy()`.

L'opérateur `is` teste si deux variables référencent le même objet, alors que `==` teste si les valeurs sont égales.

## Compréhensions

Une **compréhension** crée une collection de manière concise à partir d'un itérable.

```python
carres = [x ** 2 for x in range(5)]             # [0, 1, 4, 9, 16]
pairs = [x for x in range(10) if x % 2 == 0]    # [0, 2, 4, 6, 8]
longueurs = {mot: len(mot) for mot in ["ia", "python"]}   # {'ia': 2, 'python': 6}
initiales = {nom[0] for nom in ["Ali", "Amal", "Sara"]}   # {'A', 'S'}
```

Une compréhension est souvent plus lisible et plus rapide qu'une boucle `for` avec `append()`. Il faut cependant éviter les compréhensions trop longues ou trop imbriquées, qui nuisent à la lisibilité.

## Erreurs fréquentes

- **`IndexError`** : accès à un indice qui n'existe pas (`liste[10]` sur une liste de 3 éléments).
- **`KeyError`** : accès à une clé absente d'un dictionnaire ; utiliser `get()` ou tester `cle in d`.
- **Écrire `{}` pour un ensemble vide** : cela crée un dictionnaire.
- **`liste = liste.sort()`** : `sort()` renvoie `None`.
- **Modifier une liste partagée par erreur** à cause des références : faire une copie.
- **Modifier une liste pendant qu'on la parcourt** avec `for` : comportement imprévisible ; parcourir une copie ou construire une nouvelle liste.

## Résumé

- Les chaînes et les tuples sont non modifiables ; les listes, dictionnaires et ensembles sont modifiables.
- Les listes stockent des séquences ordonnées ; les dictionnaires associent des clés à des valeurs ; les ensembles garantissent l'unicité.
- Une variable est une référence : affecter une liste à une autre variable ne la copie pas.
- Les compréhensions permettent de construire des collections de façon concise.
