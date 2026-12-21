---
title: "Accélérer et factoriser le pipeline Python"
description: "Lab GitLab CI sur un projet Python : un cache à clé sur requirements.txt, mesuré, un rapport de tests en artefact garanti, un job qui montre pourquoi on ne compte jamais sur le cache, un YAML factorisé avec extends, !reference et include, puis un déploiement sérialisé avec resource_group."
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
  goal: "Accélérer le pipeline avec un cache à clé sur les fichiers requirements, conserver les résultats en artefacts, factoriser le YAML (extends, !reference, ancres, include) et sérialiser un déploiement avec resource_group."
  goal_verbs: [configure, observe, measure]
  level: intermediate
  profile: [learner, professional]
  knows: ["workflow:rules, needs et interruptible (gitlab-ci-python-rules-dag)", "la différence cache / artefact en principe (cache-vs-artifacts)"]
  subject: ["cache:key:files", "policy pull-push", "policy pull", fallback_keys, prefix, artefact, "artifacts:when always", "artifacts:reports:junit", extends, job caché, "!reference", ancre YAML, include local, include template, CI/CD component, inputs, Full configuration, tags, concurrent, executor, resource_group, waiting for resource]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le code de l'outil et ses tests sont donnés, l'apprenant crée le projet et écrit le pipeline à partir de # TODO ; il ne lit le Python que pour comprendre ce que les jobs lancent."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-08
---

Le pipeline d'`ipconvert` est juste et ne lance que ce qu'il faut. Il reste deux défauts que tout pipeline finit par avoir. Il réinstalle ses dépendances plus souvent que nécessaire, avec un cache sans clé qui peut servir un `.venv/` périmé. Et son fichier grossit en se répétant : chaque job redit son image, son cache, ses règles. Dans ce lab, vous réglez les deux, puis vous empêchez deux déploiements de se chevaucher.

Vous travaillez sur une branche `feat/cache`, avec une merge request ouverte vers `develop`.

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Donner au cache une clé tirée de `requirements.txt`, mesurer ce qu'il fait gagner | support, objectif, expérience |
| 02 | Garder le rapport des tests en artefact, et voir un job qui compte à tort sur le cache | objectif, expérience |
| 03 | Factoriser le fichier : `extends`, `!reference`, ancres, `include` | objectif ; 03.1 moins guidée |
| 04 | Lire où tournent les jobs, sérialiser un déploiement avec `resource_group`, protéger `deploy:prod`, fusionner | support, expérience, objectif ; 04.3 moins guidée |

**Niveau** : vous avez fait le lab [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag), ou vous dépliez « Récupérer le projet » à l'étape 01. La différence entre cache et artefact est posée dans le bit [Cache ou artefacts : partager des fichiers entre jobs](https://byte-layers.com/fr/bits/cache-vs-artifacts) : ce lab la fait constater.

**Ce qu'il faut** : le projet `ipconvert` et son clone, Git et `curl`. En salle, prévoyez un token GitLab en lecture seule, pour les vérifications (étape 01).

**Vos fichiers** vivent dans `~/byte-layers/git/ci-python/ipconvert`. Chaque « À écrire » donne la documentation de GitLab, un indice et la solution en dernier recours ; les sections 03.1 et 04.3 sont moins guidées.

**Sous Windows**, tapez les commandes dans le terminal **Git Bash**, livré avec Git.
