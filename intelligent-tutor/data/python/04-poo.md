---
subject: python
chapter: poo
title: Programmation orientée objet
level: intermediaire
concepts:
  - name: Classes et objets
    description: Définir une classe, créer des instances
  - name: Constructeur et attributs
    description: __init__, self, attributs d'instance et de classe
  - name: Méthodes
    description: Méthodes d'instance, de classe et statiques
  - name: Encapsulation
    description: Conventions de visibilité, propriétés
  - name: Héritage
    description: Classe parente, super(), redéfinition de méthodes
  - name: Polymorphisme
    description: Même interface, comportements différents
  - name: Méthodes spéciales
    description: __str__, __repr__, __eq__, __len__
authoring: assiste-ia
reviewed: false
---

# Programmation orientée objet

## Principe de la programmation orientée objet

La **programmation orientée objet (POO)** organise un programme autour d'**objets** qui regroupent des **données** (attributs) et des **comportements** (méthodes). Elle permet de modéliser des entités du monde réel (un étudiant, un compte bancaire, un modèle de Machine Learning).

Les quatre piliers de la POO sont :
1. l'**encapsulation** : regrouper les données et les méthodes qui les manipulent, et contrôler l'accès aux données ;
2. l'**abstraction** : exposer ce que fait un objet sans montrer comment il le fait ;
3. l'**héritage** : créer une classe à partir d'une autre pour réutiliser son code ;
4. le **polymorphisme** : utiliser des objets de classes différentes à travers une même interface.

En Python, tout est objet : un entier, une liste ou une fonction sont des objets.

## Classes et objets

Une **classe** est un modèle (un « plan ») qui décrit la structure et le comportement d'un type d'objet. Un **objet** (ou **instance**) est un exemplaire concret créé à partir de cette classe.

```python
class Etudiant:
    def __init__(self, nom, notes):
        self.nom = nom          # attribut d'instance
        self.notes = notes

    def moyenne(self):          # méthode d'instance
        return sum(self.notes) / len(self.notes)

sara = Etudiant("Sara", [15, 17])   # création d'une instance
ali = Etudiant("Ali", [11, 13])
sara.moyenne()                      # 16.0
ali.nom                             # 'Ali'
```

Chaque instance possède ses propres valeurs d'attributs : `sara` et `ali` sont deux objets distincts de la même classe. Par convention, les noms de classes s'écrivent en `CamelCase`.

## Constructeur, self et attributs

