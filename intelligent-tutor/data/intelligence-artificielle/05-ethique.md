---
subject: intelligence-artificielle
chapter: ethique
title: Éthique et IA responsable
level: debutant
concepts:
  - name: Biais et équité
    description: Origines des biais et mesures d'équité
  - name: Transparence et explicabilité
    description: Comprendre et justifier les décisions d'un modèle
  - name: Protection des données personnelles
    description: Consentement, minimisation, anonymisation et cadre légal
  - name: Fiabilité et hallucinations
    description: Erreurs, robustesse et vérification des sorties
  - name: Responsabilité et supervision humaine
    description: Qui est responsable et quand garder un humain dans la boucle
  - name: Cadres réglementaires
    description: RGPD, loi marocaine 09-08, règlement européen sur l'IA
  - name: IA et éducation
    description: Usage responsable de l'IA dans l'apprentissage
authoring: assiste-ia
reviewed: false
---

# Éthique et IA responsable

## Pourquoi une IA responsable ?

Les systèmes d'IA prennent ou influencent des décisions qui touchent la vie des personnes : accès à un crédit, recrutement, diagnostic médical, orientation scolaire, notation d'un devoir. Leurs erreurs peuvent être nombreuses, difficiles à détecter et reproduites à grande échelle.

L'**IA responsable** désigne l'ensemble des principes et des pratiques qui visent à concevoir des systèmes **équitables**, **transparents**, **fiables**, **respectueux de la vie privée** et placés sous une **responsabilité humaine** claire. Ces principes ne sont pas une étape finale : ils doivent être pris en compte dès la conception, pendant toute la vie du système.

## Biais et équité

Un système d'IA est **biaisé** lorsqu'il produit des résultats systématiquement défavorables à certains groupes de personnes.

Origines des biais :
- **données historiques** qui reflètent des discriminations passées : un modèle de recrutement entraîné sur d'anciennes embauches majoritairement masculines peut défavoriser les candidates ;
- **données non représentatives** : un système de reconnaissance faciale entraîné surtout sur certains types de visages fonctionne moins bien pour les autres ;
- **choix de conception** : variables utilisées, cible à prédire, mesure de performance ;
- **variables indirectes** (*proxies*) : même sans utiliser l'origine d'une personne, son quartier ou son prénom peuvent la révéler indirectement ;
- **boucles de rétroaction** : les décisions du système influencent les futures données d'entraînement et renforcent le biais.

Pour évaluer l'**équité**, on compare les performances et les décisions du modèle **entre groupes** : taux d'acceptation, taux d'erreurs (faux positifs, faux négatifs) par groupe. Plusieurs définitions mathématiques de l'équité existent et ne peuvent pas toutes être satisfaites en même temps : il faut choisir et justifier celle qui convient au contexte.

Pistes d'atténuation : diversifier et auditer les données, mesurer les performances par sous-groupe, retirer ou corriger les variables problématiques, et faire relire les résultats par des personnes concernées.

## Transparence et explicabilité

- La **transparence** consiste à informer sur le système : qu'il s'agit d'une IA, quelles données il utilise, à quoi il sert, quelles sont ses limites.
- L'**explicabilité** consiste à pouvoir **justifier** une décision particulière de manière compréhensible.

Certains modèles sont **interprétables par nature** : un arbre de décision peu profond, une régression logistique dont les coefficients indiquent l'influence de chaque variable. Les réseaux de neurones profonds sont souvent des « **boîtes noires** ». Des méthodes d'explication *a posteriori* comme **SHAP** ou **LIME** estiment la contribution de chaque variable à une prédiction.

Pour un système RAG, **citer les sources** utilisées pour produire une réponse est une forme concrète de transparence : l'utilisateur peut vérifier l'information à la source.

## Protection des données personnelles

Les systèmes d'IA utilisent souvent des **données personnelles** : nom, email, notes, réponses aux exercices, historique d'utilisation. Leur traitement doit respecter des principes clés :
- **licéité et consentement** : une base légale pour le traitement, souvent le consentement éclairé de la personne ;
- **limitation des finalités** : utiliser les données uniquement pour l'objectif annoncé ;
- **minimisation** : ne collecter que les données strictement nécessaires ;
- **durée de conservation limitée** ;
- **sécurité** : chiffrement, contrôle d'accès, mots de passe hachés, secrets protégés ;
- **droits des personnes** : accès, rectification, suppression de leurs données.

