---
title: "GitLab CI : lancer les tests d'un projet Python à chaque push"
description: "Lab GitLab CI : écrire un .gitlab-ci.yml qui installe les dépendances Python avec pip et lance pytest à chaque push, lire le pipeline et ses logs, le faire échouer, puis le découper en deux stages qui partagent l'environnement par un cache."
tags:
  - lab
  - gitlab
  - ci
  - python
difficulty: beginner
duration: 45
introTitle: "Le lab"
requires: "0.4.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Écrire un premier .gitlab-ci.yml qui installe les dépendances Python avec pip et lance les tests pytest à chaque push, puis le découper en deux stages qui partagent l'environnement par un cache."
  goal_verbs: [configure, test, observe]
  level: beginner
  profile: [learner, professional]
  knows: ["le projet ipconvert du lab gitlab-python-project-setup, ou les commandes du pli « Récupérer le projet » de la première étape", "ce qu'est un pipeline (ci-cd-why)", "ce qu'est un runner (gitlab-runner)"]
  subject: [.gitlab-ci.yml, Pipeline editor, stages, job, image, script, runner partagé, tags, pipeline, "Build > Pipelines", log de job, venv, "pip install -r", requirements.txt, pytest, cache, paths, allow_failure]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le projet et son code viennent du lab gitlab-python-project-setup ; l'apprenant écrit le pipeline à partir de # TODO, et ne lit le Python que pour comprendre ce que les jobs lancent."
  source: "gitops-lab-2606, J1-GITLAB/J1-1-FIRST-PIPELINE.md (chapitre confié par Boris, déjà joué en formation)"
  source_use: adapt
  source_reason: "Python et ipconvert au lieu de JavaScript ; projet créé au lab précédent ; pipeline écrit sur develop ; huit expériences ajoutées (lire le log, un test en échec, l'échec sans cache ; puis, à la demande de Boris, changer d'image, inverser les stages, allow_failure, image sous default, cache sur un seul job) ; phase 2 à écrire (règles : guidage qui décroît, profil professional) ; merge request finale en support, seule l'observation du pipeline dans la MR est nouvelle"
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-13
---

Un projet a des tests, mais rien n'oblige à les lancer : on oublie, on n'a pas la bonne version de Python, et une erreur arrive dans `main` sans que personne l'ait vue. Une **intégration continue** (CI) règle cela : à chaque `git push`, un serveur lance les tests et affiche le résultat dans le projet et dans chaque merge request.

Ce lab le fait avec **GitLab CI** sur `ipconvert`, le petit script Python du lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup) : une quinzaine de lignes qui écrivent une adresse IPv4 en notation IPv6 et inversement, avec ses tests `pytest`. Ce lab-là a créé le projet sur gitlab.com, une branche `develop` et l'issue #2, « Tester automatiquement à chaque push » : c'est elle que ce lab ferme.

| Étape | Ce que vous faites |
|---|---|
| 01 | Reprendre le projet |
| 02 | Écrire un pipeline d'un seul job, lire son log, faire échouer un test |
| 03 | Le découper en deux stages reliés par un cache, puis fusionner dans `main` |

**Niveau** : vous avez fait le lab précédent, ou vous dépliez « Récupérer le projet » à l'étape 01. Pour le principe d'un pipeline et d'un runner : [CI/CD : automatiser les tests et la livraison](https://byte-layers.com/fr/bits/ci-cd-why) et [Les runners : qui exécute vos pipelines](https://byte-layers.com/fr/bits/gitlab-runner). Vous n'écrivez pas de Python.

**Ce qu'il faut** : le compte GitLab et le clone du lab précédent (`~/byte-layers/git/ci-python/ipconvert`), Git et `curl`. En salle, prévoyez un token GitLab en lecture seule, pour les vérifications (étape 01). Sur gitlab.com, les **runners partagés** exécutent les jobs : rien à installer. Si un job vous demande de valider votre compte, suivez le lien affiché (numéro de téléphone ou carte bancaire, non débitée). **Sous Windows**, utilisez le terminal **Git Bash**.
