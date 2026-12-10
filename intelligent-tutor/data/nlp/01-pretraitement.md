---
subject: nlp
chapter: pretraitement
title: Prétraitement du texte
level: debutant
concepts:
  - name: Définition du NLP
    description: Objectifs et difficultés du traitement automatique du langage
  - name: Nettoyage et normalisation
    description: Minuscules, ponctuation, accents, caractères spéciaux
  - name: Tokenisation
    description: Découper un texte en mots, sous-mots ou caractères
  - name: Mots vides
    description: Stopwords et précautions de suppression
  - name: Racinisation et lemmatisation
    description: Ramener les mots à une forme commune
  - name: Pipeline de prétraitement
    description: Enchaîner les étapes selon la tâche et le modèle
authoring: assiste-ia
reviewed: false
---

# Prétraitement du texte

## Qu'est-ce que le NLP ?

Le **traitement automatique du langage naturel** (TALN, ou **NLP** pour *Natural Language Processing*) est le domaine de l'intelligence artificielle qui permet aux machines de **comprendre, analyser et générer** du langage humain, écrit ou oral.

Applications courantes : classification de textes (spam, sentiment, intention), extraction d'informations (noms de personnes, dates), traduction automatique, résumé, systèmes de questions-réponses, chatbots et assistants, correction orthographique.

Le langage est difficile à traiter pour une machine :
- **ambiguïté** : « avocat » désigne un fruit ou un métier selon le contexte ;
- **variabilité** : une même idée s'exprime de nombreuses façons ;
- **implicite** : ironie, références culturelles, sous-entendus ;
- **fautes et abréviations**, surtout dans les textes en ligne ;
- **dépendance au contexte** : le sens d'un mot dépend des mots qui l'entourent.

Les ordinateurs manipulant des nombres, toute chaîne de traitement NLP commence par **préparer le texte** puis le **transformer en représentation numérique**. Ce chapitre traite de la préparation.

## Nettoyage et normalisation

Le **nettoyage** supprime ce qui n'apporte pas d'information utile pour la tâche ; la **normalisation** ramène les variantes d'un même mot à une forme commune.

Opérations courantes :
- passage en **minuscules** (« Python » et « python » deviennent identiques) ;
- suppression des **balises HTML**, des URL, des adresses email ou leur remplacement par un symbole (`<URL>`) ;
- suppression ou traitement de la **ponctuation** et des **chiffres** ;
- normalisation des **espaces** multiples ;
- gestion des **accents** : les supprimer (« élève » → « eleve ») réduit les variantes mais peut créer des ambiguïtés en français (« où » et « ou ») ;
- correction ou normalisation des abréviations et émojis selon la tâche.

```python
import re

def nettoyer(texte: str) -> str:
    texte = texte.lower()
    texte = re.sub(r"https?://\S+", " ", texte)      # supprime les URL
    texte = re.sub(r"<[^>]+>", " ", texte)           # supprime les balises HTML
    texte = re.sub(r"[^a-zàâäéèêëîïôöùûüç0-9' ]", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()
```

Le nettoyage doit être adapté à la tâche : pour l'analyse de sentiment, les points d'exclamation et les émojis portent de l'information ; pour un modèle Transformer moderne, on nettoie très peu, car le modèle a été pré-entraîné sur du texte quasiment brut.

## Tokenisation

La **tokenisation** découpe un texte en unités appelées **tokens**.

**Tokenisation en mots** : on découpe sur les espaces et la ponctuation. En français, il faut gérer les **élisions** (« l'algorithme » → « l' » + « algorithme ») et les mots composés (« peut-être »).

**Tokenisation en caractères** : chaque caractère est un token. Le vocabulaire est minuscule, mais les séquences sont très longues et chaque token porte peu de sens.

**Tokenisation en sous-mots** : c'est la méthode des modèles modernes (BERT, GPT, Llama). Les mots fréquents restent entiers, les mots rares sont découpés en morceaux fréquents : « tokenisation » peut devenir « token » + « isation ». Algorithmes principaux : **BPE** (*Byte-Pair Encoding*), **WordPiece**, **SentencePiece**. Avantages :
- un vocabulaire de taille contrôlée (souvent 30 000 à 250 000 tokens) ;
- **aucun mot inconnu** : un mot jamais vu est toujours décomposable ;
- les mots de la même famille partagent des sous-mots.