La méthode spéciale `__init__` est le **constructeur** (plus précisément l'initialiseur) : elle est appelée automatiquement à la création d'un objet pour initialiser ses attributs.

Le premier paramètre de chaque méthode d'instance, nommé `self` par convention, représente **l'objet courant**. Lors de l'appel `sara.moyenne()`, Python transmet automatiquement `sara` comme valeur de `self`.

**Attributs d'instance et attributs de classe** :

```python
class Etudiant:
    ecole = "EMSI"                 # attribut de classe : partagé par toutes les instances

    def __init__(self, nom):
        self.nom = nom             # attribut d'instance : propre à chaque objet

a, b = Etudiant("Sara"), Etudiant("Ali")
a.ecole, b.ecole                   # ('EMSI', 'EMSI')
```

Un attribut de classe est utile pour une valeur commune (constante, compteur d'instances). Il ne faut pas y stocker une liste modifiable destinée à chaque instance, car elle serait partagée par tous les objets.

## Méthodes d'instance, de classe et statiques

- Une **méthode d'instance** reçoit `self` et agit sur un objet précis.
- Une **méthode de classe**, décorée par `@classmethod`, reçoit la classe `cls` ; elle sert souvent de constructeur alternatif.
- Une **méthode statique**, décorée par `@staticmethod`, ne reçoit ni `self` ni `cls` ; c'est une fonction utilitaire rangée dans la classe.

```python
class Etudiant:
    def __init__(self, nom, age):
        self.nom, self.age = nom, age

    @classmethod
    def depuis_texte(cls, texte):          # "Sara;21"
        nom, age = texte.split(";")
        return cls(nom, int(age))

    @staticmethod
    def est_majeur(age):
        return age >= 18

e = Etudiant.depuis_texte("Sara;21")
Etudiant.est_majeur(17)   # False
```

## Encapsulation et propriétés

Python n'a pas de mots-clés `private` ou `public` comme Java. On utilise des **conventions** :
- `nom` : attribut public ;
- `_nom` : attribut « interne », à ne pas utiliser en dehors de la classe (convention) ;
- `__nom` : le nom est modifié par Python (*name mangling*) pour limiter les accès accidentels depuis l'extérieur ou les sous-classes.

Une **propriété** (`@property`) permet de contrôler l'accès à un attribut tout en gardant une syntaxe simple, par exemple pour valider une valeur :

```python
class Note:
    def __init__(self, valeur):
        self.valeur = valeur        # passe par le setter

    @property
    def valeur(self):
        return self._valeur

    @valeur.setter
    def valeur(self, v):
        if not 0 <= v <= 20:
            raise ValueError("La note doit être entre 0 et 20")
        self._valeur = v

n = Note(15)
n.valeur = 25    # ValueError
```

## Héritage

L'**héritage** permet de créer une **classe enfant** (sous-classe) qui reprend les attributs et méthodes d'une **classe parente**, puis les complète ou les modifie. Il exprime une relation « est un » : un étudiant boursier **est un** étudiant.

```python
class Personne:
    def __init__(self, nom):
        self.nom = nom

    def presenter(self):
        return f"Je suis {self.nom}"

class Etudiant(Personne):
    def __init__(self, nom, filiere):
        super().__init__(nom)       # appelle le constructeur du parent
        self.filiere = filiere

    def presenter(self):            # redéfinition (override)
        return f"{super().presenter()}, étudiant en {self.filiere}"

Etudiant("Sara", "IA").presenter()   # 'Je suis Sara, étudiant en IA'
```

- `super()` donne accès aux méthodes de la classe parente.
- Une **redéfinition** remplace le comportement d'une méthode héritée.
- `isinstance(obj, Classe)` teste si un objet est une instance d'une classe ou de ses sous-classes ; `issubclass(A, B)` teste la relation entre classes.

Python autorise l'héritage multiple ; l'ordre de recherche des méthodes est alors défini par le **MRO** (*Method Resolution Order*), consultable avec `Classe.__mro__`.

## Polymorphisme

Le **polymorphisme** permet d'appeler la même méthode sur des objets de classes différentes, chacun réagissant à sa manière.

```python
class Forme:
    def aire(self):
        raise NotImplementedError

class Carre(Forme):
    def __init__(self, c):
        self.c = c
    def aire(self):
        return self.c ** 2

class Cercle(Forme):
    def __init__(self, r):
        self.r = r
    def aire(self):
        return 3.14159 * self.r ** 2

for forme in [Carre(2), Cercle(1)]:
    print(forme.aire())    # chaque objet utilise sa propre méthode aire()
```

Python pratique aussi le **duck typing** (« si ça marche comme un canard… ») : ce qui compte est qu'un objet possède la méthode appelée, pas sa classe exacte. Le module `abc` permet de définir des **classes abstraites** qui obligent les sous-classes à implémenter certaines méthodes.

## Méthodes spéciales

Les **méthodes spéciales** (ou *dunder methods*, entourées de doubles tirets bas) permettent à un objet de s'intégrer aux opérations natives de Python.

| Méthode | Déclenchée par |
|---------|----------------|
| `__init__` | Création de l'objet |
| `__str__` | `print(obj)`, `str(obj)` : affichage lisible |
| `__repr__` | Représentation technique, utilisée dans la console |
| `__eq__` | `obj1 == obj2` |
| `__lt__` | `obj1 < obj2` (permet le tri) |
| `__len__` | `len(obj)` |
| `__add__` | `obj1 + obj2` |

```python
class Etudiant:
    def __init__(self, nom, moyenne):
        self.nom, self.moyenne = nom, moyenne

    def __str__(self):
        return f"{self.nom} ({self.moyenne}/20)"

    def __lt__(self, autre):
        return self.moyenne < autre.moyenne

classe = [Etudiant("Sara", 16), Etudiant("Ali", 12)]
print(min(classe))   # Ali (12/20)
```

Le module `dataclasses` génère automatiquement `__init__`, `__repr__` et `__eq__` pour les classes qui servent surtout à stocker des données (`@dataclass`).

## Erreurs fréquentes

- **Oublier `self`** dans la définition d'une méthode → `TypeError: ... takes 0 positional arguments but 1 was given`.
- **Oublier `self.`** devant un attribut : on crée une variable locale au lieu d'un attribut.
- **Oublier d'appeler `super().__init__()`** dans une sous-classe : les attributs du parent ne sont pas initialisés.
- **Liste modifiable en attribut de classe** : partagée par toutes les instances.
- **Confondre classe et instance** : `Etudiant.moyenne()` sans objet ne fonctionne pas.

## Résumé

- Une classe est un modèle, un objet est une instance de ce modèle.
- `__init__` initialise les attributs ; `self` désigne l'objet courant.
- L'encapsulation repose sur des conventions (`_attribut`) et les propriétés (`@property`).
- L'héritage réutilise le code d'une classe parente ; `super()` appelle ses méthodes.
- Le polymorphisme permet de traiter des objets différents à travers une même méthode.
- Les méthodes spéciales intègrent les objets aux opérations natives (`print`, `==`, `<`, `len`).
