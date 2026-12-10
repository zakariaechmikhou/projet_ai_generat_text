---
subject: deep-learning
chapter: cnn
title: Réseaux convolutifs (CNN)
level: avance
concepts:
  - name: Opération de convolution
    description: Filtres, cartes de caractéristiques, pas et padding
  - name: Pooling
    description: Réduction de la taille spatiale par max pooling et average pooling
  - name: Architecture d'un CNN
    description: Empilement convolution, activation, pooling, puis couches denses
  - name: Architectures célèbres
    description: LeNet, AlexNet, VGG, ResNet
  - name: Transfer learning
    description: Réutiliser un modèle pré-entraîné et l'affiner
  - name: Augmentation de données
    description: Créer des variantes des images d'entraînement
authoring: assiste-ia
reviewed: false
---

# Réseaux convolutifs (CNN)

## Pourquoi des réseaux convolutifs ?

Les **réseaux de neurones convolutifs** (CNN, *Convolutional Neural Networks*) sont des réseaux spécialisés dans les données organisées en **grille**, en premier lieu les **images**.

Un perceptron multicouche classique est mal adapté aux images :
- une image couleur de 224 × 224 pixels contient 150 528 valeurs ; une seule couche dense de 1 000 neurones aurait déjà 150 millions de poids ;
- il ignore la **structure spatiale** : deux pixels voisins sont traités comme deux variables sans rapport ;
- un motif appris à un endroit de l'image devrait être réappris à chaque autre endroit.

Les CNN résolvent ces problèmes grâce à trois idées : les **connexions locales** (chaque neurone ne regarde qu'une petite zone), le **partage des poids** (le même filtre est appliqué partout dans l'image) et la **hiérarchie** des représentations (des motifs simples combinés en motifs complexes).

## L'opération de convolution

Une **convolution** fait glisser un petit **filtre** (ou noyau, *kernel*), par exemple de taille 3 × 3, sur toute l'image. À chaque position, on calcule la somme des produits entre les valeurs du filtre et les pixels recouverts, puis on ajoute un biais. Le résultat est une **carte de caractéristiques** (*feature map*) qui indique où le motif détecté par le filtre est présent.

- Les valeurs des filtres sont des **paramètres appris** pendant l'entraînement.
- Une couche de convolution utilise **plusieurs filtres** : chacun produit sa propre carte, et l'ensemble forme les **canaux** de sortie.
- Dans les premières couches, les filtres détectent des motifs simples (bords, couleurs, textures) ; dans les couches profondes, des parties d'objets puis des objets entiers.

Deux hyperparamètres contrôlent la taille de la sortie :
- le **pas** (*stride*) : de combien de pixels le filtre se déplace à chaque étape ;
- le **padding** : l'ajout de zéros autour de l'image pour conserver sa taille (*padding « same »*).

Taille de sortie : **(n + 2p − f) / s + 1**, avec n la taille d'entrée, f la taille du filtre, p le padding et s le pas. Par exemple, une image 32 × 32 avec un filtre 3 × 3, un padding de 1 et un pas de 1 donne une sortie 32 × 32.

Grâce au partage des poids, une couche de 64 filtres 3 × 3 sur une image à 3 canaux n'a que 64 × (3 × 3 × 3) + 64 = 1 792 paramètres, quelle que soit la taille de l'image.

## Le pooling

Une couche de **pooling** réduit la taille spatiale des cartes de caractéristiques, ce qui diminue le nombre de calculs et rend le réseau plus robuste aux petites translations.

- **Max pooling** : garde la valeur **maximale** de chaque fenêtre (par exemple 2 × 2 avec un pas de 2, ce qui divise la largeur et la hauteur par 2).
- **Average pooling** : garde la **moyenne** de chaque fenêtre.
- **Global average pooling** : réduit chaque carte entière à une seule valeur (sa moyenne) ; il remplace souvent les grandes couches denses à la fin des CNN modernes.

Le pooling n'a **aucun paramètre** à apprendre.

## L'architecture d'un CNN

Un CNN classique empile des blocs **convolution → activation (ReLU) → pooling**. Au fil des blocs, la taille spatiale diminue tandis que le nombre de canaux augmente. À la fin, les cartes sont **aplaties** (*flatten*) ou réduites par global average pooling, puis passées à une ou plusieurs couches **denses** qui produisent la prédiction (softmax pour une classification).