```python
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("camembert-base")
tok.tokenize("La tokenisation des textes")
# découpage en sous-mots, par exemple ['▁La', '▁to', 'ken', 'isation', '▁des', '▁textes']
```

Le nombre de tokens d'un texte détermine le coût et la limite de contexte des modèles de langage : un modèle a une **taille de contexte maximale** exprimée en tokens.

## Les mots vides

Les **mots vides** (*stopwords*) sont des mots très fréquents qui portent peu de sens isolément : « le », « la », « de », « et », « à », « un ». Les supprimer réduit la taille du vocabulaire et met en avant les mots porteurs de sens, ce qui peut aider les méthodes de type **sac de mots** (comme TF-IDF).

```python
stopwords = {"le", "la", "les", "de", "des", "du", "et", "un", "une", "à", "en"}
tokens = [t for t in tokens if t not in stopwords]
```

Précautions :
- certains mots vides portent du sens : supprimer « ne » et « pas » inverse le sens de « ce cours n'est pas intéressant » ;
- pour une classification d'intentions, des mots comme « comment », « pourquoi » ou « qu'est-ce » sont très informatifs ;
- les modèles de Deep Learning et les Transformers utilisent **tous** les mots, car le contexte est essentiel : on ne supprime pas les mots vides pour eux.

## Racinisation et lemmatisation

Ces deux techniques ramènent les différentes formes d'un mot à une forme commune, pour que « apprend », « apprenons » et « apprendre » soient reconnus comme le même mot.

- La **racinisation** (*stemming*) coupe les terminaisons selon des règles, sans vérifier que le résultat est un vrai mot : « apprentissage » → « apprentiss ». Elle est rapide mais grossière. Exemple d'algorithme : Snowball, qui existe pour le français.
- La **lemmatisation** ramène chaque mot à son **lemme**, sa forme de dictionnaire, en tenant compte de sa catégorie grammaticale : « apprenons » → « apprendre », « meilleures » → « bon ». Elle est plus précise mais plus lente, et nécessite un modèle linguistique (par exemple avec la bibliothèque spaCy).

```python
import spacy

nlp = spacy.load("fr_core_news_sm")
[t.lemma_ for t in nlp("Les étudiants apprenaient les réseaux de neurones")]
# ['le', 'étudiant', 'apprendre', 'le', 'réseau', 'de', 'neurone']
```

Comme pour les mots vides, ces techniques sont utiles pour les approches classiques (TF-IDF, classifieurs linéaires), mais inutiles voire nuisibles pour les Transformers, qui ont leur propre tokenisation.

## Le pipeline de prétraitement

Le prétraitement n'est pas universel : il dépend de la **tâche** et du **type de modèle**.

| Étape | Approche classique (TF-IDF + modèle linéaire) | Transformer (BERT, LLM) |
|-------|-----------------------------------------------|--------------------------|
| Minuscules | Souvent | Selon le modèle (géré par le tokenizer) |
| Suppression ponctuation | Souvent | Non |
| Tokenisation | En mots | En sous-mots, avec le tokenizer **du modèle** |
| Mots vides | Parfois supprimés | Conservés |
| Lemmatisation | Utile | Non |

Règles importantes :
- appliquer **exactement le même prétraitement** à l'entraînement et à la prédiction ;
- pour un modèle pré-entraîné, utiliser **son propre tokenizer**, celui avec lequel il a été entraîné ;
- évaluer l'effet de chaque étape sur la performance au lieu de toutes les appliquer par habitude.

## Erreurs fréquentes

- **Supprimer la négation** avec les mots vides : le sens de la phrase s'inverse.
- **Supprimer les accents en français** sans mesurer l'impact.
- **Prétraitement différent à l'entraînement et en production**.
- **Lemmatiser ou supprimer les mots vides avant un Transformer**.
- **Utiliser un tokenizer différent de celui du modèle pré-entraîné**.

## Résumé

- Le NLP permet aux machines de traiter le langage humain, malgré l'ambiguïté et la variabilité de celui-ci.
- Le nettoyage et la normalisation suppriment le bruit et unifient les variantes.
- La tokenisation découpe le texte en mots, caractères ou sous-mots ; les modèles modernes utilisent les sous-mots (BPE, WordPiece).
- Les mots vides, la racinisation et la lemmatisation servent surtout aux approches classiques.
- Le prétraitement dépend de la tâche et du modèle, et doit être identique à l'entraînement et en production.
