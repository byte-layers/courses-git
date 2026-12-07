---
title: "Scanner la calculatrice dans le pipeline"
description: "À écrire."
tags:
  - lab
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Ajouter au pipeline de la calculatrice des scans de dépendances, de code et de secrets, en lire les rapports, puis les rendre bloquants à un seuil choisi."
  goal_verbs: [configure, run, observe, secure]
  level: intermediate
  profile: [learner, professional]
  knows: ["sast-sca-secrets", "gitlab-ci-fast-pipeline (needs, stages)"]
  subject: ["SCA", "SAST", "détection de secrets", "npm audit", "Trivy fs", "OSV-Scanner", "Semgrep", "gitleaks", "rapport en artefact", "allow_failure", "exit-code", "seuil de sévérité", "ignore-unfixed", "templates Jobs/SAST et Jobs/Secret-Detection", "Socket", "npm audit signatures", "épinglage par digest", "npm ci --ignore-scripts"]
  scaffold: kit
  scaffold_reason: "La calculatrice et le pipeline de l'étape 5 sont donnés ; l'apprenant écrit chaque job de scan, c'est l'objet du lab."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

# Scanner la calculatrice dans le pipeline
