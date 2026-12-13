---
title: "Décider quand un job tourne"
description: "Lab GitLab CI sur un projet Python : un seul pipeline par commit avec workflow:rules, des jobs qui ne tournent qu'au bon moment avec rules:if, rules:changes et rules:exists, puis des jobs qui démarrent dès que leurs dépendances sont prêtes avec needs, et des pipelines dépassés annulés avec interruptible."
tags:
  - lab
  - gitlab
  - ci
  - python
difficulty: intermediate
duration: 60
introTitle: "Le lab"
requires: "0.4.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Décider quand un pipeline et ses jobs existent (workflow:rules, rules:if, rules:changes, rules:exists) et faire démarrer chaque job dès que ses dépendances sont prêtes (needs, interruptible), en constatant l'effet sur le nombre de pipelines et leur durée."
  goal_verbs: [configure, observe, measure]
  level: intermediate
  profile: [learner, professional]
  knows: ["un pipeline Python en deux stages avec cache (gitlab-ci-python-first-pipeline)", "ouvrir une merge request (gitlab-python-project-setup)"]
  subject: [pipeline de branche, pipeline de merge request, CI_PIPELINE_SOURCE, CI_COMMIT_BRANCH, CI_DEFAULT_BRANCH, CI_OPEN_MERGE_REQUESTS, "workflow:rules", "when: never", "rules:if", "when: manual", "rules:changes", "rules:exists", only/except, DAG, needs, Job dependencies, interruptible, Auto-cancel redundant pipelines]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le code de l'outil et ses tests sont donnés, l'apprenant crée le projet et écrit le pipeline à partir de # TODO ; il ne lit le Python que pour comprendre ce que les jobs lancent."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-08
---

Le pipeline d'`ipconvert` lance tout, à chaque push, dans l'ordre des stages. C'est juste, mais c'est du temps de runner : des tests relancés quand seul le README change, des jobs qui attendent un stage entier alors qu'ils n'en ont pas besoin, des pipelines qui finissent alors qu'un push plus récent les rend inutiles. Sur gitlab.com, ces minutes sont comptées. Dans ce lab, vous décidez **quand** un pipeline existe, **quand** chaque job y entre, et **quand** il démarre.

Vous travaillez sur une branche `feat/rules`, avec une merge request ouverte vers `develop`, comme une équipe qui prépare un changement.

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Ouvrir la merge request, n'avoir qu'un pipeline par commit avec `workflow:rules` | support, puis objectif |
| 02 | Faire entrer un job selon la branche, les fichiers changés, ou la présence d'un fichier | objectif, avec une expérience |
| 03 | Mesurer stages contre `needs`, annuler les pipelines dépassés, fusionner jusqu'à `main` | objectif, avec des expériences ; 03.2 moins guidée |

**Niveau** : vous avez écrit le pipeline à deux stages du lab [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), ou vous dépliez « Récupérer le projet » à l'étape 01. Le principe des stages et du DAG est dans le bit [Stages ou DAG : quand un job démarre](https://byte-layers.com/fr/bits/pipeline-dag).

**Ce qu'il faut** : le projet `ipconvert` et son clone, Git et `curl`.

**Vos fichiers** vivent dans `~/byte-layers/git/ci-python/ipconvert`. Chaque « À écrire » donne le lien vers la documentation de GitLab, un indice, puis la solution en dernier recours. La section 03.2 est moins guidée : un objectif et une vérification.

**Sous Windows**, tapez les commandes dans le terminal **Git Bash**, livré avec Git.
