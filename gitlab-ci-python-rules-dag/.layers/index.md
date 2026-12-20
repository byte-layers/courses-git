---
title: "GitLab CI : décider quand un pipeline et ses jobs tournent"
description: "Lab GitLab CI sur un projet Python : un seul pipeline par commit avec workflow:rules, des jobs qui n'entrent qu'au bon moment avec rules, des jobs en parallèle avec needs, des pipelines dépassés annulés avec interruptible. Trois configurations proposées ont un défaut que GitLab ne signale pas : à vous de le trouver."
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
  goal: "Décider quand un pipeline et ses jobs existent (workflow:rules, rules:if, rules:changes, rules:exists) et quand ils démarrent ou s'annulent (needs, interruptible), et repérer dans une configuration proposée le réglage faux qu'aucune erreur ne signale."
  goal_verbs: [configure, observe, measure, review]
  level: intermediate
  profile: [learner, professional]
  knows: ["un pipeline Python en deux stages avec cache (gitlab-ci-python-first-pipeline)", "ouvrir une merge request (gitlab-python-project-setup)"]
  subject: [pipeline de branche, pipeline de merge request, CI_PIPELINE_SOURCE, CI_COMMIT_BRANCH, CI_DEFAULT_BRANCH, CI_OPEN_MERGE_REQUESTS, "workflow:rules", "when: never", "rules:if", "when: manual", allow_failure, "rules:changes", "rules:exists", only/except, DAG, needs, Job dependencies, interruptible, Auto-cancel redundant pipelines]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le projet vient des labs précédents. Les configurations sont données ; l'apprenant les met à l'épreuve, corrige celles qui ont un défaut, et écrit needs lui-même."
  exercise: write
  source: "gitops-lab-2606, J1-GITLAB/J1-2-SERIOUS-TIPS.md, parties 1 à 3"
  source_use: adapt
  source_reason: "Python et ipconvert au lieu de JavaScript ; les quatre manips du chapitre sont reprises ; celle de rules:changes finit sur un changement de la commande des tests au lieu d'un fichier de code, pour montrer l'oubli ; trois configurations sont proposées avec un défaut silencieux à trouver ; le déploiement manuel part d'une consigne écrite par l'apprenant"
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-20
---

Un pipeline GitLab qui lance tout à chaque push gaspille du temps : des tests relancés pour une faute dans le README, des jobs qui attendent sans raison, des pipelines qui finissent alors qu'un push plus récent les a rendus inutiles. Quelques lignes de configuration règlent cela. Mais une règle fausse ne provoque pas d'erreur : le pipeline reste vert, et les tests n'ont pas tourné.

Ce lab travaille sur `ipconvert`, un petit script Python qui convertit des adresses IPv4 en IPv6 et inversement. Son pipeline a deux jobs : `build-app` installe les dépendances, `unit-test-job` lance les tests. Vous décidez **quand** le pipeline existe, **quand** chaque job y entre et **quand** il démarre.

À trois reprises, vous recevez une configuration plausible, comme en donnerait un assistant de code ou un collègue pressé. GitLab l'accepte, et elle a un défaut. Vous la mettez à l'épreuve, vous trouvez le défaut et vous le corrigez.

| Étape | Ce que vous faites |
|---|---|
| 01 | Compter les pipelines d'un commit, puis corriger les règles qui décident de leur existence |
| 02 | Commander un déploiement manuel, trouver ce que les tests ne voient pas, ajouter un job selon un fichier |
| 03 | Mesurer ce que `needs` fait gagner, annuler les pipelines dépassés, fusionner jusqu'à `main` |

**Niveau** : vous avez écrit le pipeline à deux stages du lab [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), ou vous dépliez « Récupérer le projet » à l'étape 01. Vous n'écrivez pas de Python. Le principe des stages et du graphe de jobs est dans le bit [Stages ou DAG : quand un job démarre](https://byte-layers.com/fr/bits/pipeline-dag).

**Ce qu'il faut** : le projet `ipconvert` et son clone (`~/byte-layers/git/ci-python/ipconvert`), Git et `curl`. Un assistant de code est facultatif, à l'étape 02 seulement. En salle, prévoyez un token GitLab en lecture seule, pour les vérifications (étape 01). **Sous Windows**, utilisez le terminal **Git Bash**.

L'aide diminue : les défauts des étapes 01 et 02 viennent avec une piste, celui de 03.2 avec un objectif et la documentation. Chaque correction a un indice, puis la solution en dernier recours.
