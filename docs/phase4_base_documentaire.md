# PHASE 4 — Base documentaire

**Objectif** : constituer le corpus de cours en Markdown qui sert de **source de vérité** au RAG, avec un format vérifiable automatiquement et des notions évaluables par chapitre.

**Avancement** : ✅ **corpus complet : 25/25 chapitres, 159 notions, environ 32 000 mots** (Python 32, ML 32, DL 30, NLP 34, IA 31 notions). Relecture humaine à faire (`reviewed: false` partout).

## 1. Fichiers créés

```
intelligent-tutor/
├── data/
│   ├── README.md                       ← format et règles de rédaction
│   └── python/
│       ├── 01-introduction-python.md   (6 notions)
│       ├── 02-types-structures.md      (7 notions)
│       ├── 03-fonctions-modules.md     (6 notions)
│       ├── 04-poo.md                   (7 notions)
│       └── 05-fichiers-exceptions.md   (6 notions)
├── backend/
│   ├── app/ai/rag/loader.py            ← lecture et validation des cours (réutilisé en phase 5)
│   └── scripts/
│       ├── validate_docs.py            ← contrôle qualité du corpus
│       └── seed.py                     ← charge maintenant aussi les notions → table concepts
└── tests/test_ai/test_loader.py        ← 8 tests
```

## 2. Format d'un cours

Chaque fichier commence par un **en-tête YAML** validé par Pydantic (`DocumentMeta`) :

```yaml
---
subject: python                  # doit exister dans seed_data.py
chapter: introduction-python     # idem
title: Introduction et syntaxe de base
level: debutant                  # debutant | intermediaire | avance
concepts:                        # → table concepts (granularité de la maîtrise, module 6)
  - name: Variables et affectation
    description: Nommer une valeur avec l'opérateur =
authoring: assiste-ia            # redige-humain | assiste-ia
reviewed: false                  # passe à true après relecture humaine
---
```

Le corps est découpé en **sections `##` autonomes** (définition, exemples de code, erreurs fréquentes, résumé). Ce découpage prépare le chunking de la phase 5 : chaque section doit pouvoir être comprise seule, puisque le RAG n'en récupère que quelques-unes.

## 3. Une source unique pour les notions

Les notions sont déclarées **une seule fois**, dans l'en-tête du cours. `python -m scripts.seed` les insère ou les met à jour dans la table `concepts`. Une notion retirée d'un cours n'est pas supprimée de la base, car des questions peuvent déjà y être liées.

## 4. Honnêteté du corpus (à mentionner dans le rapport)

Les cours sont marqués `authoring: assiste-ia` : ils ont été rédigés avec l'aide d'un assistant IA. **Ils doivent être relus et corrigés par toi** (ou un enseignant), puis passés à `reviewed: true`. `validate_docs` affiche un avertissement pour chaque cours non relu. Le RAG ne vaut que par la qualité de son corpus.

## 5. Commandes

```powershell
cd "D:\s5\AI GENERATIF TEXTUELE\projet\intelligent-tutor\backend"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt     # ajoute pyyaml
python -m scripts.validate_docs     # → RÉSULTAT : OK, couverture 5/25
python -m scripts.seed              # → 32 notions
cd ..; pytest -q                    # → 16 passed
```

## 6. Contrôles effectués par validate_docs

| Contrôle | Type |
|----------|------|
| En-tête YAML présent et valide (slugs, niveau, ≥ 1 notion, notions uniques) | Erreur |
| Dossier = slug de la matière ; nom = `NN-<slug-chapitre>.md` | Erreur |
| Matière et chapitre existent dans `seed_data.py` | Erreur |
| Un seul fichier par chapitre | Erreur |
| Au moins 3 sections `##` | Erreur |
| Section `## Résumé` présente ; titre identique à `seed_data.py` | Avertissement |
| `reviewed: false` | Avertissement |
| Chapitres sans document | Information (couverture) |

## 7. Bug trouvé et corrigé par les tests

Sous Windows, un fichier peut avoir des fins de ligne `\r\n` : les titres de section récupéraient alors un `\r` parasite. Le loader **normalise maintenant les fins de ligne**, et l'empreinte SHA-256 est calculée sur le texte normalisé. Un même contenu donne donc la même empreinte sous Windows et sous Linux (dans Docker), ce qui évite des réindexations inutiles.

## 8. Critères de validation

- [x] Format défini et documenté (`data/README.md`)
- [x] Chargeur et validateur testés (8 tests)
- [x] Python : 5 chapitres, 32 notions en base
- [x] 159 notions au total chargées dans la table `concepts`
- [ ] **Relecture humaine** : vérifier l'exactitude des cours (au moins un par matière), puis passer `reviewed: true`
- [x] Machine Learning (5 chapitres)
- [x] Deep Learning (5 chapitres)
- [x] NLP (5 chapitres)
- [x] Intelligence Artificielle (5 chapitres)
- [x] `validate_docs` : couverture 25/25, RÉSULTAT OK
