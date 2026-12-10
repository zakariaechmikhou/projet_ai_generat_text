---
subject: intelligence-artificielle
chapter: logique
title: Représentation des connaissances et logique
level: intermediaire
concepts:
  - name: Base de connaissances
    description: Représenter des faits et des règles pour raisonner
  - name: Logique propositionnelle
    description: Propositions, connecteurs, tables de vérité
  - name: Inférence logique
    description: Modus ponens, chaînage avant et arrière
  - name: Logique du premier ordre
    description: Prédicats, variables et quantificateurs
  - name: Systèmes experts
    description: Base de faits, base de règles et moteur d'inférence
  - name: Ontologies et graphes de connaissances
    description: Représenter des concepts et leurs relations
authoring: assiste-ia
reviewed: false
---

# Représentation des connaissances et logique

## Représenter des connaissances

Pour raisonner, un système d'IA a besoin de **connaissances** représentées sous une forme qu'il peut manipuler. Une **base de connaissances** contient :
- des **faits** : « Sara est étudiante », « le chapitre 3 porte sur la classification » ;
- des **règles** : « si un étudiant a moins de 10 à un chapitre, alors il doit le réviser ».

Un **moteur d'inférence** applique les règles aux faits pour en **déduire** de nouveaux faits. Cette approche, au cœur de l'**IA symbolique**, a l'avantage d'être **explicable** : on peut retracer exactement la chaîne de raisonnement qui conduit à une conclusion.

Les principaux formalismes de représentation sont la **logique** (propositionnelle et du premier ordre), les **règles de production**, les **réseaux sémantiques**, les **ontologies** et les **graphes de connaissances**.

## La logique propositionnelle

La **logique propositionnelle** manipule des **propositions** : des affirmations qui sont soit **vraies**, soit **fausses** (P : « il pleut », Q : « la route est mouillée »).

On les combine avec des **connecteurs logiques** :

| Connecteur | Symbole | Lecture | Vrai quand… |
|------------|---------|---------|-------------|
| Négation | ¬P | non P | P est faux |
| Conjonction | P ∧ Q | P et Q | P et Q sont vrais |
| Disjonction | P ∨ Q | P ou Q | au moins l'un est vrai |
| Implication | P → Q | si P alors Q | sauf si P est vrai et Q faux |
| Équivalence | P ↔ Q | P si et seulement si Q | P et Q ont la même valeur |

**Table de vérité de l'implication** :

| P | Q | P → Q |
|---|---|-------|
| V | V | V |
| V | F | **F** |
| F | V | V |
| F | F | V |

L'implication n'est fausse que si la condition est vraie et la conclusion fausse. Quand P est faux, P → Q est vraie quelle que soit Q.

Vocabulaire :
- une formule est une **tautologie** si elle est vraie dans tous les cas (P ∨ ¬P) ;
- elle est **contradictoire** si elle est toujours fausse (P ∧ ¬P) ;
- elle est **satisfiable** s'il existe au moins une affectation qui la rend vraie.

Lois utiles : **lois de De Morgan** ¬(P ∧ Q) ≡ ¬P ∨ ¬Q et ¬(P ∨ Q) ≡ ¬P ∧ ¬Q ; **contraposée** : P → Q ≡ ¬Q → ¬P.

## L'inférence logique

L'**inférence** consiste à déduire de nouvelles connaissances à partir de celles qu'on possède. Une conclusion est une **conséquence logique** d'une base de connaissances si elle est vraie dans toutes les situations où la base est vraie.

