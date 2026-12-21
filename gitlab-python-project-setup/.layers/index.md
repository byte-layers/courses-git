---
title: "Préparer un projet GitLab avant sa CI"
description: "Lab GitLab : créer un groupe et un projet avec son README, écrire deux issues, cloner et publier un petit script Python, travailler sur une branche develop, protéger les branches, puis fusionner develop dans main par une merge request qui ferme une issue."
tags:
  - lab
  - gitlab
  - git
  - python
difficulty: beginner
duration: 45
introTitle: "Le lab"
requires: "0.4.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Mettre en place un projet GitLab prêt à recevoir une CI : groupe, projet avec README, issues, clone et premier commit, branche develop, branches protégées, puis une merge request de develop vers main qui ferme une issue."
  goal_verbs: [create, configure, observe]
  level: beginner
  profile: [learner, professional]
  knows: ["git clone, commit, push et les branches (git-remotes, git-branches-merge)", "un compte sur gitlab.com ou une instance GitLab qui fonctionne, avec une clé SSH ou un jeton pour pousser"]
  subject: [groupe, rôle Owner, projet, README, visibilité, issue, numéro d'issue, .gitignore, branche develop, branche par défaut, branche protégée, Branch rules, Allowed to merge, Allowed to push and merge, merge request, branche source, branche cible, "Closes #N", Delete source branch]
  scaffold: kit
  scaffold_reason: "Le sujet est GitLab et sa CI, pas Python : le code de l'outil et ses tests sont donnés, l'apprenant crée le projet et écrit le pipeline à partir de # TODO ; il ne lit le Python que pour comprendre ce que les jobs lancent."
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-08
---

Vous avez sans doute des scripts à vous : un convertisseur, un petit outil d'export, une moulinette qui tourne sur votre poste. Ce lab et les suivants montrent qu'un script de ce genre peut vivre dans **GitLab** comme une application : versionné, relu par une **merge request**, testé et contrôlé à chaque `git push`. L'exemple est volontairement modeste : `ipconvert`, une quinzaine de lignes de Python qui écrivent une adresse IPv4 en notation IPv6 et inversement. Ce n'est pas un outil de migration vers IPv6 ; c'est un script comme les vôtres, qui sert de prétexte.

Avant le pipeline, il faut un projet bien rangé. Dans ce lab, vous le préparez comme le ferait une équipe :

| Étape | Ce que vous faites | Rôle |
|---|---|---|
| 01 | Créer un groupe, un projet avec son README, et deux issues | objectif |
| 02 | Cloner le projet, publier le script et ses tests, garder les fichiers locaux hors du dépôt | objectif, avec une expérience |
| 03 | Travailler sur `develop`, protéger les branches, fusionner `develop` dans `main` par une merge request | objectif |

**Niveau** : vous savez cloner, committer, pousser et créer une branche avec Git ; pour les revoir, [Les dépôts distants](https://byte-layers.com/fr/skills/git-remotes) et [Branches et fusion](https://byte-layers.com/fr/skills/git-branches-merge). Le script est en Python : vous le lirez, vous ne l'écrirez pas.

**Ce qu'il faut** :

- un compte sur [gitlab.com](https://gitlab.com/), gratuit, ou une instance GitLab à vous qui fonctionne ;
- Git, avec une [clé SSH ajoutée à votre compte GitLab](https://docs.gitlab.com/user/ssh/), ou un jeton d'accès personnel pour pousser en HTTPS ;
- `curl` pour les vérifications ; il est livré avec Git Bash sous Windows. En salle, prévoyez aussi un second token, en lecture seule (portée `read_api`), pour les vérifications (étape 01).

Python n'est pas nécessaire sur votre poste : à partir du lab suivant, c'est le pipeline qui lance les tests.

**Vos fichiers** vivent dans `~/byte-layers/git/ci-python`. Le projet doit rester **public** : les vérifications lisent son état par l'API publique de GitLab, sans connexion. Gardez-le à la fin : les labs [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline) et suivants repartent de ce projet.

**Sous Windows**, tapez les commandes dans le terminal **Git Bash**, livré avec Git.
