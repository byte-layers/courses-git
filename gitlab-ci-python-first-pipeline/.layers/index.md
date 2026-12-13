---
title: "Créer son premier pipeline Python"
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
  knows: ["le projet ipconvert du lab gitlab-python-project-setup, ou la page de rattrapage liée à la première étape", "ce qu'est un pipeline (ci-cd-why)", "ce qu'est un runner (gitlab-runner)"]
  subject: [.gitlab-ci.yml, Pipeline editor, stages, job, image, script, runner partagé, tags, pipeline, "Build > Pipelines", log de job, venv, "pip install -r", requirements.txt, pytest, cache, paths]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le projet et son code viennent du lab gitlab-python-project-setup ; l'apprenant écrit le pipeline à partir de # TODO, et ne lit le Python que pour comprendre ce que les jobs lancent."
  source: "gitops-lab-2606, J1-GITLAB/J1-1-FIRST-PIPELINE.md (chapitre confié par Boris, déjà joué en formation)"
  source_use: adapt
  source_reason: "Python et ipconvert au lieu de JavaScript ; projet créé au lab précédent ; pipeline écrit sur develop ; trois expériences ajoutées (lire le log, un test en échec, l'échec sans cache) ; phase 2 à écrire (règles : guidage qui décroît, profil professional) ; merge request finale en support, seule l'observation du pipeline dans la MR est nouvelle"
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-13
---

Le script `ipconvert` a ses tests, mais personne ne les lance : il faut y penser, avoir le bon Python, les bonnes dépendances. Dans ce lab, vous confiez ce travail à GitLab. Un fichier `.gitlab-ci.yml` à la racine du projet décrit un **pipeline** ; à chaque `git push`, GitLab le lance sur un **runner**, une machine qui exécute les commandes, et affiche le résultat dans le projet et dans les merge requests. C'est ce qui ferme l'issue #2, « Tester automatiquement à chaque push ».

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Reprendre le projet | support |
| 02 | Revoir ce que le pipeline lance, écrire un pipeline d'un seul job dans GitLab, le lire, le faire échouer | support, objectif, deux expériences |
| 03 | Le découper en deux stages, partager l'environnement par un cache, fusionner par une merge request | objectif |

**Niveau** : vous avez fait le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), ou vous suivez la page de rattrapage (lien à l'étape 01). Pour le principe d'un pipeline et d'un runner, les bits [CI/CD : automatiser les tests et la livraison](https://byte-layers.com/fr/bits/ci-cd-why) et [Les runners : qui exécute vos pipelines](https://byte-layers.com/fr/bits/gitlab-runner). Vous n'écrivez pas de Python : le pipeline lance les commandes Python que le lab vous explique.

**Ce qu'il faut** : le compte GitLab et le clone du lab précédent, Git et `curl`. Python n'est toujours pas nécessaire sur votre poste.

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Les minutes de calcul sont limitées ; le détail est sur la [page des tarifs](https://about.gitlab.com/pricing/).

**Vos fichiers** vivent dans `~/byte-layers/git/ci-python/ipconvert`. Vous écrivez vous-même le fichier du pipeline à partir de ses `# TODO` ; la solution est disponible en dernier recours.

**Sous Windows**, tapez les commandes dans le terminal **Git Bash**, livré avec Git.
