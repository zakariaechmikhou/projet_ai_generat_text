---
subject: deep-learning
chapter: rnn-lstm
title: Réseaux récurrents (RNN, LSTM)
level: avance
concepts:
  - name: Données séquentielles
    description: Séquences où l'ordre compte (texte, séries temporelles, audio)
  - name: Réseau de neurones récurrent
    description: État caché transmis d'un pas de temps au suivant
  - name: Rétropropagation dans le temps
    description: Déroulement du réseau et difficultés sur les longues séquences
  - name: LSTM
    description: Cellule mémoire et portes d'oubli, d'entrée et de sortie
  - name: GRU
    description: Variante simplifiée du LSTM
  - name: Architectures séquence à séquence
    description: Encodeur-décodeur, RNN bidirectionnels et mécanisme d'attention
authoring: assiste-ia
reviewed: false
---

# Réseaux récurrents (RNN, LSTM)

## Les données séquentielles

Beaucoup de données sont des **séquences**, où l'**ordre des éléments** porte du sens :
- un **texte** est une suite de mots : « le chien mord l'homme » et « l'homme mord le chien » n'ont pas le même sens ;
- une **série temporelle** est une suite de mesures dans le temps (cours de bourse, température, consommation électrique) ;
- un signal **audio** est une suite d'échantillons sonores.

Un perceptron multicouche classique attend une entrée de **taille fixe** et ne tient pas compte de l'ordre. Les **réseaux de neurones récurrents** ont été conçus pour traiter des séquences de longueur variable en gardant une mémoire de ce qu'ils ont déjà vu.

## Le réseau de neurones récurrent (RNN)

Un **RNN** traite la séquence **un élément à la fois**. À chaque pas de temps t, il combine l'entrée courante xₜ avec un **état caché** hₜ₋₁ qui résume les éléments précédents :

**hₜ = tanh(Wₓ xₜ + Wₕ hₜ₋₁ + b)**

L'état caché joue le rôle de **mémoire**. Les **mêmes poids** (Wₓ, Wₕ, b) sont utilisés à chaque pas de temps : c'est le partage des poids dans le temps, qui permet de traiter des séquences de n'importe quelle longueur.

