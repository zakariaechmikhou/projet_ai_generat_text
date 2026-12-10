---
subject: deep-learning
chapter: retropropagation
title: Rétropropagation et optimisation
level: avance
concepts:
  - name: Rétropropagation du gradient
    description: Calcul des gradients par la règle de dérivation en chaîne
  - name: Boucle d'entraînement
    description: Époques, batchs, propagation avant et arrière, mise à jour
  - name: Optimiseurs
    description: SGD, momentum, RMSProp et Adam
  - name: Taux d'apprentissage
    description: Choix et planification du learning rate
  - name: Gradients qui s'évanouissent ou explosent
    description: Causes et solutions
  - name: Initialisation des poids
    description: Initialisations de Xavier et de He
authoring: assiste-ia
reviewed: false
---

# Rétropropagation et optimisation

## Le principe de l'entraînement

Entraîner un réseau de neurones consiste à trouver les poids et les biais qui **minimisent la fonction de perte** sur les données d'entraînement. Un réseau moderne peut avoir des millions, voire des milliards de paramètres : on ne peut pas résoudre ce problème de manière exacte.

On utilise la **descente de gradient** : on calcule le **gradient** de la perte par rapport à chaque paramètre (la direction dans laquelle la perte augmente le plus vite), puis on déplace chaque paramètre d'un petit pas dans la direction opposée :

**w ← w − η · ∂L/∂w**

où η est le **taux d'apprentissage**. Toute la difficulté est de calculer efficacement ces millions de dérivées : c'est le rôle de la **rétropropagation**.

## La rétropropagation du gradient

La **rétropropagation** (*backpropagation*), popularisée par Rumelhart, Hinton et Williams en 1986, calcule les gradients de la perte par rapport à tous les paramètres en **remontant le réseau de la sortie vers l'entrée**.

Elle repose sur la **règle de dérivation en chaîne**. Si la perte L dépend de a, qui dépend de z, qui dépend de w, alors :

**∂L/∂w = ∂L/∂a · ∂a/∂z · ∂z/∂w**

Déroulement :
1. **Propagation avant** : on calcule la sortie et la perte, en mémorisant les valeurs intermédiaires de chaque couche.
2. **Propagation arrière** : on calcule le gradient de la perte par rapport à la sortie, puis on le propage couche par couche vers l'entrée. Le gradient d'une couche se calcule à partir de celui de la couche suivante, ce qui évite de refaire les mêmes calculs.
3. On obtient ainsi ∂L/∂w pour **chaque** poids en un seul passage arrière, pour un coût comparable à celui de la propagation avant.

Les bibliothèques modernes (PyTorch, TensorFlow) font ce calcul automatiquement grâce à la **différentiation automatique** (*autograd*) : on définit seulement la propagation avant.

## La boucle d'entraînement

Vocabulaire :
- un **batch** (lot) est un petit groupe d'exemples traités ensemble (par exemple 32 ou 64) ;
- une **itération** est le traitement d'un batch suivi d'une mise à jour des poids ;
- une **époque** (*epoch*) est un passage complet sur toutes les données d'entraînement.

Boucle d'entraînement typique en PyTorch :

```python
import torch

optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = torch.nn.CrossEntropyLoss()

for epoch in range(10):
    model.train()
    for X_batch, y_batch in train_loader:
        optimizer.zero_grad()              # 1. remettre les gradients à zéro
        logits = model(X_batch)            # 2. propagation avant
        loss = loss_fn(logits, y_batch)    # 3. calcul de la perte
        loss.backward()                    # 4. rétropropagation : calcul des gradients
        optimizer.step()                   # 5. mise à jour des poids
```

Il faut remettre les gradients à zéro à chaque itération, car PyTorch les **accumule** par défaut. Après chaque époque, on évalue le modèle sur le jeu de validation (en mode `model.eval()` et sans calcul de gradient, avec `torch.no_grad()`) pour suivre le surapprentissage.

## Les optimiseurs

L'**optimiseur** définit la façon dont les gradients sont utilisés pour mettre à jour les poids.

