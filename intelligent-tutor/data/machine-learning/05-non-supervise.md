---
subject: machine-learning
chapter: non-supervise
title: Apprentissage non supervisé
level: intermediaire
concepts:
  - name: Principe de l'apprentissage non supervisé
    description: Découvrir des structures dans des données sans label
  - name: K-means
    description: Partitionnement en k clusters autour de centroïdes
  - name: Choix du nombre de clusters
    description: Méthode du coude et score de silhouette
  - name: Clustering hiérarchique et DBSCAN
    description: Dendrogramme et clustering basé sur la densité
  - name: Analyse en composantes principales
    description: Réduction de dimension par projection sur les axes de variance maximale
  - name: Détection d'anomalies
    description: Repérer les observations atypiques
authoring: assiste-ia
reviewed: false
---

# Apprentissage non supervisé

## Principe de l'apprentissage non supervisé

En **apprentissage non supervisé**, les données ne contiennent **pas de label** : il n'y a pas de « bonne réponse » à prédire. L'objectif est de **découvrir des structures** cachées dans les données.

Les principales tâches sont :
- le **clustering** (partitionnement) : regrouper les observations similaires, par exemple segmenter des clients selon leurs comportements d'achat ou regrouper des documents par thème ;
- la **réduction de dimension** : représenter des données décrites par de nombreuses variables avec un petit nombre de variables, pour les visualiser, les compresser ou accélérer d'autres algorithmes ;
- la **détection d'anomalies** : repérer les observations qui s'écartent fortement des autres (fraudes, pannes).

L'évaluation est plus difficile qu'en supervisé, puisqu'il n'y a pas de vérité de référence. On utilise des métriques internes (cohésion et séparation des clusters) et surtout l'**interprétation** par un expert du domaine.

## K-means

**K-means** est l'algorithme de clustering le plus utilisé. Il partitionne les données en **k clusters**, chacun représenté par son **centroïde** (le point moyen du cluster).

Algorithme :
1. choisir k et initialiser k centroïdes (par exemple avec la méthode *k-means++*, qui les répartit intelligemment) ;
2. **affecter** chaque point au centroïde le plus proche ;
3. **recalculer** chaque centroïde comme la moyenne des points de son cluster ;
4. répéter les étapes 2 et 3 jusqu'à ce que les affectations ne changent plus.

K-means minimise l'**inertie** (somme des distances au carré entre chaque point et le centroïde de son cluster).

```python
from sklearn.cluster import KMeans

km = KMeans(n_clusters=3, n_init=10, random_state=42)
labels = km.fit_predict(X_scaled)
km.cluster_centers_
```

Limites :
- il faut choisir **k à l'avance** ;
- le résultat dépend de l'initialisation (d'où plusieurs initialisations avec `n_init`) ;
- il suppose des clusters à peu près **sphériques** et de tailles comparables ;
- il est sensible aux **valeurs aberrantes** et à l'**échelle** des variables : il faut normaliser les données.

## Choisir le nombre de clusters

**Méthode du coude** : on calcule l'inertie pour plusieurs valeurs de k et on trace la courbe. L'inertie diminue toujours quand k augmente ; on choisit la valeur de k à partir de laquelle la diminution ralentit nettement, le « coude » de la courbe.

**Score de silhouette** : pour chaque point, on compare la distance moyenne aux points de son cluster (a) à la distance moyenne aux points du cluster voisin le plus proche (b) :

**s = (b − a) / max(a, b)**

Le score varie de −1 à 1 : proche de 1, le point est bien dans son cluster ; proche de 0, il est à la frontière ; négatif, il est probablement mal affecté. On choisit le k qui maximise la silhouette moyenne.

```python
from sklearn.metrics import silhouette_score

for k in range(2, 8):
    labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(X_scaled)
    print(k, silhouette_score(X_scaled, labels))
```

Ces méthodes sont des aides : le choix final doit aussi avoir un **sens métier**.

## Clustering hiérarchique et DBSCAN

