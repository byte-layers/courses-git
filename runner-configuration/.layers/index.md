---
title: "Régler un runner : config.toml, réseau, cache, Docker"
description: "Les réglages d'un runner et ce qu'ils changent pour les jobs : config.toml, réseau, cache, accès à Docker."
tags:
  - bit
  - gitlab
  - ci
difficulty: intermediate
duration: 12
requires: "0.8.0"
contract:
  goal: "Régler un runner et prévoir ce que ses réglages changent pour les jobs : config.toml, réseau, cache, accès à Docker."
  level: intermediate
  profile: professional
  knows: ["gitlab-architecture", "runner-executors", "conteneur, image, volume (stack docker)"]
  subject: ["config.toml", "concurrent", "jeton glrt-", "volumes", "/cache", "service", "network_mode", "cache local", "cache distribué", "socket Docker monté", "Docker in Docker", "privileged"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

L'équipe de la calculatrice a installé son runner en conteneur, avec l'executor `docker`. Il reste à le régler : son fichier de configuration, le réseau de ses jobs, son cache, et l'accès à Docker pour construire l'image. Chaque réglage dit ici pour quel cas il vaut.

**Pour qui** : les profils techniques qui règlent un runner. Ils connaissent les briques de GitLab ([Les briques d'une instance GitLab](https://byte-layers.com/fr/bits/gitlab-architecture)), savent où installer un runner et avec quel executor ([Où installer un runner, quel executor choisir](https://byte-layers.com/fr/bits/runner-executors)) et connaissent les conteneurs (stack [Docker](https://byte-layers.com/fr/stacks/docker)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (configuration avancée, installation en conteneur, executor Docker, services, cache distribué, build d'images Docker).

# Régler un runner : config.toml, réseau, cache, Docker

## 1 - `config.toml` : où il vit, relu tout seul

Tout le réglage du runner tient dans un fichier, `config.toml`.

```scene
lesson: assets/runner-configuration.scene.json
step: config
```

Installé comme service sur une machine ou une VM, le runner le range dans `/etc/gitlab-runner/` (lancé par root, sous Linux). En conteneur, comme dans la scène, on monte un dossier de l'hôte sur `/etc/gitlab-runner` : `/srv/gitlab-runner/config` dans l'exemple de la documentation, où `gitlab-runner register` écrit le fichier. La même installation monte aussi le socket Docker de l'hôte, `/var/run/docker.sock`, dans le conteneur du runner : c'est ce qui lui permet de lancer les conteneurs des jobs. Si l'on monte le fichier seul, il doit exister **avant** le lancement, sinon Docker crée un dossier à sa place.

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

## 2 - Le réseau du job (executor docker)

Avec l'executor `docker`, quel que soit l'endroit où vit le runner, chaque job a son conteneur. Dans ce conteneur, `localhost` désigne le job lui-même : ni l'hôte, ni un autre conteneur.

```scene
lesson: assets/runner-configuration.scene.json
step: reseau
```

Les tests de la calculatrice ont besoin d'une base. Un **service** déclaré dans le job, comme `postgres:18`, tourne à côté et se joint par son **nom** : `postgres`, pas `localhost`.

```yaml
test:
  image: node:24-bookworm-slim
  services:
    - postgres:18
  variables:
    POSTGRES_PASSWORD: test
    DATABASE_URL: "postgres://postgres:test@postgres:5432/postgres"
  script:
    - npm test
```

L'équipe fait aussi tourner, avec Compose, une `api-historique` dont les tests de bout en bout ont besoin. Ce conteneur vit sur un autre réseau : le job ne le joint pas par son nom, seulement par un port publié, à l'adresse de l'hôte (pas `localhost`). Le réglage `network_mode` de `[runners.docker]` place les jobs sur un réseau Docker choisi ; ils joignent alors ses conteneurs par leur nom de service. Il attend le nom exact du réseau, que Compose préfixe du nom du projet :

```toml
[runners.docker]
  network_mode = "calculatrice_outils"
```

## 3 - Cache local ou cache distribué

Le cache évite à la calculatrice de tout réinstaller à chaque job. Reste à savoir où il est rangé : sur chaque runner, ou dans un stockage que tous partagent.

```scene
lesson: assets/runner-configuration.scene.json
step: cache
```

Chaque runner a un **cache local** : avec l'executor `docker`, un **volume** de sa machine, monté dans le job sous `/cache`. Un runner seul s'en contente. Dès que plusieurs runners servent un projet, ou que les machines sont créées à la demande, un job qui change de runner trouve un cache local vide et repart de zéro. On déclare alors un **cache distribué** dans `[runners.cache]`, un stockage objet (S3, GCS ou Azure) où tous les runners lisent et écrivent. Sur gitlab.com, c'est déjà fait : les runners hébergés partagent un cache distribué, rangé dans Google Cloud Storage, et vous n'avez rien à régler. Le cache local compte surtout pour un runner installé seul, comme celui de l'équipe. Sur vos runners, le cache distribué se déclare ainsi, avec les identifiants du stockage ou un rôle de la machine :

```toml
[runners.cache]
  Type = "s3"
  Shared = true
  [runners.cache.s3]
    ServerAddress = "s3.amazonaws.com"
    BucketName = "calculatrice-cache"
    BucketLocation = "eu-west-3"
```

`Shared = true` partage le cache entre tous les runners qui ont ce réglage.

> 📖 [Cache des runners hébergés](https://docs.gitlab.com/ci/runners/hosted_runners/#caching-on-hosted-runners-for-gitlabcom) · [Cache distribué](https://docs.gitlab.com/runner/configuration/autoscale/#distributed-runners-caching)

## 4 - Donner Docker à un job : socket monté ou Docker in Docker

L'équipe veut maintenant construire l'image de la calculatrice dans un job : il faut un démon Docker **au job**, pas seulement au runner. Deux façons de le donner, deux risques.

```scene
lesson: assets/runner-configuration.scene.json
step: socket-dind
```

Ce réglage vaut pour l'executor `docker`, que le runner vive sur une VM ou dans un conteneur. À ne pas confondre avec le socket monté **dans le conteneur du runner** (section 1), qui sert au runner à lancer les jobs : ici, il s'agit de le transmettre aux jobs eux-mêmes.

Le **socket monté** dans les jobs (`/var/run/docker.sock` dans les `volumes` de `[runners.docker]`) donne au job le démon **de l'hôte** : ses conteneurs naissent **frères** du runner, un job peut supprimer ceux des autres, et l'hôte est exposé à une élévation de privilèges. **Docker in Docker** lance un démon à part dans un service `docker:dind` : les conteneurs y naissent enfants, mais il faut `privileged = true` dans `[runners.docker]`. Ce sont alors les conteneurs des jobs et de leurs services qui tournent en mode privilégié, avec presque tous les droits sur l'hôte ; le conteneur du runner, lui, n'a pas besoin d'être lancé avec `--privileged`.

Les deux réglages, dans `config.toml` :

```toml
# socket monté dans les jobs
[runners.docker]
  volumes = ["/cache", "/var/run/docker.sock:/var/run/docker.sock"]

# ou Docker in Docker : le job déclare le service docker:24.0.5-dind
[runners.docker]
  privileged = true
```

> ⚖️ **Remarque.** Aucune des deux n'est sûre sur un runner partagé entre équipes. Des outils construisent une image sans démon ni privilège : c'est le sujet de [Construire une image dans un conteneur](https://byte-layers.com/fr/bits/container-build-in-ci).

## 5 - À vous de régler un runner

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
  - prompt: "Vous changez image dans config.toml, dont le dossier est monté depuis l'hôte. Que faire ensuite ?"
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

- `config.toml` vit dans `/etc/gitlab-runner/` ; en conteneur, il est **monté** depuis l'hôte. Il est relu **tout seul** ; `concurrent` limite les jobs menés ensemble.
- Le jeton `glrt-` ne va jamais dans Git.
- Executor `docker` : dans un job, `localhost` est le job ; un **service** se joint par son nom, un autre réseau par `network_mode`.
- Le **cache distribué** est partagé par tous les runners (déjà le cas sur gitlab.com) ; sans lui, chaque runner n'a que son **cache local**.
- Donner Docker au job : **socket monté**, conteneurs frères et hôte exposé ; **Docker in Docker**, démon à part mais `privileged`.

La suite : [Stages ou DAG : quand un job démarre](https://byte-layers.com/fr/bits/pipeline-dag).

> 📖 [Configuration avancée, config.toml](https://docs.gitlab.com/runner/configuration/advanced-configuration/) · [Runner en conteneur](https://docs.gitlab.com/runner/install/docker/#from-a-local-system-volume) · [Executor Docker](https://docs.gitlab.com/runner/executors/docker/) · [Services](https://docs.gitlab.com/ci/services/#accessing-the-services) · [Socket monté : problèmes connus](https://docs.gitlab.com/ci/docker/using_docker_build/#known-issues-with-docker-socket-binding) · [Enregistrer un runner](https://docs.gitlab.com/runner/register/)

```ack
J'ai compris
```
