---
title: "Un pipeline rapide et sans répétition"
description: "À écrire."
tags:
  - lab
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Rendre le pipeline de la calculatrice plus rapide et plus facile à maintenir : un seul pipeline par changement, des jobs qui partent dès que possible, un cache qui se réutilise, une configuration factorisée."
  goal_verbs: [configure, run, observe, debug]
  level: intermediate
  profile: [learner, professional]
  knows: ["gitlab-first-pipeline", "cache-vs-artifacts", "pipeline-dag", "gitlab-ci-essentials"]
  subject: ["workflow:rules", "CI_PIPELINE_SOURCE", "CI_OPEN_MERGE_REQUESTS", "when: never", "rules:if", "rules:changes", "rules:exists", "needs", "interruptible", "cache:key:files", "cache:policy", "fallback_keys", "prefix", "extends", "job caché", "!reference", "ancres YAML", "include", "CI/CD Component", "inputs", "resource_group"]
  scaffold: kit
  scaffold_reason: "La calculatrice et son pipeline à stages sont donnés : l'objet est l'optimisation et la factorisation du .gitlab-ci.yml, pas l'application."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

# Un pipeline rapide et sans répétition
