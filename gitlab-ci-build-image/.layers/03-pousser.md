---
title: "03 - Pousser l'image dans le registre du projet"
description: "Trouver la variable qui tague l'image par commit, pousser l'image dans le Container Registry du projet avec le jeton du job, voir la poussée refusée sans identifiants, lancer l'image sur son poste, puis compter les tags."
---

Une image qui disparaît avec le job ne sert à rien. On la pousse dans le **Container Registry** du projet : un registre d'images rangé dans GitLab, à côté du code, à l'adresse `registry.gitlab.com/<groupe>/<projet>`. En 03.1, vous trouvez la valeur qui tague l'image ; les trois parties suivantes sont des expériences sur la poussée et sur l'image poussée.

## 03.1 - Pousser l'image dans le registre

<!-- goal: configure, run -->

Ouvrez `atelier/pipelines/03-push.yml`. Le job `build-image` y gagne une variable, une connexion au registre et une sortie qui pousse :

```yaml
  variables:
    BUILDKITD_FLAGS: --oci-worker-no-process-sandbox   # rootless : pas de bac à sable par processus
    IMAGE: "$CI_REGISTRY_IMAGE:____"   # une variable prédéfinie qui identifie le commit : docs.gitlab.com/ci/variables/predefined_variables
  before_script:
    - mkdir -p ~/.docker
    - echo "{\"auths\":{\"$CI_REGISTRY\":{\"username\":\"$CI_REGISTRY_USER\",\"password\":\"$CI_JOB_TOKEN\"}}}" > ~/.docker/config.json
  script:
    - buildctl-daemonless.sh build
        --frontend dockerfile.v0
        --local context=.
        --local dockerfile=.
        --output type=image,name=$IMAGE,push=true
```

| Élément | Rôle |
|---|---|
| `$CI_REGISTRY_IMAGE` | variable prédéfinie : l'adresse de l'image du projet, `registry.gitlab.com/<groupe>/<projet>` |
| `$CI_REGISTRY`, `$CI_REGISTRY_USER` | l'adresse du registre et l'utilisateur du job, `gitlab-ci-token` |
| `$CI_JOB_TOKEN` | un jeton créé pour ce job, valable le temps du job : il ouvre le registre du projet en écriture |
| `~/.docker/config.json` | le fichier d'identifiants que lisent les outils de conteneurs, BuildKit compris ; `echo` l'écrit avec les trois variables, les `\"` sont des guillemets dans la chaîne |
| `push=true` | envoyer l'image au registre, sous le nom `$IMAGE` |

Le jeton n'apparaît jamais dans le fichier du pipeline : GitLab le crée au début du job et l'invalide à la fin.

Reste le **tag** de l'image, la partie après les deux-points. Il vaut `____` : remplacez-le par la variable prédéfinie qui identifie le commit construit, dans sa forme complète, pour que chaque image dise de quel code elle vient. Copiez d'abord le fichier dans votre projet :

```exec
label: "Copier le pipeline qui pousse"
---
cp atelier/pipelines/03-push.yml atelier/calculatrice/.gitlab-ci.yml
```

Puis, dans `atelier/calculatrice/.gitlab-ci.yml`, remplacez `____` sur la ligne `IMAGE:`.