**Clustering hiérarchique ascendant** : chaque point est d'abord son propre cluster, puis on fusionne itérativement les deux clusters les plus proches, jusqu'à n'en avoir plus qu'un. Le résultat se visualise sous forme de **dendrogramme** (arbre des fusions) ; on choisit le nombre de clusters en « coupant » l'arbre à une certaine hauteur. La façon de mesurer la distance entre clusters s'appelle le **critère de liaison** (*single*, *complete*, *average*, *Ward*). Cette méthode ne demande pas de fixer k à l'avance, mais elle est coûteuse sur de gros volumes.

**DBSCAN** (*Density-Based Spatial Clustering of Applications with Noise*) regroupe les points situés dans des **zones denses** :
- `eps` est le rayon de voisinage ;
- `min_samples` est le nombre minimal de voisins pour qu'un point soit un « point cœur ».

DBSCAN trouve automatiquement le nombre de clusters, détecte des clusters de **formes quelconques**, et étiquette les points isolés comme du **bruit** (label −1). Il est en revanche sensible au choix d'`eps` et fonctionne mal quand les clusters ont des densités très différentes.

## Analyse en composantes principales (ACP)

L'**ACP** (*PCA*, *Principal Component Analysis*) est une méthode de **réduction de dimension** linéaire. Elle cherche de nouveaux axes, appelés **composantes principales**, qui :
- sont des **combinaisons linéaires** des variables d'origine ;
- sont **orthogonales** (non corrélées) entre elles ;
- capturent successivement le **maximum de variance** des données : la première composante explique le plus de variance, la deuxième le plus de variance restante, etc.

On projette ensuite les données sur les premières composantes, ce qui réduit le nombre de variables tout en conservant l'essentiel de l'information.

```python
from sklearn.decomposition import PCA

pca = PCA(n_components=2)
X_2d = pca.fit_transform(X_scaled)
pca.explained_variance_ratio_   # part de variance expliquée par chaque composante
```

Points clés :
- il faut **standardiser** les variables avant l'ACP, sinon les variables de grande amplitude dominent ;
- on choisit le nombre de composantes pour conserver un pourcentage de variance (par exemple 95 %) ;
- l'ACP sert à **visualiser** des données en 2D ou 3D, à réduire le bruit et à accélérer des modèles ;
- les composantes sont moins faciles à interpréter que les variables d'origine.

Pour la visualisation de structures non linéaires, on utilise aussi **t-SNE** ou **UMAP**, qui conservent mieux les voisinages locaux mais ne servent qu'à visualiser, pas à construire des features fiables.

## Détection d'anomalies

La **détection d'anomalies** consiste à repérer les observations rares et très différentes du reste des données : transactions frauduleuses, défaillances de capteurs, intrusions réseau.

Approches courantes :
- **statistiques** : un point situé à plus de 3 écarts-types de la moyenne, ou en dehors de l'intervalle interquartile élargi ;
- **Isolation Forest** : des arbres découpent aléatoirement l'espace ; une anomalie est isolée en **peu de découpes**, car elle est éloignée des autres points ;
- **DBSCAN** : les points étiquetés comme bruit sont des anomalies potentielles ;
- **méthodes basées sur la densité locale** (*Local Outlier Factor*).

```python
from sklearn.ensemble import IsolationForest

iso = IsolationForest(contamination=0.02, random_state=42)
pred = iso.fit_predict(X)   # -1 = anomalie, 1 = normal
```

## Erreurs fréquentes

- **Ne pas normaliser** avant K-means, DBSCAN ou l'ACP.
- **Choisir k uniquement avec la méthode du coude**, sans vérifier la silhouette ni le sens métier.
- **Utiliser K-means sur des clusters non sphériques** : préférer DBSCAN ou le clustering hiérarchique.
- **Interpréter les axes de t-SNE** comme des variables : seules les proximités locales ont un sens.
- **Croire qu'un cluster correspond forcément à une catégorie réelle** : il faut l'interpréter et le valider.

## Résumé

- L'apprentissage non supervisé découvre des structures dans des données sans label.
- K-means partitionne en k clusters autour de centroïdes ; on choisit k avec le coude et la silhouette.
- Le clustering hiérarchique produit un dendrogramme ; DBSCAN trouve des clusters denses de forme quelconque et le bruit.
- L'ACP réduit la dimension en projetant sur les axes de variance maximale.
- La détection d'anomalies repère les observations atypiques, par exemple avec Isolation Forest.
