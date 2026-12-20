---
title: "05 - Sur votre runner, signer, ranger"
description: "Ce qui change quand on construit avec son propre runner (seccomp, mode privilégié, Buildah), signer l'image avec Cosign, puis ranger le poste."
---

Cette étape dit ce qui change hors de gitlab.com, puis range votre poste.

## 05.1 - Construire sur votre propre runner

Sur gitlab.com, `build-image` passe sans réglage : les runners partagés tournent en mode privilégié, ce que BuildKit n'utilise pas mais qui lui laisse les appels système dont il a besoin. Sur un runner à vous, avec l'executor Docker par défaut, le même job peut échouer :

```text
fork/exec /proc/self/exe: operation not permitted
```

Même sans root, BuildKit crée des espaces de noms utilisateur et des points de montage. Le profil **seccomp** par défaut de Docker, un filtre des appels système qu'un conteneur peut faire, les bloque. Trois réponses, de la plus fine à la plus large :

| Réponse | Où | Ce qu'elle ouvre |
|---|---|---|
| un profil seccomp qui autorise ces appels | `security_opt` de la section `[runners.docker]` du `config.toml` | les seuls appels nécessaires |
| **Buildah** en rootless, à la place de BuildKit | l'image et le `script` du job | rien de plus au runner, selon sa configuration |
| `privileged = true` | `[runners.docker]` du `config.toml` | presque tous les droits de la machine, à chaque job du runner |

La documentation de GitLab déconseille `seccomp:unconfined`, qui retire tout filtre. Le mode privilégié se réserve à un runner dédié aux constructions, avec un tag que seuls les jobs de construction demandent. Le lab [Un runner GitLab sur votre poste](https://byte-layers.com/fr/labs/gitlab-runner-local) installe un runner, et le bit [Configurer un runner](https://byte-layers.com/fr/bits/runner-configuration) présente son `config.toml`.

📖 [GitLab : Rootless build fails with permission errors](https://docs.gitlab.com/ci/docker/using_buildkit/#rootless-build-fails-with-permission-errors) · [Hosted runners on Linux : Docker-in-Docker support](https://docs.gitlab.com/ci/runners/hosted_runners/linux/#docker-in-docker-support)

## 05.2 - Comprendre ce que la signature ajoute

Le tag par commit dit de quel code vient l'image ; il ne prouve pas que c'est votre pipeline qui l'a poussée. **Cosign**, du projet Sigstore, signe l'image dans le pipeline : la signature est rangée dans le registre, à côté de l'image, et un serveur peut refuser de lancer une image dont la signature manque. Sur gitlab.com, la signature *keyless* se fait avec l'identité du job, sans clé à garder.

📖 [GitLab : Use Sigstore for keyless signing and verification](https://docs.gitlab.com/ci/yaml/signing_examples/)

## 05.3 - Ranger votre poste

Supprimez les images de la calculatrice téléchargées par `docker run` :

```exec
label: "Supprimer les images locales de la calculatrice"
---
docker images --format '{{.Repository}}:{{.Tag}}' | grep '/calculatrice-image' | while read i; do docker rmi "$i"; done
```

| Morceau | Rôle |
|---|---|
| `docker images --format '{{.Repository}}:{{.Tag}}'` | liste les images de votre poste, une par ligne, sous la forme `nom:tag` |
| `grep '/calculatrice-image'` | ne garde que celles de votre projet |
| `while read i; do docker rmi "$i"; done` | supprime chacune ; sans image à supprimer, la boucle ne fait rien |

Gardez le projet `calculatrice-image` et son registre : ils servent à déployer l'image dans un environnement. Si vous n'en avez plus besoin, **Settings**, **General**, **Advanced**, **Delete project** supprime le projet et ses images.

Si vous avez créé un jeton en 01.2, supprimez son fichier, puis révoquez-le sur gitlab.com : **Edit profile**, **Personal access tokens**, **Revoke** sur sa ligne.

```bash
rm -f atelier/.jeton-gitlab
```

## Récap

- Vu `docker build` échouer dans un job, faute de démon, et pourquoi Docker-in-Docker demande un runner privilégié.
- Construit l'image avec BuildKit rootless, sans démon Docker et sans demander le mode privilégié.
- Poussé l'image dans le Container Registry avec le jeton du job, sous le SHA du commit, et lancé chez vous l'image exacte que le pipeline a construite.
- Vu la poussée refusée sans identifiants, et chaque commit ajouter un tag à côté des anciens.
- Scanné l'image et le `Dockerfile` avec Trivy, et vu qu'un scan rouge n'empêche pas l'image vulnérable d'être déjà dans le registre.
