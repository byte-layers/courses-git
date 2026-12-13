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
  goal: "Lancer un premier pipeline GitLab CI sur un projet Python à partir d'un .gitlab-ci.yml donné, lire ce qu'il fait et le faire échouer exprès, puis le faire évoluer en deux stages reliés par un cache et un troisième qui livre une archive en artefact."
  goal_verbs: [run, observe, configure]
  level: beginner
  profile: learner
  knows: ["le projet ipconvert du lab gitlab-python-project-setup, ou la page de rattrapage", "Git : clone, commit, push", "ce qu'est un pipeline (ci-cd-why)", "ce qu'est un runner (gitlab-runner)"]
  subject: [.gitlab-ci.yml, Pipeline editor, stages, job, image, script, runner partagé, pipeline, "Build > Pipelines", log de job, venv, "pip install -r", pytest, cache, paths, artifacts, expire_in, merge request]
  scaffold: kit
  scaffold_reason: "Le sujet est la CI GitLab : le code d'ipconvert, ses tests et chaque version du pipeline sont donnés dans le kit ; l'apprenant les lance, les casse exprès et lit ce que fait GitLab."
  exercise: given
  exercise_reason: "Pour ce public, écrire du YAML ligne à ligne apprend la syntaxe plus que la CI ; ce qui se retient, c'est la cause et l'effet : chaque partie fait prédire, lancer, observer et expliquer, avec une question d'observation notée, et un seul geste de modification (le contenu de l'archive)."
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
