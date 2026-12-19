---
title: "GitLab CI : chercher les failles d'une application Node, puis bloquer le pipeline à un seuil de sévérité"
description: "Lab GitLab CI clé en main : lancer des jobs de scan donnés (npm audit, Trivy, gitleaks, Semgrep) sur la calculatrice, voir ce que chacun trouve et ce qu'il ne voit pas, les rendre bloquants à un seuil, corriger jusqu'au vert, puis vérifier les paquets et épingler les images."
tags:
  - lab
  - gitlab
  - ci
  - security
  - javascript
difficulty: intermediate
duration: 90
introTitle: "Le lab"
requires: "0.8.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Lancer des jobs de scan donnés (npm audit, Trivy fs, gitleaks, Semgrep) sur la calculatrice, lire ce que chacun trouve et ce qu'il ne voit pas, puis les rendre bloquants à un seuil et corriger jusqu'au vert, puis vérifier la signature des paquets et épingler les images par leur empreinte."
  goal_verbs: [run, observe, secure]
  level: intermediate
  profile: [learner, professional]
  knows: ["sast-sca-secrets", "gitlab-ci-fast-pipeline"]
  subject: ["SCA", "SAST", "détection de secrets", "npm audit", "--omit=dev", "--audit-level", "Trivy fs", "--severity", "--ignore-unfixed", "--exit-code", "gitleaks", "historique Git", "Semgrep", "allow_failure", "seuil de sévérité", "npm audit signatures", "épinglage par empreinte", "npm ci --ignore-scripts"]
  scaffold: kit
  scaffold_reason: "La calculatrice, son pipeline et chaque job de scan sont donnés : l'objet est ce que chaque scanner voit, ce qu'il ne voit pas, et le moment où il doit bloquer."
  exercise: given
  exercise_reason: "Un scanner se comprend en le voyant trouver, et rater : l'apprenant lance les jobs donnés, glisse un faux secret et un eval sur des branches d'essai, puis trouve deux valeurs (le seuil de sévérité, l'option qui fait échouer le job) pour rendre Trivy bloquant, et corrige la dépendance jusqu'au vert."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-19
---

La **calculatrice** est une petite application Node.js : des opérations (`add`, `subtract`, `multiply`) qui s'appuient sur la bibliothèque **lodash**, leurs tests et un script qui construit le code livré. Son pipeline GitLab CI, donné dans le kit, construit, vérifie, teste et livre une archive. Il ne cherche aucune faille. Or la calculatrice dépend d'une **vieille version de lodash**, avec des vulnérabilités connues.

Ce lab ajoute au pipeline quatre scanners, un par étape, chacun pour un risque : les **dépendances** (npm audit, Trivy), les **secrets** écrits dans le code (gitleaks), le **code** lui-même (Semgrep). Chaque job de scan est **donné** dans le kit : vous le lancez, puis vous lisez ce qu'il trouve. Deux branches d'essai lui glissent un faux secret, puis un `eval`, pour voir quel scanner les voit. Chaque expérience 🧪 suit le même fil : **lancer**, **observer**, puis répondre à une question sur ce que vous avez vu ; avant les plus surprenantes, vous **prédisez** d'abord ce qui va se passer. Ces questions sont notées : elles valident la section.

Au début, les scans **signalent** sans bloquer. À l'étape 05, ils **bloquent** : deux valeurs sont à trouver vous-même, le seuil de sévérité de Trivy et l'option qui fait échouer son job, puis vous corrigez la calculatrice jusqu'au vert.

| Étape | Ce que vous faites |
|---|---|
| 01 | Ouvrir le lab, publier la calculatrice sur un projet neuf |
| 02 | Scanner les dépendances avec npm audit et Trivy, comparer leurs rapports |
| 03 | Scanner les secrets avec gitleaks, glisser un faux secret, voir qu'il reste dans l'historique |
| 04 | Scanner le code avec Semgrep, glisser un `eval` que seul lui voit |
| 05 | Rendre les scans bloquants à un seuil, corriger lodash, retrouver le vert |
| 06 | Vérifier la signature des paquets, épingler les images par leur empreinte, voir une empreinte altérée échouer, ranger |

**Niveau** : vous savez lire un `.gitlab-ci.yml` avec `stages`, `needs`, `extends` et `allow_failure`. Le bit [SAST, SCA, secrets](https://byte-layers.com/fr/bits/sast-sca-secrets) donne les trois familles de scans ; le lab [Un pipeline plus rapide](https://byte-layers.com/fr/labs/gitlab-ci-fast-pipeline) construit le pipeline de départ, décrit à l'étape 01, sans être nécessaire.

**Ce qu'il faut** : VS Code avec l'extension byte_layers, un compte gitlab.com avec une clé SSH enregistrée, Git et `curl`. Node n'est pas nécessaire sur votre poste : tout tourne dans le pipeline.

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Ce lab lance une dizaine de pipelines ; les minutes de calcul de l'offre gratuite sont limitées ([page des tarifs](https://about.gitlab.com/pricing/)).

**Sous Windows**, utilisez le terminal **Git Bash**, livré avec Git, comme terminal de VS Code.
