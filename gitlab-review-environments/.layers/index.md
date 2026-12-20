---
title: "GitLab CI : une review app par merge request, qui s'arrête seule"
description: "Lab GitLab CI clé en main : lancer un job donné qui déploie une review app de la calculatrice pour chaque merge request, la voir dans la merge request, l'arrêter de trois façons (bouton, délai, fusion), empêcher deux déploiements à la fois, puis la déployer pour de vrai sur votre propre runner."
tags:
  - lab
  - gitlab
  - ci
  - javascript
difficulty: intermediate
duration: 75
introTitle: "Le lab"
requires: "0.8.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Lancer un job donné qui crée un environnement de review par merge request, le voir dans la MR et l'arrêter de trois façons."
  goal_verbs: [run, observe, configure]
  level: intermediate
  profile: [learner, professional]
  knows: ["review-apps", "gitlab-ci-fast-pipeline"]
  subject: ["environment:name", "CI_COMMIT_REF_SLUG", "environment:url", "on_stop", "environment:action stop", "auto_stop_in", "resource_group", "pipeline de merge request", "Operate > Environments", "widget de MR"]
  scaffold: kit
  scaffold_reason: "Le pipeline de déploiement est donné ; le déploiement est simulé dans le tronc commun pour ne dépendre d'aucune machine, réel en fin de lab sur un runner à soi."
  exercise: given
  exercise_reason: "Les environnements se comprennent en les voyant naître et s'arrêter : l'apprenant lance un pipeline donné, trouve deux valeurs (la variable qui nomme l'environnement par branche, le délai d'arrêt automatique), arrête l'environnement de trois façons et lance deux déploiements en même temps, pour voir ce que changent on_stop, auto_stop_in et resource_group."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-20
---

La **calculatrice** est une petite application Node.js : des opérations (`add`, `subtract`, `multiply`) et un serveur HTTP qui les sert (`/add?a=2&b=3` répond `{"result":5}`). Son pipeline GitLab CI, donné dans le kit, la teste et livre une archive.

Quand quelqu'un propose un changement par une **merge request**, les relecteurs lisent le code. Ils le comprennent mieux s'ils peuvent aussi l'essayer. Une **review app** est une copie de l'application déployée pour cette branche seule, à une adresse à elle, qui disparaît quand la branche a fini son travail. GitLab la range dans un **environnement** : un nom, une adresse, un état (*available*, *stopped*), visible dans la merge request et dans **Operate**, **Environments**. Le bit [Un environnement par branche](https://byte-layers.com/fr/bits/review-apps) en donne les notions ; ce lab les met en œuvre.

Dans ce lab, la review app est une **page web statique** qui embarque le code des opérations de la branche : le job la publie en **artefact**, et gitlab.io, le domaine de GitLab Pages, sert cet artefact à une adresse propre au job. Le déploiement est donc simulé : aucune machine n'est nécessaire, et la page se calcule bien avec le code de la branche. À l'étape 05, vous déployez le vrai serveur dans un conteneur, sur votre propre runner.

Chaque version du pipeline est **donnée** dans le kit : vous la lancez, vous arrêtez l'environnement, vous provoquez deux déploiements simultanés, et vous lisez ce que fait GitLab. Chaque expérience 🧪 suit le même fil : **lancer**, **observer**, puis répondre à une question sur ce que vous avez vu ; avant les plus surprenantes, vous **prédisez** d'abord ce qui va se passer. Ces questions sont notées : elles valident la section. Deux valeurs sont à trouver vous-même : la variable qui donne son nom à l'environnement, à l'étape 02, et le délai d'arrêt automatique, à l'étape 03.

| Étape | Ce que vous faites |
|---|---|
| 01 | Ouvrir le lab, publier la calculatrice sur un projet neuf |
| 02 | Lancer une review app pour une merge request, la voir dans la merge request et l'essayer |
| 03 | Arrêter l'environnement de trois façons : un bouton, un délai, la fusion |
| 04 | Voir deux déploiements tourner à la fois, puis un seul avec `resource_group` |
| 05 | Déployer le vrai serveur sur votre propre runner, ranger |

**Niveau** : vous savez lire un `.gitlab-ci.yml` avec `stages`, `needs`, `rules` et `artifacts`, que pratique le lab [Un pipeline plus rapide, retouche par retouche](https://byte-layers.com/fr/labs/gitlab-ci-fast-pipeline), et vous savez ouvrir une merge request. Vous avez lu le bit [Un environnement par branche](https://byte-layers.com/fr/bits/review-apps). L'étape 05 construit l'image Docker de la calculatrice sur votre poste : le lab [Construire, pousser et scanner l'image](https://byte-layers.com/fr/labs/gitlab-ci-build-image) la présente, sans être nécessaire. Le pipeline de départ, donné, est décrit à l'étape 01.

**Ce qu'il faut** : VS Code avec l'extension byte_layers, un compte gitlab.com, Git et `curl`. Pour l'étape 05 seulement : Docker sur votre poste et un runner GitLab qui y tourne, comme dans le lab [Un runner GitLab sur son poste](https://byte-layers.com/fr/labs/gitlab-runner-local).

Sur gitlab.com, les jobs sont exécutés par des **runners partagés** : vous n'avez rien à installer avant l'étape 05. Si un job échoue en vous demandant de valider votre compte, suivez le lien affiché : GitLab demande par exemple un numéro de téléphone ou une carte bancaire, qui ne sera pas débitée. Ce lab lance une quinzaine de pipelines ; les minutes de calcul de l'offre gratuite sont limitées ([page des tarifs](https://about.gitlab.com/pricing/)).

**Sous Windows**, utilisez le terminal **Git Bash**, livré avec Git, comme terminal de VS Code.