- **SGD** (descente de gradient stochastique sur mini-batch) : la mise à jour de base, w ← w − η·g. Simple, mais lente dans les « ravins » de la fonction de perte.
- **SGD avec momentum** : accumule une moyenne des gradients passés, comme une bille qui prend de l'élan. Cela accélère la descente dans les directions constantes et amortit les oscillations.
- **RMSProp** : adapte le taux d'apprentissage de **chaque paramètre** en le divisant par une moyenne mobile du carré de ses gradients récents.
- **Adam** (*Adaptive Moment Estimation*) : combine le momentum et l'adaptation de RMSProp. C'est l'optimiseur **par défaut** dans de nombreux projets, car il converge vite avec peu de réglages (valeur courante : lr = 0,001).
- **AdamW** : variante d'Adam qui applique correctement la régularisation par décroissance des poids (*weight decay*). Elle est très utilisée pour entraîner et affiner les Transformers.

## Le taux d'apprentissage

Le **taux d'apprentissage** est souvent l'hyperparamètre le plus important :
- **trop grand** : la perte oscille ou **diverge** (elle augmente, voire devient `NaN`) ;
- **trop petit** : l'apprentissage est très lent et peut rester bloqué ;
- **bien choisi** : la perte diminue rapidement puis se stabilise.

On le fait souvent évoluer pendant l'entraînement avec un **planificateur** (*scheduler*) :
- **décroissance par paliers** : diviser le taux par 10 toutes les N époques ;
- **décroissance cosinus** : diminution progressive selon une courbe en cosinus ;
- **warmup** : commencer avec un taux très faible et l'augmenter pendant les premières itérations, ce qui stabilise le début de l'entraînement, notamment pour les Transformers.

Surveiller les **courbes de perte** d'entraînement et de validation est le meilleur moyen de diagnostiquer un mauvais taux d'apprentissage.

## Gradients qui s'évanouissent ou explosent

Pendant la rétropropagation, le gradient est un **produit** de nombreuses dérivées, une par couche.

- Si ces dérivées sont souvent **inférieures à 1** (cas de la sigmoïde, dont la dérivée vaut au plus 0,25), le gradient devient minuscule dans les premières couches : c'est le **gradient qui s'évanouit** (*vanishing gradient*). Ces couches n'apprennent presque plus.
- Si elles sont souvent **supérieures à 1**, le gradient devient énorme : c'est l'**explosion du gradient** (*exploding gradient*). L'entraînement devient instable.

Solutions :
- utiliser des activations comme **ReLU** au lieu de la sigmoïde dans les couches cachées ;
- une **initialisation adaptée** des poids ;
- la **normalisation par batch** (*batch normalization*) ou par couche (*layer normalization*) ;
- les **connexions résiduelles** (*skip connections*), qui ajoutent l'entrée d'un bloc à sa sortie et laissent le gradient circuler directement (réseaux ResNet, Transformers) ;
- l'**écrêtage du gradient** (*gradient clipping*), qui limite la norme du gradient, contre l'explosion ;
- pour les séquences, des architectures comme les **LSTM**.

## L'initialisation des poids

Les poids ne peuvent pas être initialisés tous à zéro : tous les neurones d'une couche calculeraient alors la même chose et recevraient le même gradient (problème de **symétrie**). On les initialise **aléatoirement**, avec une variance soigneusement choisie pour que l'amplitude des signaux reste stable d'une couche à l'autre.

- **Initialisation de Xavier (Glorot)** : variance ∝ 2 / (n_entrées + n_sorties), adaptée aux activations sigmoïde et tanh.
- **Initialisation de He** : variance ∝ 2 / n_entrées, adaptée à **ReLU**.

Les couches de PyTorch utilisent par défaut des initialisations raisonnables, ce qui explique qu'on ait rarement besoin de s'en occuper soi-même.

## Erreurs fréquentes

- **Oublier `optimizer.zero_grad()`** : les gradients s'accumulent d'une itération à l'autre.
- **Oublier `model.eval()` et `torch.no_grad()`** pendant l'évaluation : comportement incorrect du dropout et de la batch normalization, calculs inutiles.
- **Taux d'apprentissage trop élevé** : la perte devient `NaN`.
- **Ne surveiller que la perte d'entraînement** : on ne voit pas le surapprentissage.
- **Initialiser tous les poids à la même valeur**.

## Résumé

- L'entraînement minimise la perte par descente de gradient.
- La rétropropagation calcule tous les gradients en remontant le réseau grâce à la règle de dérivation en chaîne.
- Une itération = propagation avant, calcul de la perte, rétropropagation, mise à jour ; une époque = un passage sur toutes les données.
- Adam et AdamW sont les optimiseurs les plus utilisés ; le taux d'apprentissage est l'hyperparamètre clé.
- ReLU, bonne initialisation, normalisation et connexions résiduelles limitent les gradients qui s'évanouissent ou explosent.