```python
import torch.nn as nn

model = nn.Sequential(
    nn.Conv2d(3, 32, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),   # 32x32 → 16x16
    nn.Conv2d(32, 64, kernel_size=3, padding=1), nn.ReLU(), nn.MaxPool2d(2),  # 16x16 → 8x8
    nn.Flatten(),
    nn.Linear(64 * 8 * 8, 128), nn.ReLU(),
    nn.Linear(128, 10),        # 10 classes
)
```

On ajoute souvent de la **batch normalization** après les convolutions et du **dropout** avant les couches denses pour stabiliser l'entraînement et limiter le surapprentissage.

## Les architectures célèbres

- **LeNet-5** (1998, Yann LeCun) : un des premiers CNN, conçu pour reconnaître des chiffres manuscrits.
- **AlexNet** (2012) : remporte largement la compétition ImageNet grâce à un CNN profond entraîné sur GPU, avec ReLU et dropout. Il marque le début de l'essor du Deep Learning.
- **VGG** (2014) : montre l'intérêt de la profondeur en empilant uniquement des convolutions 3 × 3.
- **GoogLeNet / Inception** (2014) : combine en parallèle des convolutions de tailles différentes.
- **ResNet** (2015) : introduit les **connexions résiduelles**, qui ajoutent l'entrée d'un bloc à sa sortie (y = F(x) + x). Elles permettent d'entraîner des réseaux de plus de 100 couches sans que le gradient s'évanouisse.

Les CNN servent à la **classification d'images**, à la **détection d'objets** (YOLO), à la **segmentation** (U-Net) et aussi à certaines tâches sur le son ou le texte. Les **Vision Transformers** sont aujourd'hui une alternative aux CNN pour la vision.

## Le transfer learning

Entraîner un CNN profond à partir de zéro demande des millions d'images et beaucoup de calcul. Le **transfer learning** (apprentissage par transfert) réutilise un modèle **pré-entraîné** sur un grand jeu de données (comme ImageNet) pour une nouvelle tâche :

1. on charge le modèle pré-entraîné ;
2. on remplace sa dernière couche par une couche adaptée au nouveau nombre de classes ;
3. on **gèle** les premières couches (leurs poids ne sont plus modifiés), car les motifs génériques qu'elles détectent restent utiles ;
4. on entraîne la nouvelle couche, puis éventuellement on **affine** (*fine-tuning*) quelques couches supérieures avec un faible taux d'apprentissage.

```python
from torchvision import models
import torch.nn as nn

model = models.resnet18(weights="IMAGENET1K_V1")
for p in model.parameters():
    p.requires_grad = False                      # gel du réseau
model.fc = nn.Linear(model.fc.in_features, 5)    # nouvelle tête pour 5 classes
```

Le transfer learning permet d'obtenir de bons résultats avec peu de données. Le même principe est au cœur du NLP moderne : on part d'un modèle de langage pré-entraîné qu'on adapte à une tâche précise.

## L'augmentation de données

L'**augmentation de données** crée artificiellement de nouvelles images d'entraînement en appliquant des transformations qui ne changent pas la classe : retournement horizontal, rotation légère, recadrage aléatoire, variation de luminosité ou de contraste, zoom.

Elle augmente la diversité des données, rend le modèle plus robuste et réduit le surapprentissage. Elle s'applique **uniquement au jeu d'entraînement**, et les transformations doivent rester réalistes : retourner verticalement un chiffre « 6 » le transforme en « 9 ».

## Erreurs fréquentes

- **Utiliser un MLP sur des images brutes** : trop de paramètres, structure spatiale ignorée.
- **Se tromper dans les dimensions** lors de l'aplatissement : il faut recalculer la taille de sortie des convolutions et du pooling.
- **Entraîner un grand CNN de zéro avec peu de données** au lieu d'utiliser le transfer learning.
- **Oublier de normaliser les images** comme lors du pré-entraînement (même moyenne et même écart-type) en transfer learning.
- **Appliquer l'augmentation au jeu de test**.

## Résumé

- Les CNN exploitent la structure spatiale grâce aux connexions locales et au partage des poids.
- Une convolution fait glisser des filtres appris sur l'image pour produire des cartes de caractéristiques.
- Le pooling réduit la taille spatiale sans paramètre à apprendre.
- Un CNN empile des blocs convolution-ReLU-pooling, puis des couches denses.
- ResNet et ses connexions résiduelles permettent des réseaux très profonds.
- Le transfer learning et l'augmentation de données permettent de bons résultats avec peu de données.
