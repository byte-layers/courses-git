---
title: "Où installer un runner, quel executor choisir"
description: "Où installer un runner (machine, VM, conteneur), quel executor choisir, et le pour et le contre de chaque stratégie selon la situation."
tags:
  - bit
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Choisir où installer un runner (machine, VM, conteneur) et avec quel executor, selon la situation, en connaissant le pour et le contre de chaque stratégie."
  level: intermediate
  profile: professional
  knows: ["gitlab-architecture", "conteneur, image, volume (stack docker)"]
  subject: ["runner", "executor", "shell", "ssh", "docker", "kubernetes", "docker-autoscaler", "instance", "runner en conteneur", "socket Docker monté", "isolation des jobs"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

Une équipe veut son propre runner. Deux questions se posent, qu'on mélange souvent : **où installer le runner**, et **où tourneront les jobs**. Ce bit les sépare, compare les stratégies courantes et aide à choisir selon la situation. Les réglages du runner (`config.toml`, réseau, cache, accès à Docker) sont le sujet du bit [Régler un runner : config.toml, réseau, cache, Docker](https://byte-layers.com/fr/bits/runner-configuration).

**Pour qui** : les profils techniques qui installent un runner. Ils connaissent les briques de GitLab ([Les briques d'une instance GitLab](https://byte-layers.com/fr/bits/gitlab-architecture)) et les conteneurs (stack [Docker](https://byte-layers.com/fr/stacks/docker)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (executors et choix de l'executor, executor shell, installation en conteneur, docker-autoscaler, kubernetes).

# Où installer un runner, quel executor choisir

## 1 - Deux questions : où vit le runner, où tourne le job

Le runner est un programme qui demande du travail à GitLab. Il vit quelque part, et c'est son **executor** qui décide où chaque job s'exécute.

```scene
lesson: assets/runner-executors.scene.json
step: deux-questions
```

La première question porte sur le runner : une machine, une VM ou un conteneur. La seconde porte sur le job : avec l'executor `shell`, il tourne au même endroit que le runner, avec les mêmes outils ; avec l'executor `docker`, le runner lance pour lui un **conteneur neuf**, depuis l'image que le job demande. Les deux réponses se combinent : un runner installé sur une VM peut lancer ses jobs en conteneurs.

## 2 - Machine, VM ou conteneur

Pour comparer les trois endroits, gardons une seule question : avec l'executor `shell`, quels outils un job utilise-t-il ?

```scene
lesson: assets/runner-executors.scene.json
step: lieu
```

L'équipe hésite entre trois endroits. Sur une **machine** comme dans une **VM**, le runner est un service du système, et un job `shell` utilise les outils installés : `git`, `docker`, le langage du projet. La VM ajoute une séparation : elle isole le runner de la machine qui la porte, et on la recrée à l'identique depuis son image.

Dans un **conteneur**, lancé depuis l'image `gitlab/gitlab-runner`, un job `shell` ne voit que les quelques outils de cette image.

Tout le reste vient de l'hôte par des **montages** : le dossier de configuration et, dans l'installation que montre la documentation, le **socket Docker** de l'hôte, `/var/run/docker.sock`. C'est ce socket qui permet au runner de lancer les jobs dans des conteneurs, avec l'executor `docker`. Un runner en conteneur s'utilise donc presque toujours avec cet executor.

Il apporte ses propres questions : ce qui est monté, et ce que le runner peut faire du Docker de l'hôte.

## 3 - L'executor décide où tourne le job

Le runner prend le job ; son **executor** choisit où les commandes s'exécutent.

```scene
lesson: assets/runner-executors.scene.json
step: executors
```

La documentation GitLab sépare deux groupes. D'un côté, ceux qu'elle fait **évoluer** : `docker`, `kubernetes`, `docker-autoscaler` et `instance`, qui crée des VM à la demande et peut en donner une entière à chaque job (avec `max_use_count = 1`). De l'autre, ceux qui sont en **maintenance** : `shell`, `ssh` et quelques autres reçoivent les correctifs de sécurité, sans nouvelle fonctionnalité prévue.

Avec `docker`, chaque job tourne dans un conteneur isolé, créé depuis l'image choisie : rien ne traîne d'un job à l'autre. Avec `shell`, les jobs partagent la machine, ses outils et ses fichiers.

## 4 - Stratégies : pour et contre

Avant de choisir, l'équipe compare cinq façons courantes d'installer un runner, chacune avec ce qu'elle apporte et ce qu'elle coûte.

```scene
lesson: assets/runner-executors.scene.json
step: strategies
```

- **Runner sur une VM, executor `shell`** : rien de plus à installer que les outils des jobs. En contrepartie, la documentation juge cet executor **peu sûr** : les jobs tournent sous le même utilisateur, sans isolation, et peuvent lire le jeton du runner et le code d'autres projets. À réserver à un runner dédié à un seul projet de confiance.
- **Runner sur une VM, executor `docker`** : un conteneur neuf par job, et chaque job choisit son image. Il faut installer et tenir à jour Docker sur la VM.
- **Runner en conteneur, executor `docker`** : le runner s'installe en une commande et se met à jour en changeant de version d'image. Mais il reçoit le socket Docker de l'hôte : il a la main sur tout le Docker de cette machine.
- **Executor `kubernetes`** : un **pod** par job, c'est-à-dire un ou plusieurs conteneurs que le cluster lance ensemble (stack [Kubernetes](https://byte-layers.com/fr/stacks/kubernetes)). Il faut un cluster, et régler ce que le runner a le droit d'y créer.
- **Executor `docker-autoscaler`** : le runner crée des machines quand les jobs s'accumulent et les détruit ensuite. Il lui faut un groupe d'instances chez un cloud (AWS, Google Cloud, Azure), dont l'image contient Docker. Et un job qui change de machine ne retrouve son cache que s'il est **distribué**.

> ⚖️ **Remarque.** Aucune stratégie n'est la bonne partout : chacune échange de la simplicité contre de l'isolation ou de l'élasticité. Une petite équipe commence souvent avec `docker` sur une seule machine, et passe à `docker-autoscaler` ou `kubernetes` quand la file de jobs s'allonge.

## 5 - Quel executor, dans quelle situation

Le choix part de la situation : ce que font les jobs, combien il y en a, ce qui existe déjà.

```scene
lesson: assets/runner-executors.scene.json
step: situations
```

La documentation destine `docker` aux environnements de build propres, en conteneurs ; `docker-autoscaler` aux charges qui varient ; `kubernetes` aux environnements cloud-native ; `instance` aux jobs qui ont besoin de l'hôte entier. `ssh` sert encore à lancer les jobs sur une machine distante, sans y faire tourner de runner : elle doit quand même avoir Git, Bash, et le programme `gitlab-runner` pour envoyer les artefacts.

L'équipe a un serveur à elle, des jobs variés et une image à construire : elle installe le runner en conteneur, avec l'executor `docker`. Pour construire son image, elle partira de `docker` ; la façon de donner Docker au job est un réglage du runner, décrit dans [Régler un runner](https://byte-layers.com/fr/bits/runner-configuration). Le socket Docker monté donne au runner la main sur le Docker de ce serveur ; l'équipe l'accepte parce que le serveur ne sert qu'à elle et que personne d'autre n'y lance de jobs.

## 6 - À vous de choisir

```quiz
title: "Quelle stratégie ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Un runner sert plusieurs équipes sur la même machine, avec l'executor shell. Quel risque ?"
    answers:
      - "Les jobs sont plus lents qu'en conteneur"
      - "Un job peut lire le code et le jeton utilisés par les jobs des autres"
      - "Aucun : chaque job a son propre dossier"
    correct: 2
    explanation: "Avec shell, les jobs tournent sous le même utilisateur, sans isolation : la documentation le juge peu sûr."
  - prompt: "Le nombre de jobs passe de 5 la nuit à 200 en journée. Quel executor ?"
    answers:
      - "shell, sur une grosse machine"
      - "docker-autoscaler"
      - "ssh"
    correct: 2
    explanation: "docker-autoscaler crée des machines quand les jobs s'accumulent et les détruit ensuite."
  - prompt: "Vous lancez le runner dans un conteneur gitlab/gitlab-runner, executor docker, comme dans l'installation de la documentation. Que monte-t-elle pour qu'il lance les conteneurs des jobs ?"
    answers:
      - "Le socket Docker de l'hôte, /var/run/docker.sock"
      - "Rien : l'image contient Docker"
      - "Le dossier /cache"
    correct: 1
    explanation: "Le runner pilote le Docker de l'hôte par son socket : c'est l'installation de la documentation, et ce qui lui donne la main sur ce Docker."
  - prompt: "L'entreprise a déjà un cluster Kubernetes, opéré par une autre équipe. Quel executor regarder en premier ?"
    answers:
      - "kubernetes"
      - "instance"
      - "shell"
    correct: 1
    explanation: "L'executor kubernetes crée un pod par job dans le cluster existant."
```

## Récap

- Deux questions séparées : **où vit le runner** (machine, VM, conteneur) et **où tourne le job** (son **executor**).
- Machine ou VM : un job `shell` utilise les outils installés ; la VM isole et se recrée à l'identique.
- Conteneur : le runner ne voit que son image ; configuration et **socket Docker** viennent de l'hôte par des montages, et il s'utilise avec l'executor `docker`.
- `docker`, `kubernetes`, `docker-autoscaler`, `instance` évoluent ; `shell` et `ssh` sont en maintenance, et `shell` isole mal les jobs.
- On choisit selon la situation : `docker` par défaut, `docker-autoscaler` pour une charge qui varie, `kubernetes` si le cluster existe.

Les réglages du runner : [Régler un runner : config.toml, réseau, cache, Docker](https://byte-layers.com/fr/bits/runner-configuration).

> 📖 [Executors et choix de l'executor](https://docs.gitlab.com/runner/executors/#selecting-the-executor) · [Executors en maintenance](https://docs.gitlab.com/runner/executors/#executors-in-maintenance-mode) · [Executor shell : sécurité](https://docs.gitlab.com/runner/executors/shell/#security) · [Runner en conteneur](https://docs.gitlab.com/runner/install/docker/#from-a-local-system-volume) · [docker-autoscaler](https://docs.gitlab.com/runner/executors/docker_autoscaler/) · [kubernetes](https://docs.gitlab.com/runner/executors/kubernetes/)

```ack
J'ai compris
```
