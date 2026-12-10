---
subject: deep-learning
chapter: reseaux-neurones
title: Réseaux de neurones et perceptron
level: intermediaire
concepts:
  - name: Neurone artificiel
    description: Somme pondérée des entrées, biais et fonction d'activation
  - name: Perceptron
    description: Premier modèle de neurone et ses limites
  - name: Fonctions d'activation
    description: Sigmoïde, tanh, ReLU et softmax
  - name: Perceptron multicouche
    description: Couches d'entrée, cachées et de sortie
  - name: Propagation avant
    description: Calcul de la sortie couche par couche
  - name: Fonctions de perte
    description: MSE et entropie croisée selon la tâche
authoring: assiste-ia
reviewed: false
---

# Réseaux de neurones et perceptron

## Du Machine Learning au Deep Learning

Le **Deep Learning** (apprentissage profond) est une famille de méthodes de Machine Learning fondées sur des **réseaux de neurones artificiels** comportant de nombreuses couches. Sa force principale est l'**apprentissage de représentations** : au lieu de concevoir les features à la main, le réseau apprend lui-même, couche après couche, des représentations de plus en plus abstraites des données (pour une image : des contours, puis des formes, puis des objets).

Le Deep Learning s'est imposé à partir des années 2010 grâce à trois facteurs : de **grands volumes de données**, la puissance de calcul des **GPU**, et des avancées algorithmiques (fonction ReLU, meilleures initialisations, régularisation). Il domine aujourd'hui la vision par ordinateur, la reconnaissance de la parole et le traitement du langage naturel.

## Le neurone artificiel

Un **neurone artificiel** reçoit des entrées x₁, …, xₙ, calcule leur **somme pondérée** à laquelle il ajoute un **biais**, puis applique une **fonction d'activation** :

**z = w₁x₁ + w₂x₂ + … + wₙxₙ + b**
**a = f(z)**

- Les **poids** wᵢ indiquent l'importance de chaque entrée.
- Le **biais** b permet de décaler le seuil d'activation.
- La **fonction d'activation** f introduit une **non-linéarité**.

Les poids et les biais sont les **paramètres** du réseau : ce sont eux que l'entraînement ajuste.

## Le perceptron

Le **perceptron**, proposé par Frank Rosenblatt en 1958, est le premier modèle de neurone artificiel capable d'apprendre. Il utilise une fonction d'activation en **marche** (seuil) : il renvoie 1 si z ≥ 0, et 0 sinon. C'est un classifieur binaire linéaire.

Sa règle d'apprentissage est simple : pour chaque exemple mal classé, on ajuste les poids dans la direction qui corrige l'erreur :

**wᵢ ← wᵢ + η (y − ŷ) xᵢ**

où η est le taux d'apprentissage.

**Limite fondamentale** : un perceptron seul ne peut séparer que des classes **linéairement séparables**. Il ne peut pas apprendre la fonction **XOR** (ou exclusif), dont les classes ne sont pas séparables par une droite. Cette limite, mise en évidence par Minsky et Papert en 1969, a été surmontée en **empilant plusieurs couches** de neurones.

## Les fonctions d'activation

Sans fonction d'activation non linéaire, un empilement de couches resterait une simple fonction linéaire, quel que soit le nombre de couches. La non-linéarité est donc indispensable.

