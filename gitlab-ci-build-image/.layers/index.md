---
title: "GitLab CI : construire l'image Docker d'une app Node, la pousser au registre, la scanner"
description: "Lab GitLab CI clé en main : lancer un job donné qui construit l'image Docker de la calculatrice, une petite API Node, sans démon Docker avec BuildKit rootless, la pousse dans le Container Registry du projet avec un tag par commit, la lance chez soi, puis la scanne avec Trivy en cassant exprès l'image de base et le Dockerfile."
tags:
  - lab
  - gitlab
  - ci
  - docker
  - javascript
difficulty: intermediate
duration: 75
introTitle: "Le lab"
requires: "0.8.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Lancer dans le pipeline un job donné qui construit l'image de la calculatrice sans privilège, la pousse dans le Container Registry du projet avec un tag immuable et la scanne, en cassant exprès chaque maillon pour voir ce qu'il garantit."
  goal_verbs: [run, observe, configure]
  level: intermediate
  profile: professional
  knows: ["container-build-in-ci", "gitlab-ci-security-scans", "docker-build-cache"]
  subject: ["Container Registry", "CI_REGISTRY", "CI_REGISTRY_IMAGE", "CI_JOB_TOKEN", "BuildKit rootless", "BUILDKITD_FLAGS", "buildctl-daemonless.sh", "config.json", "CI_COMMIT_SHA", "Trivy image", "trivy config"]
  scaffold: kit
  scaffold_reason: "Le Dockerfile soigné est donné (npm ci --omit=dev --ignore-scripts, utilisateur non root) : le lab porte sur le job de build, pas sur l'écriture du Dockerfile, enseignée dans le stack docker."
  exercise: given
  exercise_reason: "Le sujet est la chaîne de l'image dans la CI, pas l'écriture du YAML : chaque version du pipeline est donnée, l'apprenant la lance, casse exprès un maillon et lit ce que fait GitLab ; un seul blanc, le tag de l'image, à trouver."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-13
---

La **calculatrice** est une petite API Node.js : un serveur HTTP qui additionne, soustrait ou multiplie deux nombres (`/add?a=2&b=3` répond `5`). Son pipeline GitLab CI, donné dans le kit, la teste et livre une archive : il reprend l'essentiel de celui des labs GitLab CI précédents de la série, sans leurs scans. En production, ce qu'on déploie est le plus souvent une **image de conteneur** : le code, ses dépendances et de quoi le lancer, dans un seul objet qu'un serveur ou un cluster télécharge et démarre. Ce lab fait construire cette image par le pipeline, la range dans le **Container Registry** du projet et la scanne avant qu'on s'en serve.

Construire une image dans un job n'a rien d'évident : un job tourne déjà dans un conteneur, et `docker build` y demande un démon Docker qui n'y est pas. Le pipeline utilise **BuildKit rootless**, le moteur de construction de Docker lancé sans démon et sans droits root. Le bit [Construire une image dans un pipeline](https://byte-layers.com/fr/bits/container-build-in-ci) compare les façons de faire ; ce lab en pratique une.

Chaque version du pipeline est **donnée** dans le kit : vous la lancez, vous cassez exprès un maillon et vous lisez ce que fait GitLab. Chaque expérience 🧪 suit le même fil : **lancer**, **observer**, puis répondre à une question sur ce que vous avez vu ; avant les plus surprenantes, vous **prédisez** d'abord ce qui va se passer. Ces questions sont notées : elles valident la section. Une seule valeur est à trouver vous-même, le tag de l'image, à l'étape 03.

| Étape | Ce que vous faites |
|---|---|
| 01 | Ouvrir le lab, publier la calculatrice sur un projet neuf |
| 02 | Voir `docker build` échouer dans un job, puis construire l'image avec BuildKit rootless |
| 03 | Pousser l'image dans le registre avec un tag par commit, voir la poussée refusée sans identifiants, lancer l'image chez vous, compter les tags |
| 04 | Scanner l'image et le Dockerfile avec Trivy, les faire échouer exprès |
| 05 | Construire sur votre propre runner, signer l'image, ranger |

**Niveau** : vous savez écrire un Dockerfile et vous connaissez le cache de construction (stack Docker, [Le cache de construction](https://byte-layers.com/fr/skills/docker-build-cache)), et vous avez lu le bit [Construire une image dans un pipeline](https://byte-layers.com/fr/bits/container-build-in-ci). Vous savez lire un `.gitlab-ci.yml` avec `stages`, `needs`, `cache` et `artifacts`, et vous savez ce que font les scans d'un pipeline (SAST, analyse des dépendances, détection de secrets), que présente le lab [Chercher les failles d'une application Node](https://byte-layers.com/fr/labs/gitlab-ci-security-scans) : le pipeline de départ, donné, est décrit à l'étape 01.

**Ce qu'il faut** : VS Code avec l'extension byte_layers, un compte gitlab.com, Git, `curl`, et Docker sur votre poste pour lancer l'image à l'étape 03 (Docker Desktop sous macOS et Windows).

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Ce lab lance une dizaine de pipelines ; les minutes de calcul de l'offre gratuite sont limitées ([page des tarifs](https://about.gitlab.com/pricing/)).

**Sous Windows**, utilisez le terminal **Git Bash**, livré avec Git, comme terminal de VS Code.
