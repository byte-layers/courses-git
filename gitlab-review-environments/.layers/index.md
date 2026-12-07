---
title: "Une review app par merge request"
description: "À écrire."
tags:
  - lab
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Ajouter au pipeline de la calculatrice un environnement de review par merge request, qui s'affiche dans la MR et s'arrête seul."
  goal_verbs: [configure, deploy, run, observe]
  level: intermediate
  profile: [learner, professional]
  knows: ["review-apps", "gitlab-ci-fast-pipeline (workflow:rules, resource_group)"]
  subject: ["environment:name", "CI_COMMIT_REF_SLUG", "environment:url", "on_stop", "environment:action stop", "auto_stop_in", "resource_group", "pipeline de merge request", "Operate > Environments", "widget de MR"]
  scaffold: kit
  scaffold_reason: "Le pipeline de l'étape 5 est donné ; le déploiement est simulé dans le tronc commun pour ne dépendre d'aucune machine."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

# Une review app par merge request