📖 [GitLab : Predefined CI/CD variables](https://docs.gitlab.com/ci/variables/predefined_variables/#predefined-variables)

```hint
Dans la table des variables prédéfinies, cherchez celles qui décrivent le commit. Il en faut une qui donne son identifiant complet, ses quarante caractères, pas sa forme courte.
```

````solution
`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
build-image:
  stage: image
  needs: [unit-tests]
  image:
    name: moby/buildkit:v0.35.1-rootless@sha256:7d02292556e66feea6d2d89b7ec143503b57e4f59a4efc6b7ece8547e4d3e5be
    entrypoint: [""]           # sinon l'image lance son démon et le job attend
  variables:
    BUILDKITD_FLAGS: --oci-worker-no-process-sandbox   # rootless : pas de bac à sable par processus
    IMAGE: "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
  before_script:
    - mkdir -p ~/.docker
    - echo "{\"auths\":{\"$CI_REGISTRY\":{\"username\":\"$CI_REGISTRY_USER\",\"password\":\"$CI_JOB_TOKEN\"}}}" > ~/.docker/config.json
  script:
    - buildctl-daemonless.sh build
        --frontend dockerfile.v0
        --local context=.
        --local dockerfile=.
        --output type=image,name=$IMAGE,push=true
```
````

La valeur trouvée, publiez le pipeline :

```exec
label: "Publier le pipeline qui pousse"
---
(cd atelier/calculatrice && git commit -am "Pousse l'image sous le SHA du commit" && git push)
```

Quand `build-image` est vert, ouvrez **Deploy**, **Container registry** : le dépôt d'images `calculatrice-image` est apparu. Ouvrez-le : il a un tag de quarante caractères, le SHA de votre commit.

![Le dépôt d'images du projet dans Deploy > Container registry : un tag de quarante caractères, environ 78 Mio (projet de test calculatrice-image-r7, décembre 2026)](assets/03-1-container-registry.webp)

```verify
grep -q '____' atelier/calculatrice/.gitlab-ci.yml && { echo "Il reste ____ dans atelier/calculatrice/.gitlab-ci.yml : remplacez-le par la variable du commit, puis publiez."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh --tags) || exit 1
echo "$OUT" | grep -q '^build-image success$' || { echo "build-image n'est pas vert dans le dernier pipeline de main : $(echo "$OUT" | grep '^build-image ' || echo absent). En cours ? Relancez la vérification dans une minute."; exit 1; }
SHA=$(git -C atelier/calculatrice rev-parse HEAD)
echo "$OUT" | grep -q "^tag $SHA$" || { echo "Le registre n'a pas d'image taguée $SHA, le SHA de votre dernier commit : le tag est-il la variable qui donne le SHA complet du commit (la forme courte ne fait que 8 caractères) ?"; exit 1; }
echo "L'image est dans le registre, taguée par le SHA du commit."
```

## 03.2 - Pousser sans identifiants

<!-- goal: run, observe -->

🧪 **Expérience.** `atelier/pipelines/03-sans-connexion.yml` est le pipeline qui pousse, tag compris, sans le `before_script` qui écrit `~/.docker/config.json`.

```quiz
prompt: "Avant de lancer : sans fichier d'identifiants, que va faire build-image ?"
answers:
  - "Construire l'image, puis échouer au moment de la pousser"
  - "Pousser quand même : le job tourne dans le projet, il a les droits"
  - "Échouer avant de construire quoi que ce soit"
correct: 1
explanation: "Gardez votre réponse en tête, et vérifiez-la dans le log."
```

Remplacez le pipeline par ce fichier, puis publiez-le :

```exec
label: "Copier et publier le pipeline sans connexion"
---
cp atelier/pipelines/03-sans-connexion.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Pousse sans identifiants" && git push)
```

`build-image` construit les cinq étapes du `Dockerfile`, puis échoue à l'envoi. La fin de son log :

```text
#10 pushing layers
#10 ERROR: failed to push registry.gitlab.com/…/calculatrice-image:…: push access denied, repository does not exist or may require authorization: server message: insufficient_scope: authorization failed
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi le registre refuse-t-il l'image, alors que le projet est public ?"
    answers:
      - "Public ouvre la lecture à tous ; écrire demande des identifiants, ici le jeton du job"
      - "Le registre refuse les images construites sans démon"
      - "Le tag par commit n'est pas autorisé"
    correct: 1
    explanation: "push access denied, insufficient_scope : le registre n'a reçu aucune identité, donc aucun droit d'écriture. Le jeton du job, CI_JOB_TOKEN, existe bien dans le job, mais rien ne le donne à BuildKit tant que config.json n'est pas écrit."
  - prompt: "À quel moment le job a-t-il échoué ?"
    answers:
      - "Après la construction, à l'envoi des couches"
      - "Avant la construction"
      - "Pendant npm ci"
    correct: 1
    explanation: "La construction n'a pas besoin du registre de destination : l'erreur n'arrive qu'à l'envoi. Un job qui construit n'a pas prouvé qu'il sait pousser."
```

Remettez la connexion en annulant ce dernier commit : `git revert` crée un commit qui annule le précédent.

```exec
label: "Annuler le retrait de la connexion"
---
(cd atelier/calculatrice && git revert --no-edit HEAD && git push)
```

```verify
grep -q 'config.json' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline n'écrit plus ~/.docker/config.json : relancez le bloc « Annuler le retrait de la connexion »."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | grep -q '^build-image success$' || { echo "build-image n'est pas vert sur le dernier pipeline : $(echo "$OUT" | grep '^build-image ' || echo absent). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "Avec le jeton du job, la poussée repasse."
```

## 03.3 - Lancer l'image sur votre poste

<!-- goal: run, observe -->

🧪 **Expérience.** L'image est dans le registre d'un projet public : n'importe quel poste avec Docker peut la télécharger et la lancer. Lancez-la sur le vôtre :

```exec
label: "Lancer l'image du registre"
---
(cd atelier/calculatrice && P=$(git remote get-url origin | sed -E 's#^.*gitlab\.com[:/]##; s#\.git$##' | tr 'A-Z' 'a-z') && docker run -d --rm --name calculatrice -p 3000:3000 "registry.gitlab.com/$P:$(git rev-parse HEAD)")
```

| Morceau | Rôle |
|---|---|
| `git remote get-url origin \| sed … \| tr …` | tire `<groupe>/<projet>` de l'adresse de votre projet, en minuscules comme dans le registre |
| `git rev-parse HEAD` | le SHA de votre dernier commit : le tag que le pipeline a donné à l'image |
| `docker run -d --rm --name calculatrice` | lance l'image en arrière-plan, sous le nom `calculatrice`, et supprime le conteneur à son arrêt |
| `-p 3000:3000` | relie le port 3000 de votre poste au port 3000 du conteneur, celui du serveur |

Docker télécharge l'image, puis démarre le conteneur et affiche son identifiant. Sur un Mac à puce Apple, l'image, construite pour `linux/amd64` par un runner x86, tourne en émulation : elle démarre plus lentement, sans rien changer d'autre.

Le serveur met une ou deux secondes à démarrer, davantage en émulation : si `curl` répond par une erreur de connexion, relancez-le. Demandez une addition au serveur :

```exec
label: "Appeler la calculatrice"
---
curl -s "localhost:3000/add?a=2&b=3"
```

Le serveur de la calculatrice, lancé depuis l'image, répond en JSON :

```text
{"result":5}
```

Le conteneur tourne en arrière-plan jusqu'à ce qu'on l'arrête. Arrêtez-le :

```exec
label: "Arrêter le conteneur"
---
docker stop calculatrice
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi votre poste a-t-il pu télécharger l'image sans docker login ?"
    answers:
      - "Le projet est public : son registre se lit sans identifiants"
      - "Le jeton du job est resté valable sur votre poste"
      - "docker run se connecte tout seul à gitlab.com"
    correct: 1
    explanation: "Le registre suit la visibilité du projet. Pour un projet privé, il faudrait docker login registry.gitlab.com avec un jeton d'accès personnel ; le jeton du job, lui, ne vit que le temps du job."
  - prompt: "Ce que vous avez lancé est-il exactement ce que le pipeline a construit, après unit-tests ?"
    answers:
      - "Oui : le tag désigne l'image construite à partir de ce commit, après unit-tests"
      - "Non : docker run a reconstruit l'image sur votre poste"
      - "Seulement si Node est installé sur votre poste"
    correct: 1
    explanation: "docker run a téléchargé l'image du registre, sans rien construire. C'est l'intérêt d'une image : le même objet tourne en CI, sur un poste et en production."
```

> ⚖️ L'image ne contient qu'une architecture, celle du runner. Pour des machines ARM (serveurs Graviton, Mac à puce Apple), BuildKit sait construire une image **multi-architecture** en une commande (`--opt platform=linux/amd64,linux/arm64`), au prix d'une construction plus longue, en émulation pour l'architecture étrangère. 📖 [GitLab : Build multi-platform images in rootless mode](https://docs.gitlab.com/ci/docker/using_buildkit/#build-multi-platform-images-in-rootless-mode)

## 03.4 - Publier un nouveau commit et compter les tags

<!-- goal: run, observe -->

🧪 **Expérience.** Ajoutez une ligne au README de la calculatrice, puis publiez ; dans la commande, `>>` ajoute le texte à la fin du fichier, sans effacer ce qui y est déjà :

```exec
label: "Modifier le README et publier"
---
(cd atelier/calculatrice && echo "Image construite par la CI, taguée par commit." >> README.md && git commit -am "README : l'image" && git push)
```

```quiz
prompt: "Avant de regarder : que deviennent les images déjà dans le registre ?"
answers:
  - "Elles sont remplacées par la nouvelle"
  - "Elles restent, à côté d'une nouvelle image taguée par le nouveau commit"
  - "Elles sont supprimées à la fin du pipeline"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans le registre."
```

Quand le pipeline est vert, ouvrez à nouveau **Deploy**, **Container registry**, puis le dépôt `calculatrice-image`, ou listez les tags depuis le terminal :

```exec
label: "Lister les tags du registre"
---
sh atelier/tools/pipeline.sh --tags | grep '^tag '
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Que représentent les tags du registre ?"
    answers:
      - "Un par commit dont build-image a poussé l'image (03.1, le revert de 03.2, ce commit), et les anciens restent"
      - "Un seul : le tag latest, mis à jour"
      - "Un par pipeline lancé depuis l'étape 02, réussi ou non"
    correct: 1
    explanation: "Le tag vaut le SHA du commit, qui change à chaque commit : chaque poussée réussie ajoute un tag. Les pipelines de l'étape 02 ne poussaient pas, celui de 03.2 a échoué à pousser."
  - prompt: "Quel est l'intérêt d'un tag par commit, plutôt que latest ?"
    answers:
      - "On sait toujours quel code tourne, et revenir en arrière, c'est relancer un tag qui existe encore"
      - "Les images sont plus petites"
      - "Le registre ne garde que la dernière image, ce qui économise de la place"
    correct: 1
    explanation: "latest bouge à chaque push : deux serveurs qui ont tiré latest à des moments différents ne font pas tourner le même code. Un tag par commit se déploie, se compare et se restaure."
```

```verify
OUT=$(sh atelier/tools/pipeline.sh --tags) || exit 1
SHA=$(git -C atelier/calculatrice rev-parse HEAD)
echo "$OUT" | grep -q "^tag $SHA$" || { echo "Le registre n'a pas encore l'image de votre dernier commit : le pipeline est-il vert ? Relancez la vérification quand build-image a fini."; exit 1; }
N=$(echo "$OUT" | grep -c '^tag ')
[ "$N" -ge 3 ] || { echo "Le registre n'a que $N tag(s) de 40 caractères : il en faut un pour 03.1, un pour le revert de 03.2 et un pour le commit du README. Lequel manque ?"; exit 1; }
echo "Un tag par commit poussé : chaque image dit de quel code elle vient."
```

> ⚖️ Un tag par commit n'est immuable que par convention : relancer `build-image` sur le même commit (**Retry**) repousse le même tag, souvent avec un digest différent, et un job mal écrit pourrait écraser n'importe quel tag. GitLab sait le limiter : une règle de **tags protégés** (*Settings*, *Packages and registries*, offre gratuite comprise) réserve la poussée de certains tags à des rôles choisis, et une règle de **tags immuables** (offre Ultimate) refuse toute nouvelle poussée sur un tag qui existe. 📖 [GitLab : Protected container tags](https://docs.gitlab.com/user/packages/container_registry/protected_container_tags/) · [Immutable container tags](https://docs.gitlab.com/user/packages/container_registry/immutable_container_tags/)

> ⚖️ Chaque commit ajoute une image au registre, et les images prennent de la place. Une **politique de nettoyage** (*Settings*, *Packages and registries*, *Cleanup policies*) supprime les tags anciens selon des règles : garder les dix derniers, supprimer ceux de plus de 90 jours. 📖 [GitLab : Reduce container registry storage](https://docs.gitlab.com/user/packages/container_registry/reduce_container_registry_storage/)