L'**anonymisation** rend impossible l'identification des personnes ; la **pseudonymisation** remplace les identifiants directs par des codes, mais la ré-identification reste possible. Envoyer des données à un service externe (une API de modèle de langage ou d'embeddings, par exemple) est un transfert de données qui doit être connu, justifié et, si possible, limité aux informations non personnelles.

## Fiabilité et hallucinations

Un système d'IA doit être **fiable** : il doit fonctionner correctement, y compris dans des situations un peu différentes de ses données d'entraînement, et signaler ses incertitudes.

Les **grands modèles de langage** posent un problème particulier : les **hallucinations**. Ils peuvent produire avec assurance des affirmations fausses, inventer des références ou des sources qui n'existent pas, parce qu'ils génèrent le texte le plus **plausible**, pas le plus **vrai**.

Mesures pour améliorer la fiabilité :
- ancrer les réponses dans des **documents vérifiés** (RAG) et citer les sources ;
- demander au système de **dire quand il ne sait pas** ;
- **valider** automatiquement les sorties structurées (format, valeurs autorisées) ;
- **évaluer** le système sur des jeux de test représentatifs avec des métriques chiffrées ;
- faire contrôler un échantillon des résultats par des **humains**.

Il faut aussi présenter honnêtement les résultats : ne pas présenter des données synthétiques comme des données réelles, ni affirmer avoir entraîné un modèle quand on utilise un modèle pré-entraîné.

## Responsabilité et supervision humaine

Quand un système d'IA se trompe, **qui est responsable** ? Le concepteur, l'organisation qui le déploie, l'utilisateur ? Une IA n'est pas une personne juridique : la responsabilité incombe aux humains et aux organisations qui la conçoivent et l'utilisent. Il faut donc définir clairement les rôles, documenter le système et garder une **traçabilité** des décisions.

La **supervision humaine** (*human in the loop*) consiste à garder un humain capable de comprendre, de vérifier et de corriger ou d'annuler les décisions du système, en particulier pour les décisions à fort impact (une note d'examen, un diagnostic, un refus de crédit). L'IA y est un **outil d'aide à la décision**, pas un décideur autonome.

## Cadres réglementaires

- Le **RGPD** (Règlement général sur la protection des données, Union européenne, 2018) encadre le traitement des données personnelles et donne des droits aux personnes, dont celui de ne pas faire l'objet d'une décision entièrement automatisée produisant des effets importants, sauf exceptions.
- Au **Maroc**, la **loi 09-08** relative à la protection des personnes physiques à l'égard du traitement des données à caractère personnel encadre ces traitements ; son application est contrôlée par la **CNDP** (Commission nationale de contrôle de la protection des données à caractère personnel).
- Le **règlement européen sur l'IA** (*AI Act*), adopté en 2024, classe les systèmes d'IA selon leur **niveau de risque** : certains usages sont interdits, les systèmes à **haut risque** (dont certains usages en éducation, comme l'évaluation des apprenants ou l'admission) sont soumis à des obligations strictes de qualité des données, de documentation, de transparence et de supervision humaine, et des obligations de transparence s'appliquent aux IA qui interagissent avec des personnes ou génèrent du contenu.

Ces textes évoluent : il faut vérifier les obligations en vigueur au moment de déployer un système.

## IA et éducation

L'IA offre de réelles opportunités en éducation : **tuteurs disponibles à tout moment**, explications adaptées au niveau de chacun, exercices personnalisés, correction rapide avec retour détaillé, suivi de progression.

Elle soulève aussi des enjeux spécifiques :
- **intégrité académique** : un outil qui donne directement les réponses peut empêcher l'apprentissage ; un bon tuteur guide l'étudiant plutôt que de faire le travail à sa place, et ne révèle pas les corrigés avant la soumission ;
- **exactitude** : une explication fausse donnée avec assurance peut ancrer une erreur durablement ; les contenus doivent provenir de sources vérifiées ;
- **équité** : la correction automatique doit être aussi juste pour tous les étudiants, et ses écarts avec une correction humaine doivent être mesurés ;
- **vie privée** : les données d'apprentissage (notes, erreurs, difficultés) sont sensibles ;
- **rôle de l'enseignant** : l'IA complète l'enseignant, elle ne le remplace pas ; les décisions importantes (note finale, orientation) doivent rester sous contrôle humain.

## Erreurs fréquentes

- **Croire qu'un algorithme est neutre** parce qu'il est mathématique : il reproduit les biais de ses données.
- **Mesurer uniquement la performance globale** sans la comparer entre groupes.
- **Collecter plus de données que nécessaire** « au cas où ».
- **Faire confiance aux réponses d'un LLM sans vérification**.
- **Laisser une IA prendre seule des décisions à fort impact**.

## Résumé

- L'IA responsable vise des systèmes équitables, transparents, fiables, respectueux de la vie privée et sous responsabilité humaine.
- Les biais viennent des données, des choix de conception et des variables indirectes ; on les mesure en comparant les groupes.
- L'explicabilité justifie les décisions ; citer ses sources est une forme de transparence.
- Les données personnelles exigent consentement, minimisation, sécurité et respect des droits.
- Les LLM peuvent halluciner : RAG, validation, évaluation et contrôle humain améliorent la fiabilité.
- Le RGPD, la loi marocaine 09-08 et le règlement européen sur l'IA encadrent ces usages.
- En éducation, l'IA doit guider l'apprentissage sans remplacer l'effort de l'étudiant ni le jugement de l'enseignant.
