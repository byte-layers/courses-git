---
title: "CI/CD : automatiser les tests et la livraison"
description: "Ce que recouvrent l'intégration continue, la livraison continue et le déploiement continu, et ce qu'est un pipeline."
tags:
  - bit
  - gitlab
  - ci
difficulty: beginner
duration: 12
requires: "0.8.0"
contract:
  goal: "Distinguer intégration continue, livraison continue et déploiement continu, et dire ce que fait un pipeline."
  level: beginner
  profile: [newcomer, professional]
  knows: ["ce qu'est une merge request (gitlab-merge-requests)"]
  subject: [CI, livraison continue, déploiement continu, pipeline, étape, échec]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

L'intégration continue vérifie automatiquement chaque changement de code, et la livraison continue le rend prêt à déployer. Un pipeline est la suite d'étapes qui fait ce travail à votre place, à chaque envoi.

**Prérequis** : savoir ce qu'est une merge request, ce qu'enseigne [Livrer du code avec les merge requests](https://byte-layers.com/fr/skills/gitlab-merge-requests).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com, atlassian.com.

# CI/CD : automatiser les tests et la livraison

Sans automatisation, quelqu'un doit penser à lancer les tests et à déployer, de la même façon, à chaque changement. La **CI/CD** confie ce travail à des machines, qui le refont à l'identique à chaque fois. C'est une pratique au cœur de DevOps, mais pas DevOps tout entier : la culture et l'organisation comptent autant, ce que montre [DevOps : une culture avant des outils](https://byte-layers.com/fr/bits/devops-culture).

## 1 - L'intégration continue

Plusieurs personnes modifient la même application. Plus elles attendent pour réunir leurs changements, plus ceux-ci entrent en conflit.

```scene
lesson: assets/ci-cd-why.scene.json
step: ci
```

L'**intégration continue** (CI, *continuous integration*) fait l'inverse : chacun envoie de **petits changements**, souvent, et une machine construit et teste chacun d'eux. Quand un test échoue, la CI prévient l'auteur en quelques minutes, pendant que le changement est encore frais. Avec une merge request, ces vérifications tournent **avant** la fusion : le code commun, la branche principale, reste ainsi en état de marche.

## 2 - Livraison continue ou déploiement continu

Après l'intégration, chaque changement vérifié peut devenir une version prête à installer. Toute la question est : qui décide de la mettre en production ?

```scene
lesson: assets/ci-cd-why.scene.json
step: livraison
```

Les trois termes désignent trois étendues d'automatisation, chacune incluant la précédente :

| Terme | Ce qui est automatique | La dernière étape vers la production |
|---|---|---|
| Intégration continue (CI) | construire et tester chaque changement | non concernée |
| Livraison continue (*continuous delivery*) | produire une version prête à être déployée | un humain décide |
| Déploiement continu (*continuous deployment*) | déployer après chaque changement validé | automatique |

Le « CD » de CI/CD désigne l'une ou l'autre. À vous de les distinguer :

```quiz
title: "Livraison ou déploiement ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Chaque changement validé produit une version ; la responsable produit choisit le jour de sa mise en ligne. C'est…"
    answers:
      - "De l'intégration continue seulement"
      - "De la livraison continue"
      - "Du déploiement continu"
    correct: 2
    explanation: "La version est prête automatiquement, mais un humain choisit quand elle part : c'est la livraison continue."
  - prompt: "Un changement fusionné arrive en production vingt minutes plus tard, sans personne. C'est…"
    answers:
      - "De la livraison continue"
      - "Du déploiement continu"
    correct: 2
    explanation: "La dernière marche est automatique : tout changement qui passe les contrôles est déployé."
  - prompt: "Une banque veut un accord humain avant chaque mise en production. Peut-elle faire de la CI/CD ?"
    answers:
      - "Non, la CI/CD impose le déploiement automatique"
      - "Oui : intégration continue et livraison continue, avec la décision gardée par un humain"
    correct: 2
    explanation: "La livraison continue garde une décision humaine pour la dernière marche ; tout le reste est automatisé."
```

## 3 - Un pipeline enchaîne des étapes

Un **pipeline** est la description de ce travail, écrite dans un fichier rangé dans le dépôt. Il se déclenche tout seul, souvent à chaque `git push`, et enchaîne ses étapes.

```scene
lesson: assets/ci-cd-why.scene.json
step: pipeline
```

Si une étape échoue, les suivantes ne se lancent pas : un changement cassé ne va pas plus loin. Quand tout passe, le pipeline s'arrête sur une version prête (livraison continue) ou va jusqu'à la production (déploiement continu).

Le pipeline lui-même est un fichier versionné : il se relit et se modifie comme le code. C'est le même principe que l'**infrastructure as code**, qui décrit les serveurs dans des fichiers.

```quiz
title: "Que fait le pipeline ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "L'étape de construction réussit, mais un test échoue. Que se passe-t-il ensuite ?"
    answers:
      - "Le contrôle qualité et la livraison se lancent quand même"
      - "Les étapes suivantes ne se lancent pas"
    correct: 2
    explanation: "Une étape en échec arrête le pipeline : le changement cassé ne va pas plus loin, et son auteur est prévenu."
  - prompt: "Où est écrit ce que fait le pipeline ?"
    answers:
      - "Dans un fichier du dépôt, versionné avec le code"
      - "Dans la tête de la personne qui déploie"
      - "Dans un document à part, hors du dépôt"
    correct: 1
    explanation: "Le pipeline est décrit dans un fichier du dépôt : il se relit, se modifie et s'historise comme le code."
```

> ⚖️ **Le prix de l'automatisation.** Le déploiement continu n'est sûr qu'avec des tests fiables et un retour arrière rapide. Un pipeline coûte aussi : s'il dure trop longtemps, ou si des tests échouent au hasard, l'équipe cesse de lui faire confiance.

> 💡 **Remarque.** GitLab CI n'est qu'un outil parmi d'autres : GitHub Actions et Jenkins reposent sur les mêmes idées, avec une syntaxe différente. Les familles d'outils et leurs critères de choix sont dans [Forges et outils de CI/CD : se repérer et choisir](https://byte-layers.com/fr/bits/ci-cd-tools-landscape).

## Récap

- L'**intégration continue** construit et teste chaque petit changement, souvent : le code commun reste en état de marche.
- La **livraison continue** prépare une version prête ; un humain décide du départ. Le **déploiement continu** rend ce départ automatique.
- Un **pipeline** décrit ces étapes dans un fichier du dépôt ; une étape en échec arrête la suite.

Ce que l'on bâtit sur un pipeline (mesurer avec DORA, y mettre la sécurité, GitOps) : [Au-delà de la CI/CD : DORA, DevSecOps, IaC et GitOps](https://byte-layers.com/fr/bits/beyond-ci-cd).

> 📖 [GitLab CI/CD](https://docs.gitlab.com/ci/) · [Livraison et déploiement continus, par Atlassian](https://www.atlassian.com/continuous-delivery/principles/continuous-integration-vs-delivery-vs-deployment)

```ack
J'ai compris
```
