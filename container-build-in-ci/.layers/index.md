---
title: "Construire une image dans un conteneur"
description: "À écrire."
tags:
  - bit
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Expliquer pourquoi construire une image dans un job conteneurisé pose un problème d'isolation, et choisir une méthode selon le runner : BuildKit rootless, Buildah, DinD ou socket."
  level: intermediate
  profile: professional
  knows: ["runner-executors", "Dockerfile (docker-dockerfile)"]
  subject: ["isolation", "privileged", "socket Docker", "DinD", "services", "DOCKER_HOST", "kaniko (déprécié)", "BuildKit rootless", "Buildah", "seccomp", "AppArmor", "security_opt", "VM éphémère", "Kata", "gVisor", "Sysbox", "Buildpacks", "tag immuable", "CI_COMMIT_SHA", "signature"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

# Construire une image dans un conteneur
