---
title: "Créer son premier pipeline Python"
description: "Lab GitLab CI clé en main : lancer un .gitlab-ci.yml donné qui installe les dépendances Python avec pip et lance pytest à chaque push, lire le pipeline et ses logs, le casser exprès, le découper en deux stages reliés par un cache, puis livrer une archive en artefact."
tags:
  - lab
  - gitlab
  - ci
  - python
difficulty: beginner
duration: 60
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

Le script `ipconvert` a ses tests, mais personne ne les lance : il faut y penser, avoir le bon Python, les bonnes dépendances. Dans ce lab, vous confiez ce travail à GitLab. Un fichier `.gitlab-ci.yml` à la racine du projet décrit un **pipeline** ; à chaque `git push`, GitLab le lance sur un **runner**, une machine qui exécute les commandes, et affiche le résultat dans le projet et dans les merge requests. C'est ce qui ferme l'issue « Tester automatiquement à chaque push ».

Chaque version du pipeline est **donnée** dans le kit : vous ne l'écrivez pas, vous la lancez, vous la cassez exprès et vous lisez ce que fait GitLab. Chaque expérience 🧪 suit le même fil : **prédire** ce qui va se passer, **lancer**, **observer**, puis répondre à une question sur ce que vous avez vu. Ces questions sont notées : elles valident la section. Un seul geste vous demande de modifier le pipeline, à l'étape 04.

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Ouvrir le lab, cloner votre projet | support |
| 02 | Lancer un pipeline d'un job, lire son log, casser un test exprès | objectif, deux expériences |
| 03 | Le découper en deux stages, voir le second échouer, partager l'environnement par un cache | objectif, deux expériences |
| 04 | Livrer une archive en artefact, y ajouter un fichier, voir qu'elle n'est pas produite si un test échoue | objectif, deux expériences |
| 05 | Fusionner dans `main` par une merge request | objectif |

**Niveau** : vous avez fait le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), ou vous suivez le rattrapage de l'étape 01. Pour le principe d'un pipeline et d'un runner, les bits [CI/CD : automatiser les tests et la livraison](https://byte-layers.com/fr/bits/ci-cd-why) et [Les runners : qui exécute vos pipelines](https://byte-layers.com/fr/bits/gitlab-runner). Vous n'écrivez pas de Python : le lab explique les commandes Python que lance le pipeline.

**Ce qu'il faut** : VS Code avec l'extension byte_layers, votre compte GitLab et le projet `ipconvert` **public** du lab précédent, Git et `curl`. Python n'est pas nécessaire sur votre poste.

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Les minutes de calcul sont limitées ; le détail est sur la [page des tarifs](https://about.gitlab.com/pricing/).

**Sous Windows**, utilisez le terminal **Git Bash**, livré avec Git, comme terminal de VS Code.
