---
title: "Construire, scanner et pousser l'image de la calculatrice"
description: "À écrire."
tags:
  - lab
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Construire l'image de la calculatrice dans le pipeline sans privilège, la pousser dans le Container Registry du projet avec un tag immuable, et la scanner."
  goal_verbs: [configure, run, deploy, secure, observe]
  level: intermediate
  profile: professional
  knows: ["container-build-in-ci", "gitlab-ci-security-scans", "docker-build-cache"]
  subject: ["Container Registry", "CI_REGISTRY", "CI_REGISTRY_IMAGE", "CI_JOB_TOKEN", "BuildKit rootless", "BUILDKITD_FLAGS", "buildctl-daemonless.sh", "config.json", "CI_COMMIT_SHA", "Trivy image", "Buildah", "storage.conf"]
  scaffold: kit
  scaffold_reason: "Le Dockerfile soigné est donné (npm ci --omit=dev --ignore-scripts, utilisateur non root) : le lab porte sur le job de build, pas sur l'écriture du Dockerfile, enseignée dans le stack docker."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

# Construire, scanner et pousser l'image de la calculatrice
