---
title: "Où installer un runner, quel executor choisir"
description: "Où installer un runner, quel executor choisir, et ce que ce choix change pour les jobs : configuration, réseau, cache, accès à Docker."
tags:
  - bit
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Choisir où installer un runner et avec quel executor, et prévoir ce que ce choix change pour les jobs : environnement, volumes, réseau, cache, accès à l'hôte."
  level: intermediate
  profile: professional
  knows: ["gitlab-architecture", "conteneur, image, volume (stack docker)"]
  subject: ["executor", "shell", "ssh", "docker", "kubernetes", "docker-autoscaler", "config.toml", "concurrent", "volumes", "/cache", "network_mode", "socket Docker monté", "Docker in Docker", "privileged", "cache local", "cache distribué"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

L'équipe de la calculatrice installe son propre runner, puis ajoute une base PostgreSQL à ses tests. Chaque choix d'installation change ce que voient les jobs : les outils, le réseau, le cache, l'accès à l'hôte. Ce bit passe ces choix en revue, avec les pièges les plus courants.

**Pour qui** : les profils techniques qui installent ou règlent un runner. Ils connaissent les briques de GitLab ([Les briques d'une instance GitLab](https://byte-layers.com/fr/bits/gitlab-architecture)) et les conteneurs (stack [Docker](https://byte-layers.com/fr/stacks/docker)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (executors, configuration avancée, services, build d'images Docker).

# Où installer un runner, quel executor choisir

## 1 - Machine, VM ou conteneur

Le runner de l'équipe de la calculatrice est un programme : il s'installe sur une machine, dans une VM ou dans un conteneur.

```scene
lesson: assets/runner-executors.scene.json
step: lieu
```

Sur une **machine**, il voit tout ce qui y est installé : pratique, mais rien ne sépare les jobs du reste. Dans une **VM**, il est isolé et se recrée à l'identique. Dans un **conteneur** (image `gitlab/gitlab-runner`), il démarre en une commande ; sa configuration et ses données viennent de l'hôte par des **montages**, sinon elles disparaissent avec le conteneur.

## 2 - L'executor décide où tourne le job

Le runner prend le job ; son **executor** décide où les commandes s'exécutent.

```scene
lesson: assets/runner-executors.scene.json
step: executors
```

La documentation GitLab range `docker`, `kubernetes`, `docker-autoscaler` et `instance` (une VM entière par job) parmi les executors qu'elle fait évoluer ; `shell`, `ssh` et quelques autres y sont en **maintenance**. `kubernetes` sert quand on a déjà un cluster, `docker-autoscaler` quand le nombre de jobs varie beaucoup, `ssh` pour lancer les jobs sur une machine qu'on ne peut pas équiper d'un runner.

Pour la calculatrice, l'équipe choisit `docker`, le plus courant. Chaque job part d'un **conteneur neuf** : rien ne traîne d'un job à l'autre, et chaque job choisit son image. Avec `shell`, les jobs partagent la machine, ses outils et ses fichiers.

## 3 - `config.toml` : monté, relu tout seul

Tout le réglage du runner tient dans un fichier, `config.toml`.

```scene
lesson: assets/runner-executors.scene.json
step: config
```

Pour un runner en conteneur, on monte un dossier de l'hôte sur `/etc/gitlab-runner` : `gitlab-runner register` y écrit le fichier. Si l'on monte le fichier seul, il doit exister **avant** le lancement, sinon Docker crée un dossier à sa place.

Le runner vérifie le fichier toutes les 3 secondes et **relit** ses changements sans redémarrer, sauf quelques réglages comme `listen_address`.

Le réglage global `concurrent` limite le nombre de jobs menés **en même temps**, tous runners du fichier confondus. Le fichier porte aussi le **jeton** du runner, qui commence par `glrt-` et suffit pour prendre les jobs du projet : il ne va jamais dans Git. On commite un `config.toml.example` sans jeton, et le vrai fichier est ignoré.

```toml
concurrent = 2

[[runners]]
  name = "calculatrice"
  url = "https://gitlab.com"
  token = "glrt-…"
  executor = "docker"
  [runners.docker]
    image = "node:24-bookworm-slim"
    volumes = ["/cache"]
```

## 4 - Le réseau du job

Dans le conteneur d'un job, `localhost` désigne le job lui-même : ni l'hôte, ni un autre conteneur.

```scene
lesson: assets/runner-executors.scene.json
step: reseau
```

Un **service** déclaré dans le job, comme `postgres:18`, tourne à côté et se joint par son **nom** : `postgres`, pas `localhost`. Un conteneur lancé à part, par exemple avec Compose, vit sur un autre réseau : le job ne le joint pas par son nom, seulement par un port publié sur l'hôte. Le réglage `network_mode` de `[runners.docker]` place les jobs sur un réseau Docker choisi ; ils joignent alors ses conteneurs par leur nom de service.

## 5 - Cache local ou cache distribué

Le cache évite à la calculatrice de tout réinstaller à chaque job. Reste à savoir où il est rangé : sur chaque runner, ou dans un stockage que tous partagent.

```scene
lesson: assets/runner-executors.scene.json
step: cache
```

Chaque runner a un **cache local** : avec l'executor `docker`, un **volume** de sa machine, monté dans le job sous `/cache`. Un runner seul s'en contente. Dès que plusieurs runners servent un projet, ou que les machines sont créées à la demande, un job qui change de runner trouve un cache local vide et repart de zéro. On déclare alors un **cache distribué** dans `[runners.cache]`, un stockage objet (S3, GCS ou Azure) où tous les runners lisent et écrivent. C'est le cas le plus courant : les runners hébergés de gitlab.com partagent déjà un cache distribué, rangé dans Google Cloud Storage, et vous n'avez rien à régler. Le cache local compte surtout pour un runner installé seul, comme celui de l'équipe.

> 📖 [Cache des runners hébergés](https://docs.gitlab.com/ci/runners/hosted_runners/#caching-on-hosted-runners-for-gitlabcom) · [Cache distribué](https://docs.gitlab.com/runner/configuration/autoscale/#distributed-runners-caching)

## 6 - Socket monté ou Docker in Docker

L'équipe veut maintenant construire l'image de la calculatrice dans un job : il lui faut un démon Docker. Deux façons de le donner, deux risques.

```scene
lesson: assets/runner-executors.scene.json
step: socket-dind
```

Le **socket monté** (`/var/run/docker.sock` dans `volumes`) donne au job le démon **de l'hôte** : ses conteneurs naissent **frères** du runner, un job peut supprimer ceux des autres, et l'hôte est exposé à une élévation de privilèges. **Docker in Docker** lance un démon à part dans un service `docker:dind` : les conteneurs y naissent enfants, mais le runner doit être en mode `privileged`, qui donne presque tous les droits sur l'hôte.

> ⚖️ **Remarque.** Aucune des deux n'est sûre sur un runner partagé entre équipes. Des outils construisent une image sans démon ni privilège : c'est le sujet de [Construire une image dans un conteneur](https://byte-layers.com/fr/bits/container-build-in-ci).

## 7 - À vous de régler un runner

```quiz
title: "Quel réglage ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Un job lance ses tests avec un service postgres:18 et se connecte à localhost:5432. La connexion échoue. Pourquoi ?"
    answers:
      - "Le service n'a pas eu le temps de démarrer"
      - "Dans le job, localhost est le job lui-même : il faut le nom postgres"
      - "Le port d'un service est toujours 5433"
    correct: 2
    explanation: "Le service est un autre conteneur, joignable par son nom de service. localhost désigne le conteneur du job."
  - prompt: "Deux runners servent le projet. Un job sur deux réinstalle toutes ses dépendances. Que faire ?"
    answers:
      - "Augmenter concurrent"
      - "Déclarer un cache distribué dans [runners.cache]"
      - "Passer à l'executor shell"
    correct: 2
    explanation: "Sans réglage, chaque runner a son cache local. Un cache distribué le rend commun aux deux."
  - prompt: "Vous changez image dans config.toml, monté depuis l'hôte. Que faire ensuite ?"
    answers:
      - "Rien : le runner relit le fichier en quelques secondes"
      - "Recréer le runner dans GitLab"
      - "Relancer gitlab-runner register"
    correct: 1
    explanation: "Le runner surveille son fichier et applique la plupart des changements sans redémarrer."
  - prompt: "Un runner partagé par plusieurs équipes monte /var/run/docker.sock. Quel risque ?"
    answers:
      - "Les jobs sont plus lents"
      - "Un job peut agir sur les conteneurs des autres et sur l'hôte"
      - "Aucun : les conteneurs sont isolés"
    correct: 2
    explanation: "Le job pilote le démon de l'hôte : ses conteneurs sont frères de tous les autres, et l'hôte est exposé."
```

## Récap

- Un runner vit sur une **machine**, dans une **VM** ou dans un **conteneur** ; en conteneur, sa configuration est **montée** depuis l'hôte.
- L'**executor** choisit où tourne le job : `docker` donne un conteneur neuf par job.
- `config.toml` est relu **tout seul** ; `concurrent` limite les jobs menés ensemble.
- Dans un job, `localhost` est le job ; un **service** se joint par son nom, un autre réseau par `network_mode`.
- Le **cache distribué** est partagé par tous les runners (déjà le cas sur gitlab.com) ; sans lui, chaque runner n'a que son **cache local**.
- **Socket monté** : conteneurs frères, hôte exposé ; **Docker in Docker** : démon à part, mais `privileged`.
- Le jeton `glrt-` ne va jamais dans Git.

La suite : [Stages ou DAG : quand un job démarre](https://byte-layers.com/fr/bits/pipeline-dag).

> 📖 [Executors](https://docs.gitlab.com/runner/executors/) · [Configuration avancée, config.toml](https://docs.gitlab.com/runner/configuration/advanced-configuration/) · [Executor Docker](https://docs.gitlab.com/runner/executors/docker/) · [Services](https://docs.gitlab.com/ci/services/#accessing-the-services) · [Socket monté : problèmes connus](https://docs.gitlab.com/ci/docker/using_docker_build/#known-issues-with-docker-socket-binding) · [Enregistrer un runner](https://docs.gitlab.com/runner/register/)

```ack
J'ai compris
```
