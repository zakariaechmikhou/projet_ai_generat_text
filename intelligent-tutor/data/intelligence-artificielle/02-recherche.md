---
subject: intelligence-artificielle
chapter: recherche
title: Résolution de problèmes par recherche
level: intermediaire
concepts:
  - name: Formulation d'un problème de recherche
    description: États, actions, état initial, but et coût
  - name: Recherche non informée
    description: Parcours en largeur, en profondeur et à coût uniforme
  - name: Recherche informée et heuristiques
    description: Fonction heuristique, recherche gloutonne
  - name: Algorithme A*
    description: f(n) = g(n) + h(n), admissibilité et optimalité
  - name: Recherche locale
    description: Hill climbing et recuit simulé
  - name: Recherche adversariale
    description: Minimax et élagage alpha-bêta
authoring: assiste-ia
reviewed: false
---

# Résolution de problèmes par recherche

## Formuler un problème de recherche

De nombreux problèmes d'IA peuvent être vus comme la recherche d'une **suite d'actions** permettant de passer d'une situation initiale à une situation désirée : trouver un itinéraire, résoudre un taquin, planifier des tâches.

Un **problème de recherche** se définit par :
- un **espace d'états** : l'ensemble des situations possibles ;
- un **état initial** ;
- des **actions** possibles dans chaque état ;
- un **modèle de transition** : l'état obtenu en appliquant une action ;
- un **test de but** : savoir si un état est une solution ;
- un **coût** associé à chaque action.

Une **solution** est une suite d'actions menant de l'état initial à un état but. Une solution **optimale** est une solution de coût minimal.

Exemple, l'itinéraire : les états sont les villes, les actions sont les routes entre villes voisines, le coût est la distance, le but est la ville d'arrivée.

L'exploration se représente par un **arbre de recherche** : la racine est l'état initial, et **développer** un nœud consiste à générer ses successeurs. L'ensemble des nœuds générés mais pas encore développés s'appelle la **frontière**. Les algorithmes se distinguent par l'**ordre** dans lequel ils développent les nœuds de la frontière.

## Critères d'évaluation des algorithmes

On compare les algorithmes de recherche selon quatre critères :
- **complétude** : l'algorithme trouve-t-il une solution quand il en existe une ?
- **optimalité** : trouve-t-il la solution de coût minimal ?
- **complexité en temps** : combien de nœuds sont générés ?
- **complexité en espace** : combien de nœuds doivent être gardés en mémoire ?

Ces complexités s'expriment en fonction du **facteur de branchement** b (nombre moyen de successeurs d'un nœud) et de la **profondeur** d de la solution la moins profonde.

## La recherche non informée

Une recherche **non informée** (ou aveugle) n'utilise aucune connaissance sur la proximité du but : elle explore systématiquement.

**Parcours en largeur** (BFS, *Breadth-First Search*) : développe d'abord tous les nœuds de profondeur 1, puis ceux de profondeur 2, etc. La frontière est une **file** (premier entré, premier sorti).
- Complet ; optimal si toutes les actions ont le même coût.
- Coût mémoire très élevé : O(b^d).

**Parcours en profondeur** (DFS, *Depth-First Search*) : descend le plus loin possible dans une branche avant de revenir en arrière. La frontière est une **pile** (dernier entré, premier sorti).
- Peu gourmand en mémoire : O(b·m), m étant la profondeur maximale.
- Non optimal, et non complet dans un espace infini ou avec des cycles.

**Approfondissement itératif** : effectue des parcours en profondeur limités à une profondeur 1, puis 2, puis 3… Il combine la faible mémoire du DFS et la complétude du BFS.

**Recherche à coût uniforme** (algorithme de Dijkstra) : développe toujours le nœud dont le **coût cumulé** g(n) depuis le départ est le plus faible. La frontière est une **file de priorité**. Elle est optimale quels que soient les coûts (positifs) des actions.

```python
from collections import deque

def bfs(depart, but, voisins):
    frontiere, parents = deque([depart]), {depart: None}
    while frontiere:
        etat = frontiere.popleft()
        if etat == but:
            chemin = []
            while etat is not None:
                chemin.append(etat)
                etat = parents[etat]
            return chemin[::-1]
        for v in voisins(etat):
            if v not in parents:           # évite de revisiter un état
                parents[v] = etat
                frontiere.append(v)
    return None
```

## La recherche informée et les heuristiques

Une recherche **informée** utilise une **heuristique** h(n) : une estimation du coût restant pour aller du nœud n jusqu'au but. Pour un itinéraire, une heuristique naturelle est la **distance à vol d'oiseau** jusqu'à la destination.

**Recherche gloutonne** (*greedy best-first*) : développe toujours le nœud qui **semble** le plus proche du but, c'est-à-dire celui de plus petit h(n). Elle est souvent rapide, mais **non optimale** : elle peut s'engager dans un chemin qui paraît bon au début mais s'avère long.

