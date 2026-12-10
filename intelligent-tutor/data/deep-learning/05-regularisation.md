---
subject: deep-learning
chapter: regularisation
title: Régularisation et bonnes pratiques
level: avance
concepts:
  - name: Diagnostic par les courbes d'apprentissage
    description: Lire les courbes de perte pour détecter le surapprentissage
  - name: Régularisation L2 et weight decay
    description: Pénaliser les poids élevés
  - name: Dropout
    description: Désactiver aléatoirement des neurones pendant l'entraînement
  - name: Early stopping
    description: Arrêter l'entraînement quand la validation ne progresse plus
  - name: Normalisation par batch et par couche
    description: Batch normalization et layer normalization
  - name: Méthodologie d'entraînement
    description: Bonnes pratiques pour entraîner et reproduire un réseau
authoring: assiste-ia
reviewed: false
---

# Régularisation et bonnes pratiques

## Pourquoi régulariser ?

Les réseaux de neurones profonds ont énormément de paramètres : ils peuvent facilement **apprendre par cœur** les données d'entraînement, y compris leur bruit. On parle de **surapprentissage** : le modèle est excellent sur les données d'entraînement mais généralise mal à de nouvelles données.

La **régularisation** regroupe les techniques qui limitent le surapprentissage et améliorent la **généralisation**, en contraignant le modèle ou en perturbant son apprentissage. La solution la plus efficace reste souvent d'obtenir **plus de données**, réelles ou augmentées.

## Diagnostic par les courbes d'apprentissage

On trace la **perte d'entraînement** et la **perte de validation** à chaque époque :

- les deux pertes **diminuent ensemble** et restent proches : l'apprentissage se passe bien ;
- la perte d'entraînement continue de baisser alors que la perte de validation **remonte** : c'est le **surapprentissage** ;
- les deux pertes restent **élevées** : c'est le **sous-apprentissage**, le modèle est trop simple ou mal entraîné (taux d'apprentissage inadapté, pas assez d'époques) ;
- la perte oscille fortement ou devient `NaN` : le taux d'apprentissage est probablement trop élevé.

Ce diagnostic oriente la suite : régulariser en cas de surapprentissage, augmenter la capacité du modèle ou entraîner plus longtemps en cas de sous-apprentissage.

## Régularisation L2 et weight decay

La **régularisation L2** ajoute à la perte une pénalité proportionnelle à la somme des carrés des poids :

**L_total = L + λ Σ w²**

Elle pousse le réseau à garder des **poids petits**, ce qui donne une fonction plus lisse et moins sensible aux détails du bruit. L'hyperparamètre λ contrôle la force de la pénalité.

En pratique, on l'applique sous forme de **weight decay** (décroissance des poids), en réduisant légèrement chaque poids à chaque mise à jour. Avec l'optimiseur Adam, il est recommandé d'utiliser **AdamW**, qui applique cette décroissance correctement :

```python
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
```

La régularisation **L1** (somme des valeurs absolues des poids) pousse certains poids à zéro ; elle est moins utilisée en Deep Learning.

## Le dropout

Le **dropout** (Srivastava, Hinton et al., 2014) désactive **aléatoirement** une fraction p des neurones (par exemple p = 0,5 dans les couches denses, ou 0,1 dans les Transformers) à chaque itération d'entraînement. Les neurones désactivés ne participent ni à la propagation avant ni à la mise à jour.

Effets :
- le réseau ne peut pas compter sur un neurone particulier ; il apprend des représentations **redondantes et robustes** ;
- cela revient à entraîner un grand nombre de sous-réseaux différents qui partagent leurs poids, une forme d'ensemble.

Le dropout n'est actif **que pendant l'entraînement**. À l'inférence, tous les neurones sont utilisés, et les activations sont mises à l'échelle pour que leur amplitude moyenne reste la même. En PyTorch, c'est le rôle de `model.train()` et `model.eval()` :

