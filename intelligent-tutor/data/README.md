# Base documentaire du tuteur

Ces fichiers Markdown sont la **source de vérité** du RAG : le tuteur ne doit répondre qu'à partir de ce contenu.

## Organisation

```
data/
└── <slug-matière>/                 ex. python/
    └── <NN>-<slug-chapitre>.md     ex. 01-introduction-python.md
```

Le slug de la matière et celui du chapitre doivent exister dans `backend/scripts/seed_data.py`.

## Format d'un fichier

```markdown
---
subject: python                     # slug de la matière
chapter: introduction-python        # slug du chapitre
title: Introduction et syntaxe de base
level: debutant                     # debutant | intermediaire | avance
concepts:                           # notions évaluables → table "concepts"
  - name: Variables et affectation
    description: Nommer une valeur avec =
authoring: assiste-ia               # redige-humain | assiste-ia
reviewed: false                     # true une fois relu par un humain
---

# Titre du chapitre

## Section 1
...
```

## Règles de rédaction

- **Un `##` = une section cohérente** : le découpage en chunks suit les titres.
- Chaque section doit pouvoir se comprendre **seule** (le RAG n'en récupère que quelques-unes).
- Inclure : définitions, exemples de code commentés, erreurs fréquentes, résumé.
- Écrire en français, rester factuel, sans référence à des choses extérieures au document.

## Honnêteté et fiabilité

Les cours marqués `authoring: assiste-ia` ont été rédigés avec l'aide d'un assistant IA.
Ils doivent être **relus et corrigés par l'étudiant ou un enseignant**, puis passés à
`reviewed: true`. Le rapport PFE doit mentionner cette méthode de constitution du corpus.

## Vérification

```powershell
cd backend
python -m scripts.validate_docs     # vérifie le format de tous les fichiers
python -m scripts.seed              # charge les notions (concepts) en base
```
