---
title: "03 - Deux stages et un cache"
description: "Séparer l'installation et les tests en deux stages, constater que le second job ne trouve pas l'environnement du premier, le partager par un cache, puis fusionner develop dans main par une merge request qui affiche le pipeline et ferme l'issue #2."
---

Avec un seul job, il faut ouvrir son log pour savoir si c'est l'installation ou les tests qui ont cassé. On sépare donc l'installation des dépendances, dans un stage `build`, et les tests, dans un stage `test` : la vue du pipeline montre d'un coup d'œil quelle étape casse. 03.1 est un **objectif**, mené comme une **expérience** : avant de publier, prédisez ce que fera `unit-test-job`. 03.2 et 03.3 sont des **objectifs**, avec de moins en moins d'aide : un squelette complet en 03.1, un seul TODO en 03.2, aucun en 03.3.

## 03.1 - Deux stages : build puis test

<!-- goal: configure, observe -->

Un job du stage `test` ne démarre que si tous les jobs du stage `build` ont réussi : c'est l'ordre de la liste `stages`. Quand une même clé vaut pour tous les jobs, elle peut se mettre une fois en haut du fichier : c'est le cas de `image`.

🚧 **À écrire** : remplacez le contenu de `.gitlab-ci.yml` par ce squelette, et complétez-le.

```yaml
# TODO : l'image de tous les jobs, avec image en haut du fichier

stages:
  # TODO : deux stages, build puis test

build-app:
  # TODO : le stage build
  script:
    # TODO : créer .venv et y installer requirements.txt

unit-test-job:
  # TODO : le stage test
  script:
    # TODO : lancer le pytest de .venv/bin
```