| Fonction | Formule | Sortie | Usage |
|----------|---------|--------|-------|
| **Sigmoïde** | 1 / (1 + e⁻ᶻ) | ]0, 1[ | Sortie d'une classification binaire |
| **Tanh** | (eᶻ − e⁻ᶻ) / (eᶻ + e⁻ᶻ) | ]−1, 1[ | Couches cachées (anciens réseaux, RNN) |
| **ReLU** | max(0, z) | [0, +∞[ | **Choix par défaut** des couches cachées |
| **Softmax** | eᶻⁱ / Σ eᶻʲ | Probabilités dont la somme vaut 1 | Sortie d'une classification multiclasse |

La sigmoïde et tanh **saturent** pour les grandes valeurs de |z| : leur dérivée devient presque nulle, ce qui ralentit l'apprentissage des réseaux profonds (problème du **gradient qui s'évanouit**). La **ReLU** ne sature pas pour z > 0 et se calcule très vite, ce qui explique son succès. Elle a un défaut : un neurone dont z reste négatif ne s'active plus et n'apprend plus (« neurone mort ») ; des variantes comme **Leaky ReLU** ou **GELU** (utilisée dans les Transformers) corrigent ce problème.

## Le perceptron multicouche

Un **perceptron multicouche** (MLP, *Multi-Layer Perceptron*) est composé de :
- une **couche d'entrée**, qui reçoit les features ;
- une ou plusieurs **couches cachées**, où chaque neurone est connecté à tous les neurones de la couche précédente (couches **denses** ou *fully connected*) ;
- une **couche de sortie**, dont la forme dépend de la tâche.

| Tâche | Couche de sortie | Fonction de perte |
|-------|------------------|-------------------|
| Régression | 1 neurone, activation linéaire | MSE |
| Classification binaire | 1 neurone, sigmoïde | Entropie croisée binaire |
| Classification multiclasse (K classes) | K neurones, softmax | Entropie croisée catégorielle |

Le **théorème d'approximation universelle** affirme qu'un réseau avec une seule couche cachée suffisamment large peut approximer n'importe quelle fonction continue. En pratique, des réseaux **profonds** (plusieurs couches) apprennent les mêmes fonctions avec beaucoup moins de neurones et généralisent mieux.

Le nombre de paramètres d'une couche dense reliant n entrées à m neurones est **n × m + m** (poids plus biais).

## La propagation avant

La **propagation avant** (*forward pass*) calcule la sortie du réseau couche par couche. Sous forme matricielle, pour la couche l :

**Z⁽ˡ⁾ = A⁽ˡ⁻¹⁾ W⁽ˡ⁾ + b⁽ˡ⁾**
**A⁽ˡ⁾ = f(Z⁽ˡ⁾)**

où A⁽⁰⁾ = X est la matrice des entrées. Le calcul matriciel permet de traiter un **lot** (*batch*) d'exemples en une seule opération, ce que les GPU font très efficacement.

Exemple d'un MLP avec PyTorch :

```python
import torch.nn as nn

model = nn.Sequential(
    nn.Linear(20, 64),   # 20 features → 64 neurones cachés
    nn.ReLU(),
    nn.Linear(64, 32),
    nn.ReLU(),
    nn.Linear(32, 3),    # 3 classes (la softmax est incluse dans la perte CrossEntropyLoss)
)
```

## Les fonctions de perte

La **fonction de perte** mesure l'écart entre les prédictions du réseau et les valeurs attendues. L'entraînement consiste à la **minimiser**.

- **Erreur quadratique moyenne (MSE)** pour la régression : (1/n) Σ (yᵢ − ŷᵢ)².
- **Entropie croisée binaire** pour la classification binaire : −[y log(p) + (1 − y) log(1 − p)].
- **Entropie croisée catégorielle** pour la classification multiclasse : −Σₖ yₖ log(pₖ), où yₖ vaut 1 pour la vraie classe et 0 sinon.

L'entropie croisée pénalise très fortement une prédiction **confiante mais fausse**, ce qui donne des gradients utiles pour apprendre. Utiliser la MSE pour une classification avec une sigmoïde ralentit l'apprentissage.

## Erreurs fréquentes

- **Oublier les fonctions d'activation** entre les couches : le réseau reste linéaire.
- **Utiliser une sigmoïde dans toutes les couches cachées** d'un réseau profond : gradients qui s'évanouissent ; préférer ReLU.
- **Appliquer une softmax puis `CrossEntropyLoss` en PyTorch** : cette perte attend des scores bruts (*logits*) et applique déjà la softmax.
- **Mauvaise couche de sortie** pour la tâche (softmax pour une régression, par exemple).
- **Ne pas normaliser les entrées** : l'apprentissage est plus lent et instable.

## Résumé

- Un neurone calcule une somme pondérée plus un biais, puis applique une activation non linéaire.
- Le perceptron est un classifieur linéaire qui ne peut pas apprendre XOR.
- Empiler des couches avec des activations non linéaires (MLP) permet d'apprendre des fonctions complexes.
- ReLU est l'activation par défaut des couches cachées ; sigmoïde et softmax servent en sortie de classification.
- La propagation avant calcule la sortie couche par couche ; la fonction de perte (MSE, entropie croisée) mesure l'erreur à minimiser.