Règles d'inférence classiques :
- **Modus ponens** : de P et de P → Q, on déduit Q. (« Il pleut » et « s'il pleut, la route est mouillée » donnent « la route est mouillée ».)
- **Modus tollens** : de ¬Q et de P → Q, on déduit ¬P.
- **Résolution** : de P ∨ Q et de ¬P ∨ R, on déduit Q ∨ R. C'est la base des démonstrateurs automatiques, qui prouvent une conclusion en montrant que sa négation mène à une contradiction.

Deux stratégies de raisonnement avec des règles « si … alors … » :
- le **chaînage avant** part des **faits** connus et applique les règles pour produire de nouveaux faits, jusqu'à atteindre le but ou ne plus rien pouvoir déduire. Il est **guidé par les données** ;
- le **chaînage arrière** part du **but** à démontrer et cherche les règles qui permettent de le conclure, puis tente de démontrer leurs conditions, récursivement. Il est **guidé par le but** et c'est le principe du langage **Prolog**.

```python
faits = {"note_chapitre_faible", "exercices_peu_nombreux"}
regles = [
    ({"note_chapitre_faible"}, "chapitre_a_reviser"),
    ({"chapitre_a_reviser", "exercices_peu_nombreux"}, "recommander_exercices"),
]

# Chaînage avant : appliquer les règles tant qu'elles produisent de nouveaux faits
nouveau = True
while nouveau:
    nouveau = False
    for conditions, conclusion in regles:
        if conditions <= faits and conclusion not in faits:
            faits.add(conclusion)
            nouveau = True
# faits contient maintenant "chapitre_a_reviser" et "recommander_exercices"
```

## La logique du premier ordre

La logique propositionnelle ne permet pas d'exprimer des généralités : il faudrait une proposition distincte pour chaque étudiant. La **logique du premier ordre** (ou logique des prédicats) ajoute :
- des **objets** (ou constantes) : Sara, Ali, Python ;
- des **prédicats**, qui expriment des propriétés ou des relations : Etudiant(Sara), Suit(Sara, Python) ;
- des **fonctions** : Enseignant(Python) ;
- des **variables** : x, y ;
- des **quantificateurs** :
  - **∀** (universel, « pour tout ») : ∀x Etudiant(x) → Inscrit(x) signifie « tout étudiant est inscrit » ;
  - **∃** (existentiel, « il existe ») : ∃x Etudiant(x) ∧ Suit(x, NLP) signifie « au moins un étudiant suit le NLP ».

Exemple de raisonnement : de ∀x Humain(x) → Mortel(x) et de Humain(Socrate), on déduit Mortel(Socrate).

La logique du premier ordre est beaucoup plus expressive que la logique propositionnelle, mais le raisonnement y est plus coûteux, et il n'existe pas d'algorithme qui décide toujours en un temps fini si une formule quelconque est une conséquence logique d'une base (la logique du premier ordre est seulement **semi-décidable**).

## Les systèmes experts

Un **système expert** est un programme qui reproduit le raisonnement d'un **expert humain** dans un domaine précis. Il comprend :
- une **base de faits** : les informations sur le cas étudié ;
- une **base de règles** : les connaissances de l'expert, sous forme de règles « si … alors … » ;
- un **moteur d'inférence** : il applique les règles par chaînage avant ou arrière ;
- souvent un **module d'explication** qui justifie les conclusions (« j'ai conclu X parce que A et B »).

Exemple historique : **MYCIN** (années 1970), qui aidait au diagnostic des infections bactériennes et au choix des antibiotiques, avec des facteurs de certitude.

Avantages : raisonnement transparent, connaissances modifiables sans reprogrammer le moteur. Limites : l'**acquisition des connaissances** auprès des experts est longue et difficile, les bases de règles deviennent difficiles à maintenir, et le système échoue face aux situations non prévues par les règles.

Des règles explicites restent très utilisées en pratique, par exemple pour encoder des contraintes métier ou pour des **recommandations par règles** simples avant de passer à un modèle de Machine Learning.

## Ontologies et graphes de connaissances

Une **ontologie** décrit formellement les **concepts** d'un domaine, leurs **propriétés** et les **relations** entre eux : relation de spécialisation (« un CNN **est un** réseau de neurones »), de composition (« un chapitre **fait partie d'**une matière »), de prérequis (« la rétropropagation **nécessite** les dérivées »). Les standards du Web sémantique (RDF, OWL) permettent de les représenter et de raisonner dessus.

Un **graphe de connaissances** représente des connaissances sous forme de **triplets** (sujet, relation, objet) : (Transformer, utilise, attention), (BERT, est_un, Transformer). Les grands moteurs de recherche utilisent des graphes de connaissances pour répondre directement à certaines questions.

En éducation, un graphe des **notions** et de leurs **prérequis** permet de recommander à un étudiant de revoir une notion de base avant d'aborder une notion avancée.

## Erreurs fréquentes

- **Se tromper sur l'implication** : P → Q est vraie quand P est faux.
- **Confondre P → Q et sa réciproque Q → P** : « s'il pleut, la route est mouillée » n'implique pas « si la route est mouillée, il pleut ».
- **Mal placer les quantificateurs** : ∀x ∃y Aime(x, y) (chacun aime quelqu'un) n'est pas ∃y ∀x Aime(x, y) (il existe quelqu'un que tout le monde aime).
- **Confondre chaînage avant (des faits vers le but) et chaînage arrière (du but vers les faits)**.
- **Croire que l'IA symbolique est dépassée** : elle reste utile pour l'explicabilité et les contraintes métier.

## Résumé

- Une base de connaissances contient des faits et des règles ; un moteur d'inférence en déduit de nouveaux faits.
- La logique propositionnelle combine des propositions vraies ou fausses avec des connecteurs (¬, ∧, ∨, →, ↔).
- Le modus ponens et la résolution sont des règles d'inférence ; le chaînage avant part des faits, le chaînage arrière part du but.
- La logique du premier ordre ajoute objets, prédicats, variables et quantificateurs (∀, ∃).
- Un système expert combine base de faits, base de règles et moteur d'inférence.
- Les ontologies et graphes de connaissances représentent des concepts et leurs relations.