## L'algorithme A*

**A*** (« A étoile », 1968) est l'algorithme de recherche informée le plus connu. Il développe le nœud de plus petite valeur :

**f(n) = g(n) + h(n)**

- **g(n)** est le coût réel du chemin depuis le départ jusqu'à n ;
- **h(n)** est l'estimation heuristique du coût de n jusqu'au but ;
- **f(n)** estime donc le coût total d'une solution passant par n.

Propriétés :
- une heuristique est **admissible** si elle ne **surestime jamais** le coût réel restant (la distance à vol d'oiseau est admissible, car aucune route n'est plus courte que la ligne droite) ;
- avec une heuristique admissible, **A* est optimal** (dans sa version en arbre ; en graphe, on demande une heuristique **cohérente**) ;
- plus l'heuristique est proche du coût réel, moins A* développe de nœuds ;
- avec h(n) = 0, A* devient la recherche à coût uniforme.

A* est utilisé dans les GPS, les jeux vidéo (déplacement des personnages) et la robotique. Sa principale limite est la **mémoire**, puisqu'il garde tous les nœuds de la frontière.

## La recherche locale

Pour certains problèmes, seul l'**état final** compte, pas le chemin pour y arriver : placer 8 reines sur un échiquier sans qu'elles se menacent, construire un emploi du temps, optimiser des paramètres. La **recherche locale** part d'un état complet et l'**améliore** progressivement en passant à des états voisins. Elle utilise très peu de mémoire.

**Hill climbing** (escalade) : on passe au voisin qui améliore le plus la fonction objectif, et on s'arrête quand aucun voisin n'est meilleur. Problème : l'algorithme peut rester bloqué sur un **maximum local**, un plateau ou une crête. On le relance souvent depuis plusieurs points de départ aléatoires.

**Recuit simulé** (*simulated annealing*) : on accepte parfois un voisin **moins bon**, avec une probabilité qui dépend d'une « **température** » diminuant au fil du temps. Au début, l'algorithme explore largement ; à la fin, il se comporte comme le hill climbing. Cela permet d'échapper aux maxima locaux.

Les **algorithmes génétiques** font évoluer une population de solutions par sélection, croisement et mutation. La descente de gradient utilisée pour entraîner les réseaux de neurones est elle aussi une forme de recherche locale, dans un espace continu.

## La recherche adversariale

Dans les **jeux à deux joueurs** à somme nulle (échecs, morpion, go), il faut tenir compte de l'adversaire, qui cherche à nous faire perdre.

L'algorithme **Minimax** explore l'arbre des coups possibles :
- le joueur **MAX** (nous) choisit le coup qui **maximise** la valeur ;
- le joueur **MIN** (l'adversaire) choisit le coup qui la **minimise** ;
- les valeurs des positions finales (gagné, perdu, nul) remontent dans l'arbre en alternant max et min.

Minimax donne le meilleur coup contre un adversaire qui joue parfaitement, mais l'arbre est gigantesque (environ 35 coups possibles par position aux échecs). On utilise donc :
- l'**élagage alpha-bêta**, qui ne développe pas les branches dont on sait déjà qu'elles ne changeront pas la décision ; le résultat est identique à Minimax, mais beaucoup plus rapide ;
- une **profondeur limitée** et une **fonction d'évaluation** qui estime la valeur d'une position non terminale (matériel, position des pièces).

Pour le go, dont l'arbre est encore plus vaste, AlphaGo a combiné la **recherche arborescente Monte-Carlo** (MCTS) avec des réseaux de neurones qui évaluent les positions et suggèrent les coups.

## Erreurs fréquentes

- **Oublier de mémoriser les états visités** : l'algorithme tourne en rond dans les graphes avec cycles.
- **Utiliser une heuristique qui surestime le coût** : A* perd sa garantie d'optimalité.
- **Confondre g(n) et h(n)** : coût réel déjà parcouru contre estimation du coût restant.
- **Croire que le parcours en largeur est optimal avec des coûts différents** : il faut la recherche à coût uniforme.
- **Penser que le hill climbing trouve toujours l'optimum global**.

## Résumé

- Un problème de recherche se définit par des états, des actions, un état initial, un test de but et des coûts.
- Les algorithmes sont évalués selon leur complétude, leur optimalité et leurs complexités en temps et en espace.
- BFS, DFS, approfondissement itératif et coût uniforme sont des recherches non informées.
- A* utilise f(n) = g(n) + h(n) et est optimal avec une heuristique admissible.
- La recherche locale (hill climbing, recuit simulé) améliore un état complet.
- Minimax et l'élagage alpha-bêta traitent les jeux à deux joueurs.
