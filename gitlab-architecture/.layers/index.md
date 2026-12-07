---
title: "Les briques d'une instance GitLab"
description: "Les programmes qui forment une instance GitLab, comment un runner vient chercher ses jobs, et où tournent instance et runners."
tags:
  - bit
  - gitlab
  - ci
difficulty: beginner
duration: 12
requires: "0.8.0"
contract:
  goal: "Situer les briques d'une instance GitLab (interface et API, dépôts, base, registre, runners) et expliquer comment un runner prend et exécute les jobs, sur gitlab.com comme sur une instance installée."
  level: beginner
  profile: [newcomer, professional]
  knows: ["ce qu'est un pipeline (ci-cd-why)", "un projet GitLab (gitlab-first-project)"]
  subject: ["instance GitLab", "interface web", "API", "Gitaly", "PostgreSQL", "Redis", "Container Registry", "runner", "polling", "job", "gitlab.com", "GitLab CE auto-hébergé", "runner d'instance", "runner de groupe", "runner de projet", "tag de runner"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

Une équipe range le code de sa calculatrice sur GitLab. Ses tests tournent à chaque envoi, mais où, exactement ? Ce bit ouvre une instance GitLab : les programmes qui la composent, le **runner** qui exécute les jobs, et les endroits où l'un et l'autre peuvent tourner.

**Pour qui** : toute personne qui utilise GitLab, technicienne ou non. Elle sait ce qu'est un pipeline ([CI/CD : automatiser les tests et la livraison](https://byte-layers.com/fr/bits/ci-cd-why)) et a déjà créé un projet ([Premier projet GitLab](https://byte-layers.com/fr/labs/gitlab-first-project)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (architecture, runners hébergés, portée des runners, configuration du runner).

# Les briques d'une instance GitLab

## 1 - Une instance, plusieurs services

Une **instance** GitLab, c'est une installation complète, avec son adresse : gitlab.com en est une, celle de votre entreprise une autre.

```scene
lesson: assets/gitlab-architecture.scene.json
step: briques
```

Derrière l'adresse, plusieurs programmes se partagent le travail. L'**interface web** et l'**API** répondent aux personnes et aux outils. **Gitaly** garde les dépôts Git. Une base **PostgreSQL** range tout le reste : projets, tickets, merge requests, pipelines. **Redis** garde ce qui doit aller vite et sert de file d'attente à **Sidekiq**, qui exécute les tâches de fond. Le **registre** range les images de conteneur ; sur une instance installée, il faut souvent l'activer.

## 2 - Le runner vient chercher le travail

L'instance décide des jobs à lancer, mais ne les exécute pas : c'est le rôle du **runner**, un programme installé sur une autre machine.

```scene
lesson: assets/gitlab-architecture.scene.json
step: polling
```

Le runner de l'équipe de la calculatrice **demande** du travail à GitLab à intervalle régulier, toutes les 3 secondes par défaut : c'est le **polling**. Quand un pipeline démarre, son job attend qu'un runner le prenne. Le runner l'exécute, puis renvoie la **trace**, la sortie des commandes, et le résultat. Comme c'est toujours lui qui appelle, il suffit qu'il puisse joindre GitLab : il peut vivre dans un réseau privé, sans rien ouvrir vers l'extérieur.

## 3 - Les runners de GitLab, ou les vôtres

Sur gitlab.com, des runners attendent déjà vos jobs. Vous pouvez aussi en installer un.

```scene
lesson: assets/gitlab-architecture.scene.json
step: hebergement
```

Les **runners hébergés** de gitlab.com tournent chez GitLab : rien à installer, mais des minutes de calcul comptées chaque mois. Un **runner à vous**, comme celui de l'équipe de la calculatrice, tourne sur votre machine : il atteint votre réseau et vos outils, et ses minutes ne sont pas comptées. Les deux peuvent servir le même projet ; les **tags** de chaque job décident lequel le prend. Si vous installez GitLab chez vous (**GitLab CE**, la version libre), les runners hébergés n'y viennent pas : seuls vos runners prennent les jobs. La section 6 reprend ces trois cas.

## 4 - Instance, groupe, projet : la portée d'un runner

Un runner se déclare quelque part dans GitLab, et cet endroit fixe les projets qu'il sert.

```scene
lesson: assets/gitlab-architecture.scene.json
step: portee
```

Un **runner d'instance** sert tous les projets ; c'est le cas des runners hébergés de gitlab.com. Un **runner de groupe** sert les projets du groupe et de ses sous-groupes. Un **runner de projet** ne sert que son projet, sauf si on l'active aussi dans un autre. L'équipe de la calculatrice déclare le sien dans son groupe : tous ses projets en profitent.

## 5 - Les tags orientent un job

Un runner peut porter des **tags**, des étiquettes sans rapport avec les tags Git. Un job les demande avec le mot-clé `tags:` et ne part que sur un runner qui les a tous :

```yaml
test:
  tags:
    - local
  script:
    - npm test
```

Dans la scène de la partie 3, `test` demande le tag `local` et part sur le runner de l'équipe. Un job **sans** tag part sur un runner qui accepte les jobs sans tag ; sur gitlab.com, le plus petit runner hébergé, `saas-linux-small-amd64`. Un runner qui refuse les jobs sans tag ne prend que ceux qui demandent ses tags.

```quiz
title: "Quel runner prend le job ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Un projet sur gitlab.com a son runner, tag « local », qui refuse les jobs sans tag. Les runners hébergés sont activés pour le projet. Un job n'a pas de tags. Où part-il ?"
    answers:
      - "Sur le runner « local »"
      - "Sur un runner hébergé de gitlab.com"
      - "Nulle part : il attend"
    correct: 2
    explanation: "Le runner « local » ne prend que les jobs qui demandent ses tags. Le job sans tag part sur un runner hébergé, s'ils sont activés pour le projet ; sinon, il attend."
  - prompt: "Un runner est déclaré dans le groupe « calcul ». Quels projets sert-il ?"
    answers:
      - "Tous les projets de l'instance"
      - "Les projets du groupe et de ses sous-groupes"
      - "Un seul projet, celui où on l'a créé"
    correct: 2
    explanation: "La portée suit l'endroit de la déclaration : un runner de groupe sert le groupe et ses sous-groupes."
  - prompt: "Le runner tourne dans un réseau privé, sans aucune connexion entrante. Les jobs lui arrivent-ils ?"
    answers:
      - "Oui : c'est lui qui appelle GitLab"
      - "Non : GitLab doit pouvoir le joindre"
    correct: 1
    explanation: "Le runner demande le travail à GitLab : il lui suffit de pouvoir sortir vers l'instance."
```

## 6 - Où vit l'instance, où tournent les jobs

Deux questions séparées : où est installé GitLab, et où tournent les runners ?

```scene
lesson: assets/gitlab-architecture.scene.json
step: offres
```

Sur **gitlab.com**, l'instance tourne chez GitLab ; ses runners hébergés prennent les jobs, ou votre runner, si vous en installez un. Une instance **installée chez vous**, en version libre (**GitLab CE**) ou commerciale (**GitLab EE**), ne reçoit pas les runners hébergés : il faut les vôtres. Trois combinaisons existent donc : gitlab.com avec ses runners hébergés, gitlab.com avec votre runner, votre instance avec vos runners. Sur gitlab.com, le runner reste à choisir ; sur votre instance, ce sont les vôtres. L'équipe de la calculatrice, sur gitlab.com, utilise les deux.

> ⚖️ **Remarque.** Installer son instance garde tout chez soi, au prix de l'entretien : une instance complète réunit tous ces services sur vos serveurs, avec leurs sauvegardes et leurs mises à jour.

## Récap

- Une **instance** GitLab réunit plusieurs services : interface et API, **Gitaly** pour les dépôts, **PostgreSQL**, **Redis**, **Sidekiq**, le **registre**.
- Le **runner** exécute les jobs ; c'est lui qui **demande** le travail, donc il n'a besoin que de joindre GitLab.
- Runners **hébergés** de gitlab.com ou runner **à vous** : les **tags** des jobs choisissent.
- Un runner sert l'**instance**, un **groupe** ou un **projet**, selon l'endroit où on le déclare.
- Instance et runners sont deux choix : gitlab.com avec ses runners ou les vôtres, ou votre instance avec vos runners.

La suite : [Où installer un runner, quel executor choisir](https://byte-layers.com/fr/bits/runner-executors), pour les profils techniques.

> 📖 [Architecture de GitLab](https://docs.gitlab.com/development/architecture/) · [Runners hébergés Linux](https://docs.gitlab.com/ci/runners/hosted_runners/linux/) · [Portée des runners](https://docs.gitlab.com/ci/runners/runners_scope/) · [Tags des runners](https://docs.gitlab.com/ci/runners/configure_runners/#how-the-runner-uses-tags) · [check_interval](https://docs.gitlab.com/runner/configuration/advanced-configuration/#how-check_interval-works)

```ack
J'ai compris
```
