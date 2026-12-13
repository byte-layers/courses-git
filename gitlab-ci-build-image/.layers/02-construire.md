---
title: "02 - Construire l'image dans un job"
description: "Lancer un job qui appelle docker build et le voir échouer faute de démon, puis construire l'image avec BuildKit rootless, sans démon ni privilège, et constater qu'elle disparaît avec le job."
---

Sur votre poste, `docker build` construit une image. Dans un pipeline, chaque job tourne déjà dans un conteneur : on y lance le client `docker`, mais la construction ne se fait pas dans le client. Deux expériences le montrent : `docker build` dans un job, puis BuildKit seul.

## 02.1 - Lancer docker build dans un job

<!-- goal: run, observe -->

🧪 **Expérience.** Ouvrez `atelier/pipelines/02-docker-build.yml`. Il reprend le pipeline de départ, ajoute un stage `image` après `test`, et ce job :

```yaml
docker-build:
  stage: image
  needs: []                  # part tout de suite, sans attendre les tests
  image: docker:29-cli@sha256:7033d6e9290fd5ef08d3844decb87257ec87670a62865d5be57f8fa10bbb3a08
  script:
    - docker build -t calculatrice .
```

L'image `docker:29-cli` contient le client `docker`, et rien d'autre. Elle est épinglée par son **digest** (`@sha256:…`), comme toutes les images du lab : le job tourne toujours sur la même image, même si le tag `29-cli` est republié.

```quiz
prompt: "Avant de lancer : que va faire docker-build ?"
answers:
  - "Construire l'image, puisque le client docker est là"
  - "Échouer : le client ne trouve aucun démon Docker auquel parler"
  - "Attendre qu'un runner avec Docker se libère"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans le log."
```

Remplacez le pipeline de votre projet par ce fichier, puis publiez-le : le `git push` lance le pipeline.

```exec
label: "Copier et publier le pipeline docker build"
---
cp atelier/pipelines/02-docker-build.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Construit l'image avec docker build" && git push)
```

Dans **Build**, **Pipelines**, ouvrez le nouveau pipeline, puis le job `docker-build`, en rouge. La fin de son log :

```text
$ docker build -t calculatrice .
ERROR: failed to connect to the docker API at tcp://docker:2375: lookup docker on …: no such host
ERROR: Job failed: exit code 1
```

`docker` n'est qu'un client : il envoie la construction à un **démon**, `dockerd`. Le conteneur du job n'en a pas ; l'image `docker`, faute de démon local, cherche celui d'un conteneur voisin nommé `docker`, à l'adresse `tcp://docker:2375`, et ce nom n'existe pas. Ce voisin, c'est la réponse habituelle : un démon dans un second conteneur, le **service** `docker:dind` (*Docker-in-Docker*). Il demande un runner en mode **privilégié** : le conteneur du démon reçoit presque tous les droits de la machine qui l'héberge.

