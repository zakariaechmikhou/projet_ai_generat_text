---
subject: python
chapter: fichiers-exceptions
title: Fichiers et gestion des exceptions
level: intermediaire
concepts:
  - name: Lecture et écriture de fichiers
    description: open, modes, read, write, encodage
  - name: Gestionnaire de contexte
    description: Instruction with et fermeture automatique
  - name: Chemins et formats de fichiers
    description: pathlib, fichiers CSV et JSON
  - name: Exceptions
    description: Notion d'exception et types courants
  - name: Gestion des exceptions
    description: try, except, else, finally
  - name: Lever et définir des exceptions
    description: raise et exceptions personnalisées
authoring: assiste-ia
reviewed: false
---

# Fichiers et gestion des exceptions

## Ouvrir un fichier

Pour lire ou écrire un fichier, on l'ouvre avec la fonction `open()`, qui renvoie un objet fichier.

```python
f = open("notes.txt", "r", encoding="utf-8")
contenu = f.read()
f.close()
```

Le deuxième argument est le **mode d'ouverture** :

| Mode | Signification |
|------|---------------|
| `"r"` | Lecture (par défaut) ; erreur si le fichier n'existe pas |
| `"w"` | Écriture ; crée le fichier ou **écrase** son contenu |
| `"a"` | Ajout à la fin du fichier |
| `"x"` | Création ; erreur si le fichier existe déjà |
| `"b"` | Mode binaire, combiné aux autres (`"rb"`, `"wb"`) pour les images, modèles… |

Il est recommandé de toujours préciser `encoding="utf-8"` pour les fichiers texte. Sinon, l'encodage par défaut dépend du système (sous Windows, il peut être différent d'UTF-8), ce qui provoque des erreurs ou des caractères accentués mal lus.

## Lire et écrire

**Méthodes de lecture** :
- `read()` lit tout le fichier en une seule chaîne ;
- `readline()` lit une ligne ;
- `readlines()` renvoie la liste de toutes les lignes ;
- parcourir le fichier avec `for` lit les lignes une par une, sans tout charger en mémoire : c'est la méthode adaptée aux gros fichiers.

```python
with open("notes.txt", encoding="utf-8") as f:
    for ligne in f:
        print(ligne.strip())    # strip() retire le saut de ligne final
```

**Méthodes d'écriture** : `write()` écrit une chaîne (sans ajouter de saut de ligne automatiquement), `writelines()` écrit une liste de chaînes.

```python
with open("resultats.txt", "w", encoding="utf-8") as f:
    f.write("Sara;15\n")
    f.write("Ali;12\n")
```

## Le gestionnaire de contexte with

L'instruction `with` est la manière recommandée de manipuler un fichier : elle le **ferme automatiquement** à la fin du bloc, même si une erreur se produit.

```python
with open("notes.txt", encoding="utf-8") as f:
    contenu = f.read()
# ici, le fichier est déjà fermé
```

Sans `with`, un oubli de `close()` ou une exception survenant avant `close()` laisse le fichier ouvert : les données écrites peuvent ne pas être enregistrées, et le système peut limiter le nombre de fichiers ouverts. `with` fonctionne avec tout objet qui est un **gestionnaire de contexte** (fichiers, connexions à une base de données, verrous…).

## Chemins, CSV et JSON

**Le module `pathlib`** manipule les chemins de manière portable entre Windows, Linux et macOS :

```python
from pathlib import Path

dossier = Path("data")
fichier = dossier / "notes.txt"        # l'opérateur / assemble les chemins
fichier.exists()                        # True ou False
texte = fichier.read_text(encoding="utf-8")
for f in dossier.glob("*.md"):          # tous les fichiers .md du dossier
    print(f.name)
```

**Fichiers CSV** (valeurs séparées par des virgules ou des points-virgules) avec le module `csv` :

```python
import csv

with open("notes.csv", encoding="utf-8", newline="") as f:
    lecteur = csv.DictReader(f, delimiter=";")
    for ligne in lecteur:
        print(ligne["nom"], ligne["note"])   # chaque ligne est un dictionnaire
```

**Fichiers JSON** avec le module `json`, qui convertit entre objets Python (dict, list…) et texte JSON :

```python
import json

etudiant = {"nom": "Sara", "notes": [15, 17]}
with open("etudiant.json", "w", encoding="utf-8") as f:
    json.dump(etudiant, f, ensure_ascii=False, indent=2)   # écriture

with open("etudiant.json", encoding="utf-8") as f:
    donnees = json.load(f)                                  # lecture
```

