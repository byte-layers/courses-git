---
title: "03 - Deux stages et un cache"
description: "Lancer un pipeline donné en deux stages, build puis test, prédire et lire l'échec du second job qui ne trouve pas l'environnement du premier, puis le partager par un cache."
---

Avec un seul job, il faut ouvrir son log pour savoir si c'est l'installation ou les tests qui ont cassé. On sépare donc l'installation des dépendances, dans un stage `build`, et les tests, dans un stage `test` : la vue du pipeline montre d'un coup d'œil quelle étape casse. 03.1 et 03.2 sont des **objectifs**, menés comme des **expériences**.

## 03.1 - Séparer installation et tests en deux stages

<!-- goal: run, observe -->

🧪 **Expérience.** Ouvrez `atelier/pipelines/03-two-stages.yml` :

```yaml
image: python:3.13-slim      # en haut du fichier : vaut pour tous les jobs

stages:
  - build
  - test

build-app:
  stage: build
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt

unit-test-job:
  stage: test
  script:
    - .venv/bin/pytest
```

Deux nouveautés : `image` passe en haut du fichier, où elle vaut pour tous les jobs ; et un job du stage `test` ne démarre que si tous les jobs du stage `build` ont réussi, dans l'ordre de la liste `stages`.

```quiz
prompt: "Avant de lancer : build-app crée .venv/ et y installe pytest. Que va faire unit-test-job ?"
answers:
  - "Lancer les tests avec le pytest installé par build-app, et réussir"
  - "Échouer : il ne trouvera pas .venv/bin/pytest"
  - "Attendre qu'on lui transmette .venv/ à la main"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans le log."
```

Remplacez le pipeline de votre projet par ce fichier :

```exec
label: "Copier le pipeline à deux stages"
---
cp atelier/pipelines/03-two-stages.yml atelier/ipconvert/.gitlab-ci.yml
```

Le fichier remplacé, publiez-le : le `git push` lance le pipeline.

```exec
label: "Publier le pipeline à deux stages"
---
(cd atelier/ipconvert && git commit -am "Sépare installation et tests" && git push)
```

La vue du pipeline a deux colonnes. `build-app` passe au vert, puis `unit-test-job` échoue. Son log :

```text
$ .venv/bin/pytest
/usr/bin/bash: line 177: .venv/bin/pytest: No such file or directory
ERROR: Job failed: exit code 127
```

📖 [GitLab : `stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`image`](https://docs.gitlab.com/ci/yaml/#image)

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi unit-test-job ne trouve-t-il pas .venv/bin/pytest, que build-app vient d'installer ?"
    answers:
      - "Chaque job démarre dans un conteneur neuf, avec le code du commit et rien d'autre"
      - "build-app a échoué sans le dire"
      - "pytest n'est pas dans requirements.txt"
    correct: 1
    explanation: "Le dossier .venv/ créé par build-app a disparu avec son conteneur. Réinstaller dans chaque job annulerait l'intérêt du découpage : il faut transmettre .venv/ d'un job à l'autre."
  - prompt: "Que veut dire exit code 127 ?"
    answers:
      - "Commande introuvable"
      - "Un test a échoué"
      - "Le runner a manqué de mémoire"
    correct: 1
    explanation: "127 est le code du shell pour une commande qu'il ne trouve pas. Un test qui échoue, à l'étape 02, rendait 1."
```

## 03.2 - Partager .venv par un cache

<!-- goal: run, observe -->

🧪 **Expérience.** Le **cache** de GitLab garde des fichiers d'un job pour les rendre aux jobs suivants. Déclaré en haut du fichier, il vaut pour tous : à la fin de chaque job, le runner archive les chemins listés ; au début de chaque job, il restaure la dernière archive. `atelier/pipelines/03-cache.yml` ajoute ces trois lignes sous `image` :

```yaml
cache:                       # gardé à la fin de chaque job, rendu au début du suivant
  paths:
    - .venv/
```

Remplacez le pipeline de votre projet par ce fichier :

```exec
label: "Copier le pipeline avec cache"
---
cp atelier/pipelines/03-cache.yml atelier/ipconvert/.gitlab-ci.yml
```

Le fichier remplacé, publiez-le : le `git push` lance le pipeline.

```exec
label: "Publier le pipeline avec cache"
---
(cd atelier/ipconvert && git commit -am "Partage .venv par un cache" && git push)
```

Le pipeline passe au vert. Lisez la fin du log de `build-app`, puis le début de celui de `unit-test-job` : cherchez dans chacun les lignes qui parlent du cache.

Le nom du cache, `default-protected` sur une branche protégée, vient de sa **clé** : sans clé, elle vaut `default`. GitLab y ajoute `-protected` ou `-non_protected` selon que le pipeline a, ou non, les droits d'une branche protégée. 📖 [Cache key names](https://docs.gitlab.com/ci/caching/#cache-key-names)

> ⚖️ **Sur une instance GitLab à vous**, le cache est gardé par le runner, sur sa machine. Si `unit-test-job` affiche `WARNING: Cache file does not exist` alors que `build-app` a écrit le cache, vos jobs s'exécutent dans des emplacements de cache différents ; plusieurs runners ont besoin d'un cache partagé, par exemple un stockage S3. 📖 [Where the caches are stored](https://docs.gitlab.com/ci/caching/#where-the-caches-are-stored)

📖 [GitLab : Caching in GitLab CI/CD](https://docs.gitlab.com/ci/caching/) · [`cache:paths`](https://docs.gitlab.com/ci/yaml/#cachepaths)

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Dans le log de unit-test-job, quelle ligne montre que le cache lui a servi ?"
    answers:
      - "Successfully extracted cache"
      - "Created cache"
      - "Job succeeded"
    correct: 1
    explanation: "Created cache est écrit à la fin d'un job, d'abord par build-app. unit-test-job, au début du sien, restaure l'archive : Successfully extracted cache."
  - prompt: "Ce cache est-il garanti ?"
    answers:
      - "Non : c'est une accélération, rien ne garantit qu'il soit là au job suivant"
      - "Oui : GitLab le garde tant que le projet existe"
      - "Oui, mais seulement sur main"
    correct: 1
    explanation: "Un cache peut manquer : un autre runner, un cache vidé, une clé différente. Ce cache sans clé est volontairement naïf ; le lab Accélérer et factoriser le pipeline Python lui donne une clé. Pour un résultat garanti, il y a l'artefact : c'est l'étape 04."
```

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"build-app"' && echo "$J" | grep -q '"name":"unit-test-job"' || { echo "Le dernier pipeline de develop doit avoir les jobs build-app et unit-test-job : avez-vous copié 03-cache.yml ?"; exit 1; }
echo "Deux stages, et un pipeline vert grâce au cache."
```

> ⚖️ Le découpage a un coût : deux conteneurs au lieu d'un, plus l'archivage et la restauration du cache. Comparez la durée de ce pipeline à celle de l'étape 02 : sur trois tests, il est plus lent. Il paie quand l'installation est longue et les jobs nombreux, et pour la lisibilité : un rouge dans `build` ou dans `test` ne dit pas la même chose.