📖 [GitLab : Use Docker to build Docker images](https://docs.gitlab.com/ci/docker/using_docker_build/)

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi docker-build échoue-t-il ?"
    answers:
      - "Le client docker ne trouve aucun démon : ni dans le conteneur du job, ni à l'adresse tcp://docker:2375"
      - "Le Dockerfile de la calculatrice a une erreur"
      - "Le runner partagé refuse les images docker"
    correct: 1
    explanation: "Le log le dit : no such host, pour docker, le nom qu'aurait un service docker:dind. Le Dockerfile n'a même pas été lu."
  - prompt: "Qu'apporterait un démon docker:dind dans le job, et à quel prix ?"
    answers:
      - "Un démon pour construire, au prix d'un runner privilégié"
      - "Une construction plus rapide, sans contrepartie"
      - "Un accès au registre sans identifiants"
    correct: 1
    explanation: "Docker-in-Docker fonctionne, mais le conteneur privilégié peut agir sur la machine du runner. Sur un runner partagé entre équipes, c'est un risque que beaucoup refusent."
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | grep -q '^docker-build failed$' || { echo "Le dernier pipeline de main n'a pas de job docker-build en échec : avez-vous copié et publié 02-docker-build.yml ? S'il est encore en cours, relancez la vérification dans une minute."; exit 1; }
echo "docker-build a échoué, faute de démon."
```

## 02.2 - Construire avec BuildKit rootless

<!-- goal: run, observe -->

🧪 **Expérience.** **BuildKit** est le moteur qui construit les images dans Docker. Il se lance aussi seul, dans le conteneur du job, sans démon Docker et sous un utilisateur ordinaire : c'est le mode **rootless**. `atelier/pipelines/02-buildkit.yml` remplace `docker-build` par ce job :

```yaml
build-image:
  stage: image
  needs: [unit-tests]        # on ne construit que du code testé
  image:
    name: moby/buildkit:v0.35.1-rootless@sha256:7d02292556e66feea6d2d89b7ec143503b57e4f59a4efc6b7ece8547e4d3e5be
    entrypoint: [""]           # sinon l'image lance son démon et le job attend
  variables:
    BUILDKITD_FLAGS: --oci-worker-no-process-sandbox   # rootless : pas de bac à sable par processus
  script:
    - buildctl-daemonless.sh build
        --frontend dockerfile.v0
        --local context=.
        --local dockerfile=.
        --output type=image,name=calculatrice,push=false
```

| Élément | Rôle |
|---|---|
| `entrypoint: [""]` | l'image démarre normalement le démon BuildKit et l'attend ; vidé, le job lance seulement son `script` |
| `BUILDKITD_FLAGS` | options passées au démon ; `--oci-worker-no-process-sandbox` lui évite de créer un espace de processus à part, ce qu'un utilisateur non root n'a pas le droit de faire |
| `buildctl-daemonless.sh` | démarre BuildKit le temps d'une commande, puis l'arrête : pas de démon qui reste |
| `--frontend dockerfile.v0` | lire la recette dans un `Dockerfile` |
| `--local context=.`, `--local dockerfile=.` | le dossier envoyé à la construction, et celui où chercher le `Dockerfile` : la racine du projet |
| `--output type=image,…,push=false` | produire une image nommée `calculatrice`, sans l'envoyer nulle part |

La commande `buildctl-daemonless.sh build` est écrite sur plusieurs lignes : YAML les recolle en une seule ligne, séparée par des espaces.

```quiz
prompt: "Avant de lancer : build-image réussit. Où sera l'image, à la fin du job ?"
answers:
  - "Dans le Container Registry du projet"
  - "Nulle part : elle disparaît avec le conteneur du job"
  - "Dans les artefacts du job, téléchargeable"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans le registre du projet."
```

Remplacez le pipeline, puis publiez-le :

```exec
label: "Copier et publier le pipeline BuildKit"
---
cp atelier/pipelines/02-buildkit.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Construit l'image avec BuildKit rootless" && git push)
```

`build-image` attend `unit-tests`, puis passe au vert. Son log montre les étapes du `Dockerfile`, numérotées comme sur votre poste avec `docker build` :

```text
#7 [3/5] COPY package.json package-lock.json ./
#8 [4/5] RUN npm ci --omit=dev --ignore-scripts
#9 [5/5] COPY operations.js server.js ./
#10 exporting to image
```

![La fin du log de build-image sur gitlab.com : la dernière étape du Dockerfile, exporting to image, puis Job succeeded (projet de test calculatrice-image-r7, décembre 2026)](assets/02-2-build-image-log.webp)

Ouvrez maintenant **Deploy**, **Container registry** dans votre projet.

📖 [GitLab : Build Docker images with BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/#buildkit-rootless) · [BuildKit : rootless mode](https://github.com/moby/buildkit/blob/master/docs/rootless.md)

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Que montre Deploy > Container registry ?"
    answers:
      - "Aucune image : push=false l'a gardée dans le conteneur du job, qui a disparu"
      - "Une image calculatrice:latest"
      - "Une image par job du pipeline"
    correct: 1
    explanation: "Le job a construit l'image, puis s'est arrêté : rien ne l'a envoyée ailleurs. Une image construite et jetée sert seulement à vérifier que le Dockerfile se construit."
  - prompt: "Qu'est-ce qui permet à build-image de construire sans démon Docker ?"
    answers:
      - "BuildKit tourne dans le conteneur du job, le temps de la commande, sous un utilisateur non root"
      - "Le runner prête son propre démon Docker au job"
      - "GitLab construit l'image sur ses serveurs et la rend au job"
    correct: 1
    explanation: "buildctl-daemonless.sh démarre BuildKit dans le conteneur du job et l'arrête à la fin. Rootless, il ne demande pas le mode privilégié, mais il a besoin d'appels système que le filtre seccomp par défaut de Docker bloque : les runners partagés de gitlab.com les laissent passer, un runner à vous demande un réglage, vu à l'étape 05."
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | grep -q '^build-image ' || { echo "Le dernier pipeline de main n'a pas de job build-image : avez-vous copié et publié 02-buildkit.yml ?"; exit 1; }
echo "$OUT" | grep -q '^build-image success$' || { echo "build-image n'est pas vert : $(echo "$OUT" | grep '^build-image '). En cours ? Relancez la vérification dans une minute. En échec ? Lisez la fin de son log."; exit 1; }
echo "L'image se construit dans le pipeline, sans démon."
```

> ⚖️ Chaque job part d'un conteneur neuf : BuildKit y reconstruit tout, `npm ci` compris, même quand seul `server.js` a changé. Le cache de construction se garde dans le registre : `--export-cache type=registry,ref=$CI_REGISTRY_IMAGE:cache` l'écrit, `--import-cache` le relit au job suivant. 📖 [GitLab : Use caching in rootless mode](https://docs.gitlab.com/ci/docker/using_buildkit/#use-caching-in-rootless-mode)

> ⚖️ BuildKit rootless n'est pas la seule façon de construire sans démon : **Buildah** construit lui aussi sans démon, et **Kaniko**, longtemps la solution courante, a été archivé par Google en 2025 : la documentation de GitLab décrit le passage de Kaniko à BuildKit ([Migrate from Kaniko to BuildKit](https://docs.gitlab.com/ci/docker/using_buildkit/#migrate-from-kaniko-to-buildkit)). Le bit [Construire une image dans un pipeline](https://byte-layers.com/fr/bits/container-build-in-ci) les compare.