`json.dumps()` et `json.loads()` font la même conversion vers et depuis une **chaîne** au lieu d'un fichier.

## Qu'est-ce qu'une exception ?

Une **exception** est un événement qui interrompt l'exécution normale d'un programme lorsqu'une erreur survient. Si elle n'est pas gérée, le programme s'arrête et affiche un message d'erreur (*traceback*) indiquant le type de l'exception et la ligne en cause.

Exceptions courantes :

| Exception | Cause typique |
|-----------|---------------|
| `ValueError` | Valeur incorrecte : `int("abc")` |
| `TypeError` | Opération sur un type inadapté : `"a" + 1` |
| `ZeroDivisionError` | Division par zéro |
| `IndexError` | Indice hors limites dans une liste |
| `KeyError` | Clé absente d'un dictionnaire |
| `FileNotFoundError` | Fichier introuvable |
| `AttributeError` | Attribut ou méthode inexistant |
| `NameError` | Variable non définie |

Il faut distinguer les **erreurs de syntaxe** (`SyntaxError`), détectées avant l'exécution, des **exceptions**, qui surviennent pendant l'exécution.

## Gérer les exceptions avec try et except

Le bloc `try` contient le code susceptible d'échouer ; le bloc `except` indique quoi faire si une exception précise survient.

```python
try:
    note = int(input("Note : "))
    resultat = 100 / note
except ValueError:
    print("Veuillez saisir un nombre entier.")
except ZeroDivisionError:
    print("La note ne peut pas être nulle.")
else:
    print(f"Résultat : {resultat}")     # exécuté seulement si aucune exception
finally:
    print("Fin du traitement")          # toujours exécuté
```

- On peut avoir plusieurs blocs `except`, testés dans l'ordre.
- `except (ValueError, TypeError):` capture plusieurs types d'un coup.
- `except ValueError as e:` donne accès à l'objet exception (`print(e)` affiche son message).
- `else` s'exécute si le bloc `try` s'est déroulé sans exception.
- `finally` s'exécute dans tous les cas : on y place le nettoyage (fermeture de ressources).

**Bonne pratique** : capturer des exceptions **précises**. Un `except:` seul, ou `except Exception:` utilisé sans raison, masque toutes les erreurs, y compris les bugs, et rend le débogage très difficile.

## Lever et définir des exceptions

L'instruction `raise` déclenche volontairement une exception, par exemple pour refuser une donnée invalide :

```python
def calculer_moyenne(notes):
    if not notes:
        raise ValueError("La liste de notes est vide")
    return sum(notes) / len(notes)
```

On peut créer ses propres exceptions en héritant de la classe `Exception`. Cela rend les erreurs métier explicites et permet de les capturer séparément :

```python
class NoteInvalideError(Exception):
    """Levée quand une note n'est pas comprise entre 0 et 20."""

def verifier(note):
    if not 0 <= note <= 20:
        raise NoteInvalideError(f"Note invalide : {note}")

try:
    verifier(25)
except NoteInvalideError as e:
    print(e)    # Note invalide : 25
```

Dans un bloc `except`, l'instruction `raise` seule relance l'exception en cours, après avoir par exemple enregistré l'erreur dans un journal.

## Erreurs fréquentes

- **Oublier `encoding="utf-8"`** : accents mal lus, surtout sous Windows.
- **Ouvrir en mode `"w"` un fichier à conserver** : son contenu est effacé.
- **Oublier de fermer le fichier** : utiliser `with`.
- **Chemins écrits en dur avec `\`** : `"C:\new"` contient `\n` (saut de ligne) ; utiliser `pathlib` ou une chaîne brute `r"C:\new"`.
- **`except:` trop large** qui cache les vrais bugs.
- **Placer trop de code dans le `try`** : on ne sait plus quelle ligne a échoué.

## Résumé

- `open()` ouvre un fichier selon un mode (`r`, `w`, `a`, `x`, `b`) ; préciser l'encodage `utf-8`.
- `with` ferme automatiquement le fichier, même en cas d'erreur.
- `pathlib` manipule les chemins ; les modules `csv` et `json` lisent et écrivent ces formats.
- Une exception interrompt le programme si elle n'est pas gérée.
- `try / except / else / finally` permet de gérer les exceptions ; il faut capturer des exceptions précises.
- `raise` lève une exception ; on peut définir ses propres exceptions en héritant de `Exception`.