```python
model = nn.Sequential(nn.Linear(256, 128), nn.ReLU(), nn.Dropout(p=0.5), nn.Linear(128, 10))
model.eval()   # désactive le dropout pour l'évaluation et la prédiction
```

## L'early stopping

L'**early stopping** (arrêt précoce) consiste à surveiller la perte (ou une métrique) de **validation** pendant l'entraînement et à **arrêter** quand elle ne s'améliore plus depuis un certain nombre d'époques, appelé la **patience**. On conserve ensuite les poids de la **meilleure époque**, et non ceux de la dernière.

C'est une régularisation simple et très efficace, qui évite aussi de gaspiller du temps de calcul. Le jeu de validation utilisé pour décider de l'arrêt ne doit pas être le jeu de test.

```python
best, patience, wait = float("inf"), 5, 0
for epoch in range(100):
    train_one_epoch(model)
    val_loss = evaluate(model)
    if val_loss < best:
        best, wait = val_loss, 0
        torch.save(model.state_dict(), "best.pt")   # sauvegarde du meilleur modèle
    else:
        wait += 1
        if wait >= patience:
            break
```

## Normalisation par batch et par couche

La **batch normalization** (2015) normalise les activations d'une couche pour chaque mini-batch : elle les centre (moyenne 0) et les réduit (variance 1), puis applique une mise à l'échelle et un décalage **appris**. Elle :
- stabilise et **accélère** l'entraînement, en autorisant des taux d'apprentissage plus élevés ;
- réduit la sensibilité à l'initialisation ;
- a un léger effet régularisant.

À l'inférence, elle utilise des moyennes et variances **mémorisées pendant l'entraînement**, d'où encore l'importance de `model.eval()`. Elle fonctionne mal avec de très petits batchs.

La **layer normalization** normalise les activations **sur les features de chaque exemple**, indépendamment du batch. Elle est mieux adaptée aux séquences et c'est elle qu'utilisent les **Transformers**.

## Méthodologie d'entraînement

Bonnes pratiques pour entraîner un réseau :

1. **Commencer simple** : un petit modèle et un modèle de référence (*baseline*) pour savoir quel score battre.
2. **Vérifier que le modèle peut surapprendre** un petit échantillon (quelques batchs) : s'il n'y arrive pas, il y a un bug.
3. **Normaliser les entrées** et vérifier les données (labels corrects, pas de doublons entre train et test).
4. **Choisir un bon taux d'apprentissage** et utiliser Adam ou AdamW comme point de départ.
5. **Surveiller les courbes** d'entraînement et de validation.
6. **Ajouter la régularisation progressivement** : augmentation de données, dropout, weight decay, early stopping.
7. **Fixer les graines aléatoires** (`torch.manual_seed`) et noter les hyperparamètres, les versions des bibliothèques et les données utilisées, pour que les résultats soient **reproductibles**.
8. **Évaluer une seule fois sur le jeu de test** à la fin.
9. **Privilégier le transfer learning** quand un modèle pré-entraîné adapté existe.

## Erreurs fréquentes

- **Oublier `model.eval()`** à l'évaluation : le dropout reste actif et la batch normalization utilise les statistiques du batch.
- **Garder les poids de la dernière époque** au lieu de ceux de la meilleure.
- **Décider de l'early stopping avec le jeu de test**.
- **Empiler toutes les régularisations d'un coup** sans mesurer l'effet de chacune.
- **Résultats non reproductibles** : graines non fixées, hyperparamètres non notés.

## Résumé

- Les courbes de perte d'entraînement et de validation permettent de diagnostiquer le surapprentissage et le sous-apprentissage.
- La régularisation L2 (weight decay, AdamW) maintient les poids petits.
- Le dropout désactive aléatoirement des neurones pendant l'entraînement uniquement.
- L'early stopping arrête l'entraînement quand la validation ne progresse plus et garde le meilleur modèle.
- La batch normalization et la layer normalization stabilisent l'entraînement ; les Transformers utilisent la layer normalization.
- Une méthodologie rigoureuse et reproductible est indispensable.