📖 [GitLab : `stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`default`, pour les clés globales](https://docs.gitlab.com/ci/yaml/#default)

```hint
`image: python:3.13-slim` en première ligne ; `stages:` avec `  - build` et `  - test` ; `build-app` a `stage: build` et les deux premières commandes de l'étape 02 ; `unit-test-job` a `stage: test` et `- .venv/bin/pytest`.
```

Publiez, puis ouvrez le pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Sépare installation et tests" && git push
```

La vue du pipeline a deux colonnes. `build-app` passe au vert, puis `unit-test-job` échoue. Son log :

```text
$ .venv/bin/pytest
/usr/bin/bash: line 177: .venv/bin/pytest: No such file or directory
ERROR: Job failed: exit code 127
```

Par défaut, chaque job démarre dans un **conteneur neuf**, avec le code du commit et rien d'autre : le dossier `.venv/` créé par `build-app` a disparu avec son conteneur. Le code de sortie `127` veut dire « commande introuvable ». La correction n'est pas de réinstaller dans chaque job, ce qui annulerait l'intérêt du découpage : c'est de transmettre `.venv/` d'un job à l'autre.

````solution
`.gitlab-ci.yml` :

```yaml
image: python:3.13-slim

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
````

Le contrôle suivant attend que le pipeline à deux stages soit fini, et qu'il montre l'échec de `unit-test-job` :

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop."; exit 1; }
echo "$Y" | grep -q 'build-app:' && echo "$Y" | grep -q 'unit-test-job:' || { echo "Le fichier de develop doit avoir les jobs build-app et unit-test-job."; exit 1; }
echo "$Y" | grep -q 'stage: build' && echo "$Y" | grep -q 'stage: test' || { echo "build-app doit être dans le stage build, et unit-test-job dans le stage test."; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"unit-test-job"' || { echo "Le dernier pipeline de develop n'a pas encore le job unit-test-job : le git push a-t-il réussi ?"; exit 1; }
echo "$J" | grep -qE '"status":"(running|pending|created)"' && { echo "Le pipeline tourne encore : relancez la vérification dans une minute."; exit 1; }
echo "Le pipeline a deux stages. Si unit-test-job est rouge, c'est attendu : passez à 03.2."
```

## 03.2 - Partager .venv par un cache

<!-- goal: configure, observe -->

Le **cache** de GitLab garde des fichiers d'un job pour les rendre aux jobs suivants. Déclaré en haut du fichier, il vaut pour tous : à la fin de chaque job, le runner archive les chemins listés ; au début de chaque job, il restaure la dernière archive.

🚧 **À écrire** : dans `.gitlab-ci.yml`, ajoutez un cache global sous la ligne `image`.

```yaml
# TODO : un cache pour tous les jobs, avec cache,
#        qui garde le dossier .venv/ grâce à sa clé paths
```

📖 [GitLab : Caching in GitLab CI/CD](https://docs.gitlab.com/ci/caching/) · [`cache:paths`](https://docs.gitlab.com/ci/yaml/#cachepaths)

```hint
Deux lignes de plus : `cache:` puis, indenté, `paths:` suivi de `  - .venv/`.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Partage .venv par un cache" && git push
```

Le pipeline passe au vert. Dans le log de `build-app`, à la fin :

```text
Saving cache for successful job
Creating cache default-protected...
.venv/: found 2034 matching artifact files and directories
Created cache
```

Et au début de celui de `unit-test-job` :

```text
Restoring cache
Checking cache for default-protected...
Successfully extracted cache
```

Les lignes exactes varient selon le runner, mais on y lit toujours la création, puis la restauration. Le nom du cache, `default-protected`, vient de sa **clé** : sans clé, elle vaut `default`. GitLab y ajoute `-protected` ou `-non_protected` selon que le pipeline a, ou non, les droits d'une branche protégée : un job lancé sur une branche quelconque ne peut pas remplir le cache que lisent les branches protégées. 📖 [Cache key names](https://docs.gitlab.com/ci/caching/#cache-key-names)

> ⚖️ **Sur une instance GitLab à vous**, le cache est gardé par le runner, sur sa machine. Si `unit-test-job` affiche `WARNING: Cache file does not exist` alors que `build-app` a écrit le cache, votre runner exécute les deux jobs dans des emplacements de cache différents ; plusieurs runners, ou un runner à plusieurs jobs simultanés, ont besoin d'un cache partagé, par exemple un stockage S3. 📖 [Cache: Where the caches are stored](https://docs.gitlab.com/ci/caching/#where-the-caches-are-stored)

Ce cache sans clé est volontairement naïf : il sert le même `.venv/` quelles que soient les dépendances, et rien ne garantit qu'il soit là. Le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) lui donne une clé et le compare à un **artefact** ; le principe est dans le bit [Cache ou artefacts : partager des fichiers entre jobs](https://byte-layers.com/fr/bits/cache-vs-artifacts).

````solution
`.gitlab-ci.yml` :

```yaml
image: python:3.13-slim

cache:
  paths:
    - .venv/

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
````

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop."; exit 1; }
echo "$Y" | grep -A3 '^cache:' | grep -q '\.venv/' || { echo "Le fichier n'a pas de cache global sur .venv/ : cache, puis paths."; exit 1; }
echo "$Y" | sed -n '/^unit-test-job:/,/^$/p' | grep -q 'pip install' && { echo "unit-test-job réinstalle les dépendances : c'est le cache qui doit lui apporter .venv/."; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"build-app"' && echo "$J" | grep -q '"name":"unit-test-job"' || { echo "Le dernier pipeline doit avoir les jobs build-app et unit-test-job."; exit 1; }
echo "Deux stages, et un pipeline vert grâce au cache."
```

> ⚖️ Le découpage a un coût : deux conteneurs au lieu d'un, plus l'archivage et la restauration du cache. Comparez la durée de ce pipeline à celle de l'étape 02 : sur trois tests, il est plus lent. Il paie quand l'installation est longue et les jobs nombreux, et pour la lisibilité : un rouge dans `build` ou dans `test` ne dit pas la même chose.

## 03.3 - Fusionner dans main

<!-- goal: observe -->

Ouvrez une merge request de `develop` vers `main`, comme au lab précédent : **Code > Merge requests**, **New merge request**, source `develop`, cible `main`. Titre : `Tester automatiquement à chaque push` ; description : `Closes #2`, ou le numéro de votre issue si vous êtes passé par le rattrapage. Décochez **Delete source branch when merge request is accepted**, puis **Create merge request**.

La page de la merge request affiche maintenant un encadré de pipeline : celui du dernier commit de `develop`, avec son statut. Un relecteur sait, avant de fusionner, que les tests passent. Cliquez sur **Merge**.

Ouvrez **Build > Pipelines** : la fusion a créé un commit sur `main`, et donc un nouveau pipeline, sur `main` cette fois. Les tests tournent désormais sur les deux branches, à chaque push.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/.gitlab-ci.yml?ref=main" >/dev/null 2>&1 || { echo "main n'a pas encore le .gitlab-ci.yml : la merge request est-elle fusionnée ?"; exit 1; }
curl -fsS "$A/issues?state=closed&search=push" 2>/dev/null | grep -q '"iid"' || { echo "L'issue « Tester automatiquement à chaque push » est encore ouverte : la description contenait-elle Closes suivi de son numéro ?"; exit 1; }
S=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "main a son pipeline vert, et l'issue des tests est fermée." ;;
  failed) echo "Le pipeline de main a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le pipeline de main est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

Mettez votre clone à jour :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull && git switch develop
```

## Récapitulatif

- `.gitlab-ci.yml`, à la racine, décrit le pipeline : des **jobs** rangés dans des **stages**, lancés à chaque push.
- Un job dit son `stage`, son `image` et son `script` ; la première commande qui échoue fait échouer le job.
- Le **log** d'un job montre chaque commande et sa sortie ; un test qui échoue rend le pipeline rouge et dit pourquoi.
- Par défaut, chaque job part d'un conteneur neuf : ce qu'un job crée disparaît, sauf ce qu'on transmet.
- Un **cache** sur `.venv/` le transmet au job suivant ; sans clé, il est naïf, et il est séparé entre branches protégées et non protégées.
- La merge request affiche le pipeline avant le bouton **Merge**.

Le lab [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag) repart de ce pipeline.
