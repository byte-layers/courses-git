---
title: "Construire une image dans un conteneur"
description: "Pourquoi construire une image dans un job conteneurisé pose un problème d'isolation, et quel outil choisir selon le runner : BuildKit rootless, Buildah, plutôt que Docker in Docker ou le socket monté."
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
  knows: ["runner-executors", "runner-configuration", "Dockerfile (docker-dockerfile)"]
  subject: ["isolation", "privileged", "socket Docker", "DinD", "services", "DOCKER_HOST", "kaniko (déprécié)", "BuildKit rootless", "Buildah", "seccomp", "AppArmor", "security_opt", "VM éphémère", "Kata", "gVisor", "Sysbox", "Buildpacks", "tag immuable", "CI_COMMIT_SHA", "signature"]
  delivery: platform
  validated_by: boris
  validated_on: 2026-12-07
---

L'équipe de la calculatrice veut que son pipeline construise l'image de l'application à chaque commit. Le réflexe, `docker build` dans un job, bute sur une question d'isolation : un job tourne déjà dans un conteneur. Ce bit explique le problème, les deux raccourcis à éviter, et l'outil à choisir selon le runner.

**Pour qui** : les profils techniques qui écrivent ou administrent la CI. Ils connaissent les executors ([Où installer un runner, quel executor choisir](https://byte-layers.com/fr/bits/runner-executors)), le socket monté et le mode `privileged` ([Régler un runner](https://byte-layers.com/fr/bits/runner-configuration)) et savent écrire un Dockerfile ([Le Dockerfile](https://byte-layers.com/fr/skills/docker-dockerfile)).

> 📅 **Sources vérifiées le 7 décembre 2026** : docs.gitlab.com (build d'images, Docker in Docker, BuildKit, kaniko, runners hébergés, registre), docs.docker.com (seccomp, AppArmor).

# Construire une image dans un conteneur

## 1 - Trois couches

Construire une image, c'est exécuter les instructions d'un Dockerfile, chacune dans un environnement isolé.

```scene
lesson: assets/container-build-in-ci.scene.json
step: couches
```

Dans un job, cela fait **trois couches** : l'**hôte**, la machine du runner ; le **conteneur du job** ; l'**image en construction**, où chaque `RUN` lance une commande. Créer cette dernière isolation demande des droits qu'un conteneur ordinaire n'a pas. Une barrière ne doit jamais céder : celle entre le job et l'hôte. Un serveur de CI détient des secrets et livre en production : c'est une cible de choix.

## 2 - Deux raccourcis qui ouvrent l'hôte

Le plus simple serait de donner Docker au job. Deux façons existent, et toutes deux affaiblissent l'hôte.

```scene
lesson: assets/container-build-in-ci.scene.json
step: raccourcis
```

Le **socket monté** (`/var/run/docker.sock`) fait piloter au job le démon Docker de l'hôte : qui pilote ce démon contrôle l'hôte. **Docker in Docker** lance un démon à part dans un **service** : un conteneur que GitLab démarre à côté du job, joignable par son nom, ici `docker`. Ce service exige le mode `privileged` sur le runner. Voici le job type de la documentation GitLab :

```yaml
build:
  image: docker:24.0.5-cli
  services:
    - docker:24.0.5-dind
  variables:
    DOCKER_TLS_CERTDIR: "/certs"
  script:
    - docker build -t calculatrice .
```

Le client `docker` du job joint le démon par la variable `DOCKER_HOST` (`tcp://docker:2376`), que l'image `docker` règle seule quand le service répond ; `DOCKER_TLS_CERTDIR` fait chiffrer cet échange. Sans `privileged = true` dans le `config.toml` du runner, le service ne démarre pas.

## 3 - Choisir selon le runner

Il n'y a plus de réponse universelle : on part de l'endroit où tourne le job.

```scene
lesson: assets/container-build-in-ci.scene.json
step: choisir
```

Sur un **runner partagé** que vous n'administrez pas, comme ceux de gitlab.com : **BuildKit rootless**, le moteur de build de Docker utilisé seul, sans root. Sur **votre runner** Docker : **Buildah**, ou BuildKit avec un profil seccomp adapté. Sur **Kubernetes** : **Buildah rootless**, dans le pod du job. Aucun ne demande `privileged` ni le socket de l'hôte.

Pour classer un outil de build, trois questions suffisent : lui faut-il un **démon** Docker ? le mode `privileged` ? un **réglage du runner**, donc d'en être l'administrateur ?

| Outil | Démon Docker | `privileged` | Réglage du runner |
|---|---|---|---|
| Docker in Docker | un démon à part | oui | `privileged = true` |
| Socket monté | celui de l'hôte | non | monter `docker.sock` |
| BuildKit rootless | non, lancé dans le job le temps du build | non | aucun sur gitlab.com ; parfois un profil seccomp ailleurs |
| Buildah | non | non | aucun dans l'exemple GitLab |
| kaniko (fork communautaire, voir partie 5) | non | non | aucun, mais non soutenu par GitLab |

Aucun outil ne coche tout : être administrateur du runner ou non tranche.

## 4 - seccomp, AppArmor et le runner

Sur un runner que vous administrez, BuildKit rootless peut échouer avec `fork/exec /proc/self/exe: operation not permitted`.

```scene
lesson: assets/container-build-in-ci.scene.json
step: securite
```

**seccomp** restreint les appels système qu'un conteneur peut faire au noyau ; **AppArmor** restreint ses accès aux fichiers et aux ressources. Le profil seccomp par défaut bloque des appels dont BuildKit a besoin. Le réglage `security_opt` de `[runners.docker]` le change pour **tous les jobs du runner**, pas pour un seul. GitLab recommande un profil qui ajoute le strict nécessaire, jamais `seccomp:unconfined`, et un runner dédié aux builds.

## 5 - Isoler autrement, ou construire autrement

Pour la calculatrice, d'autres réponses existent : elles changent d'échelle, ou se passent de Dockerfile.

```scene
lesson: assets/container-build-in-ci.scene.json
step: autres
```

Sur gitlab.com, chaque job tourne dans une **machine virtuelle neuve**, détruite juste après : même un job `privileged` n'y atteint pas les autres. Des moteurs comme **Kata Containers**, **gVisor** ou **Sysbox** glissent une VM légère ou un noyau simulé sous chaque conteneur. Les **Cloud Native Buildpacks** fabriquent l'image sans Dockerfile. Quant à **kaniko**, longtemps la référence, son projet d'origine n'est plus maintenu ; un fork communautaire continue, que GitLab ne soutient pas.

## 6 - Une image par commit, jamais réécrite

Une fois construite, l'image de la calculatrice va dans le **registre** du projet (*Deploy > Container registry*), sous un tag.

```scene
lesson: assets/container-build-in-ci.scene.json
step: tags
```

Le tag `latest` change de contenu à chaque build : on ne sait plus ce qui tourne. Un tag tiré du commit, `$CI_COMMIT_SHA`, est **immuable** : deux commits, deux images, et chacune se retrouve depuis son commit. Revenir en arrière, c'est redéployer le tag précédent, identique à l'octet près. Signer ces images est l'étape suivante : prouver qui les a construites.

```quiz
title: "Quel outil, quel réglage ?"
tracksProgress: false
showNotice: false
place: stage
questions:
  - prompt: "Votre projet tourne sur les runners hébergés de gitlab.com, que vous n'administrez pas, et vous voulez le moins de privilèges possible. Quel outil pour construire l'image ?"
    answers:
      - "Docker in Docker"
      - "BuildKit rootless"
      - "Monter /var/run/docker.sock"
    correct: 2
    explanation: "Docker in Docker fonctionne sur gitlab.com, chaque job ayant sa VM, mais il lance un démon privilégié. BuildKit rootless ne demande ni privileged ni socket : rien à régler sur un runner qu'on n'administre pas."
  - prompt: "Sur votre runner, BuildKit rootless échoue sur une erreur seccomp. Que faire ?"
    answers:
      - "Mettre seccomp:unconfined dans security_opt"
      - "Un profil seccomp qui ajoute le strict nécessaire, sur un runner dédié aux builds"
      - "Passer le runner en privileged"
    correct: 2
    explanation: "security_opt vaut pour tous les jobs du runner : on ouvre le minimum, et seulement sur un runner réservé aux builds."
  - prompt: "Pourquoi taguer l'image avec $CI_COMMIT_SHA plutôt que latest ?"
    answers:
      - "Le tag désigne toujours la même image, retrouvable depuis son commit"
      - "Les images taguées par commit sont plus petites"
    correct: 1
    explanation: "Un tag immuable rend le déploiement traçable et le retour arrière sûr."
```

## Récap

- Un build dans un job empile **trois couches** : hôte, conteneur du job, image en construction ; la barrière job / hôte ne doit pas céder.
- **Socket monté** et **Docker in Docker** (`privileged`) ouvrent l'hôte.
- On compare les outils sur cinq questions ; être administrateur du runner tranche.
- Runner partagé : **BuildKit rootless** ; votre runner : **Buildah** ; Kubernetes : **Buildah rootless**.
- `security_opt` vaut pour **tout le runner** : un profil minimal, un runner dédié, jamais `seccomp:unconfined`.
- Un tag par commit, `$CI_COMMIT_SHA`, rend l'image **immuable** et le retour arrière sûr.

La suite : [Un environnement par branche](https://byte-layers.com/fr/bits/review-apps).

> 📖 [Construire des images dans la CI](https://docs.gitlab.com/ci/docker/using_docker_build/) · [Docker in Docker](https://docs.gitlab.com/ci/docker/docker_in_docker/) · [BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/) · [Erreur seccomp de BuildKit rootless](https://docs.gitlab.com/ci/docker/using_buildkit/#error-forkexec-procselfexe-operation-not-permitted) · [Buildah](https://docs.gitlab.com/ci/docker/using_docker_build/#buildah-example) · [kaniko](https://docs.gitlab.com/ci/docker/using_kaniko/) · [Runners hébergés](https://docs.gitlab.com/ci/runners/hosted_runners/#security-of-hosted-runners-for-gitlabcom) · [seccomp](https://docs.docker.com/engine/security/seccomp/) · [AppArmor](https://docs.docker.com/engine/security/apparmor/) · [Registre de conteneurs](https://docs.gitlab.com/user/packages/container_registry/#view-the-container-registry)

```ack
J'ai compris
```
