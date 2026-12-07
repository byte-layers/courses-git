---
title: "Livrer la calculatrice"
description: "À écrire."
tags:
  - challenge
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Prouver en autonomie qu'on sait écrire un pipeline GitLab complet : un pipeline par changement, des jobs en DAG, des scans, une image taguée par commit et un environnement de review qui s'arrête."
  goal_verbs: [configure, run, deploy, secure]
  level: intermediate
  profile: [learner, professional]
  knows: ["les labs des étapes 5 à 8"]
  subject: ["workflow:rules", "needs", "cache:key:files", "scans", "Container Registry", "CI_COMMIT_SHA", "environment", "on_stop", "auto_stop_in"]
  delivery: platform
  proof: verify
  validated_by: boris
  validated_on: 2026-12-07
---

# Livrer la calculatrice
