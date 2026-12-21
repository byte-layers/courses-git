---
title: "Sécuriser le pipeline Python"
description: "Lab GitLab CI sur un projet Python : ajouter une dépendance ancienne et la voir signalée par pip-audit, Trivy et OSV-Scanner, trouver un eval avec Semgrep, un faux secret dans l'historique avec Gitleaks, installer depuis un fichier de hashes et des images épinglées par digest, puis décider quel contrôle bloque le pipeline."
tags:
  - lab
  - gitlab
  - ci
  - python
  - security
difficulty: intermediate
duration: 75
introTitle: "Le lab"
requires: "0.4.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Ajouter au pipeline les contrôles de sécurité d'un projet Python (dépendances, code, secrets, intégrité des installations et des images), lire ce qu'ils trouvent, et décider lesquels bloquent."
  goal_verbs: [configure, secure, observe]
  level: intermediate
  profile: [learner, professional]
  knows: ["un pipeline factorisé avec extends et include (gitlab-ci-python-cache-reuse)", "les familles de contrôles en principe : SCA, SAST, secrets (sast-sca-secrets)"]
  subject: [SCA, SAST, "détection de secrets", CVE, sévérité, faux positif, pip-audit, Trivy, OSV-Scanner, Semgrep, Gitleaks, ".gitleaksignore", "GIT_DEPTH", allow_failure, "--exit-code", "artifacts:when always", "fichier de hashes", "--require-hashes", "image épinglée par digest", "chaîne d'approvisionnement"]
  scaffold: kit
  scaffold_reason: "Le sujet est la sécurité du pipeline, pas Python ni les outils eux-mêmes : le projet, la dépendance ancienne et le fichier de hashes sont donnés, l'apprenant écrit les jobs à partir de # TODO, provoque chaque détection, et règle lui-même ce qui bloque."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-08
---

Le pipeline d'`ipconvert` teste, construit et déploie vite. Il ne regarde pas encore ce qu'il installe ni ce qu'on lui pousse : une dépendance connue pour une faille, un appel dangereux dans le code, un mot de passe oublié dans un commit passeraient sans un mot. Dans ce lab, vous ajoutez un contrôle par famille, vous provoquez ce que chacun doit trouver, et vous choisissez ce qui arrête le pipeline.

Vous travaillez sur une branche `feat/security`, avec une merge request ouverte vers `develop`.

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Ouvrir la branche, ajouter une dépendance ancienne au projet | support, objectif |
| 02 | Analyser les dépendances : pip-audit, Trivy, OSV-Scanner | objectif, expérience |
| 03 | Analyser le code : Semgrep, sur un `eval` planté | objectif, expérience |
| 04 | Chercher les secrets dans tout l'historique : Gitleaks | objectif, expérience |
| 05 | Installer ce qui a été vérifié : fichier de hashes, images épinglées | objectif, support |
| 06 | Décider ce qui bloque, fusionner | objectif ; 06.1 moins guidée |

**Niveau** : vous avez fait le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse), ou vous dépliez « Récupérer le projet » à l'étape 01. Les trois familles de contrôles sont posées dans le bit [SAST, SCA, secrets, épinglage : sécuriser la chaîne logicielle](https://byte-layers.com/fr/bits/sast-sca-secrets) : ce lab les met dans le pipeline.

**Ce qu'il faut** : le projet `ipconvert` et son clone, Git et `curl`. En salle, prévoyez un token GitLab en lecture seule, pour les vérifications (étape 01). Les outils tournent dans les jobs, rien à installer sur votre poste.

**Vos fichiers** vivent dans `~/byte-layers/git/ci-python/ipconvert`. Chaque « À écrire » donne la documentation de l'outil, un indice et la solution en dernier recours ; la section 06.1 est moins guidée.

**Sous Windows**, tapez les commandes dans le terminal **Git Bash**, livré avec Git.

Le projet reçoit volontairement une faille connue et un faux secret. Si votre projet est sur gitlab.com, la dernière étape vous fait le passer en privé ou le supprimer.