Selon la tâche, on utilise les sorties de différentes façons :
- **many-to-one** : une seule sortie à la fin (classer le sentiment d'une phrase) ;
- **many-to-many** (même longueur) : une sortie par élément (étiqueter chaque mot par sa catégorie grammaticale) ;
- **séquence à séquence** : une séquence en entrée, une autre de longueur différente en sortie (traduction).

## La rétropropagation dans le temps

Pour entraîner un RNN, on le **déroule** dans le temps : il devient un réseau profond avec une couche par pas de temps, toutes partageant les mêmes poids. On applique ensuite la rétropropagation sur ce réseau déroulé : c'est la **rétropropagation dans le temps** (*Backpropagation Through Time*, BPTT).

Sur de longues séquences, le gradient est multiplié de nombreuses fois par la même matrice Wₕ et par les dérivées de tanh. Il a donc tendance à :
- **s'évanouir** : le réseau n'arrive pas à apprendre les dépendances entre des éléments éloignés (par exemple, accorder un verbe avec un sujet placé vingt mots plus tôt) ;
- ou à **exploser** : l'entraînement devient instable (on limite alors la norme du gradient par *gradient clipping*).

Le RNN simple a donc une **mémoire à court terme** : en pratique, il exploite surtout les derniers éléments de la séquence.

## Le LSTM

Le **LSTM** (*Long Short-Term Memory*), proposé par Hochreiter et Schmidhuber en 1997, résout en grande partie le problème des dépendances longues. En plus de l'état caché hₜ, il possède une **cellule mémoire** cₜ, une sorte de « tapis roulant » qui transporte l'information à travers le temps avec peu de modifications.

Trois **portes**, qui sont des couches sigmoïdes produisant des valeurs entre 0 et 1, contrôlent le flux d'information :
- la **porte d'oubli** fₜ décide quelle part de l'ancienne mémoire conserver ;
- la **porte d'entrée** iₜ décide quelles nouvelles informations ajouter à la mémoire ;
- la **porte de sortie** oₜ décide quelle part de la mémoire exposer dans l'état caché.

Mise à jour de la cellule :

**cₜ = fₜ ⊙ cₜ₋₁ + iₜ ⊙ c̃ₜ**
**hₜ = oₜ ⊙ tanh(cₜ)**

où c̃ₜ est la nouvelle information candidate et ⊙ le produit élément par élément. Comme la mémoire est mise à jour par une **addition** plutôt que par des multiplications successives, le gradient peut circuler sur de longues distances sans s'évanouir.

```python
import torch.nn as nn

lstm = nn.LSTM(input_size=100, hidden_size=128, num_layers=2, batch_first=True)
output, (h_n, c_n) = lstm(x)   # x : (batch, longueur de séquence, 100)
```

## Le GRU

Le **GRU** (*Gated Recurrent Unit*, 2014) est une version simplifiée du LSTM. Il fusionne la cellule mémoire et l'état caché, et n'utilise que **deux portes** :
- une **porte de mise à jour**, qui joue à la fois le rôle des portes d'oubli et d'entrée ;
- une **porte de réinitialisation**, qui contrôle la part du passé utilisée pour calculer la nouvelle information.

Le GRU a moins de paramètres que le LSTM, s'entraîne plus vite et donne souvent des performances comparables. Le choix entre les deux se fait généralement de manière empirique.

## Architectures séquence à séquence et attention

**RNN bidirectionnel** : deux RNN lisent la séquence, l'un du début à la fin, l'autre de la fin au début, et leurs états sont combinés. Chaque élément est ainsi représenté avec son contexte **passé et futur**. C'est utile quand toute la séquence est disponible (classification, reconnaissance d'entités nommées), mais pas pour prédire en temps réel.

**Architecture encodeur-décodeur** (*seq2seq*) : un premier RNN, l'**encodeur**, lit la phrase source et la résume dans un vecteur ; un second RNN, le **décodeur**, génère la phrase cible mot par mot à partir de ce vecteur. Elle a été utilisée pour la traduction automatique.

Limite : résumer toute une phrase longue dans **un seul vecteur de taille fixe** fait perdre de l'information. Le **mécanisme d'attention** (Bahdanau, 2014) y remédie : à chaque mot généré, le décodeur calcule des poids indiquant quels mots de la phrase source sont les plus pertinents, et utilise une combinaison pondérée de tous les états de l'encodeur.

Le **Transformer** (2017) pousse cette idée à l'extrême : il supprime complètement la récurrence et repose uniquement sur l'attention. Il peut traiter tous les éléments d'une séquence **en parallèle**, ce qui le rend beaucoup plus rapide à entraîner que les RNN. Les Transformers ont largement remplacé les RNN et les LSTM en traitement du langage.

## Erreurs fréquentes

- **Utiliser un RNN simple pour des dépendances longues** : préférer LSTM ou GRU, ou un Transformer.
- **Mélanger les dimensions** : en PyTorch, l'entrée est par défaut (longueur, batch, features), sauf avec `batch_first=True`.
- **Oublier le gradient clipping** : risque d'explosion du gradient.
- **Utiliser un RNN bidirectionnel pour une prédiction en temps réel** : il a besoin de la suite de la séquence.
- **Mélanger aléatoirement une série temporelle** lors de la séparation train/test : fuite d'information du futur vers le passé.

## Résumé

- Les RNN traitent des séquences élément par élément grâce à un état caché qui sert de mémoire.
- La rétropropagation dans le temps souffre de gradients qui s'évanouissent ou explosent sur les longues séquences.
- Le LSTM utilise une cellule mémoire et trois portes (oubli, entrée, sortie) pour retenir l'information longtemps.
- Le GRU est une variante plus simple, à deux portes.
- Les architectures encodeur-décodeur et le mécanisme d'attention ont ouvert la voie aux Transformers, qui ont remplacé les RNN en NLP.
