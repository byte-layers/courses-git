---
title: "03 - Deux stages et un cache"
description: "Séparer l'installation et les tests en deux stages, constater que le second job ne trouve pas l'environnement du premier, le partager par un cache, puis fusionner develop dans main par une merge request qui affiche le pipeline et ferme l'issue #2."
---

Avec un seul job, il faut ouvrir le log pour savoir si c'est l'installation ou les tests qui ont cassé. On les sépare en deux stages, `build` puis `test` : la vue du pipeline montre d'un coup d'œil quel stage casse.

Chaque expérience de cette étape est un commit et un push, et souvent un `git revert` pour revenir en arrière : Git sert de banc d'essai. Le pipeline sera rouge entre 03.1 et 03.2, et pendant plusieurs expériences : c'est voulu.

L'aide diminue : en 03.1, la structure du fichier ; en 03.2, une seule consigne.

## 03.1 - Séparer l'installation et les tests en deux stages

<!-- goal: configure, observe -->

Un job du stage `test` ne démarre que si tous les jobs du stage `build` ont réussi : c'est l'ordre de la liste `stages`. Une clé commune à tous les jobs, comme `image`, peut s'écrire une fois en haut du fichier ; GitLab conseille de la ranger sous `default:`, les deux formes marchent ici.

🚧 **À écrire** : remplacez le contenu de `.gitlab-ci.yml`, dans votre clone, par ce squelette complété.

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

📖 [GitLab : `stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`default`](https://docs.gitlab.com/ci/yaml/#default)

```hint
`image: python:3.13-slim` en première ligne ; `stages:` avec `  - build` et `  - test` ; `build-app` a `stage: build` et les deux premières commandes de l'étape 02 ; `unit-test-job` a `stage: test` et `- .venv/bin/pytest`.
```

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

```quiz
title: "Avant de publier"
questions:
  - prompt: "unit-test-job lance .venv/bin/pytest, que build-app vient d'installer. Que va-t-il se passer ?"
    answers:
      - "unit-test-job échoue : il ne trouve pas .venv/"
      - "Les deux jobs passent au vert"
      - "build-app échoue"
    correct: 1
    explanation: "Publiez et regardez : la réponse est dans le log de unit-test-job."
```

Publiez le fichier : le `git push` lance le pipeline à deux stages, qu'il faut ensuite ouvrir.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Sépare installation et tests" && git push
```

🧪 La vue a deux colonnes. `build-app` passe au vert, puis `unit-test-job` échoue :

![La vue du pipeline : la colonne build avec build-app en vert, la colonne test avec unit-test-job en rouge](assets/03-1-two-stages.webp)

Le log de `unit-test-job` se termine ainsi (le numéro de ligne peut différer) :

```text
$ .venv/bin/pytest
/usr/bin/bash: line 182: .venv/bin/pytest: No such file or directory
ERROR: Job failed: exit code 127
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi unit-test-job ne trouve-t-il pas .venv/ ?"
    answers:
      - "build-app a échoué sans le dire"
      - "pytest n'est pas dans requirements.txt"
      - "Chaque job démarre dans un conteneur neuf, avec le code du commit et rien d'autre"
    correct: 3
    explanation: "Le dossier .venv/ a disparu avec le conteneur de build-app. Le code 127 veut dire « commande introuvable ». Réinstaller dans chaque job annulerait le découpage : il faut transmettre .venv/ d'un job à l'autre."
```

Le contrôle attend la fin du pipeline à deux stages :

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
JETON=~/byte-layers/git/ci-python/.jeton-gitlab; case "$H" in https://*) [ -s "$JETON" ] || JETON="" ;; *) JETON="" ;; esac
curl() { if [ -n "$JETON" ]; then command curl -H @- "$@" <<EOF
PRIVATE-TOKEN: $(cat "$JETON")
EOF
else command curl "$@"; fi; }
case "$(curl -s -o /dev/null -w '%{http_code}' "$A")" in
  429) if [ -n "$JETON" ]; then echo "GitLab limite les lectures de votre compte : attendez une minute, puis relancez la vérification."; else echo "GitLab limite les lectures sans token : 60 par heure pour une même connexion internet. Votre travail n'est pas en cause. Attendez, ou créez un token (« Plusieurs sur la même connexion ? », étape 01)."; fi; exit 1 ;;
  401) echo "GitLab refuse le token de ~/byte-layers/git/ci-python/.jeton-gitlab : il a expiré ou il est mal copié. Recréez-le, ou supprimez ce fichier."; exit 1 ;;
  403) echo "Le token de ~/byte-layers/git/ci-python/.jeton-gitlab n'a pas la portée read_api : recréez-le avec cette seule portée, ou supprimez ce fichier."; exit 1 ;;
esac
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

🧪 **Inverser l'ordre des stages.** Dans `.gitlab-ci.yml`, écrivez `test` avant `build` dans la liste `stages`, puis publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Inverse les stages" && git push
```

La colonne `test` passe maintenant en premier : `unit-test-job` démarre seul et échoue avant toute installation, et `build-app` ne démarre pas du tout (**skipped**). L'ordre des jobs vient de la liste `stages`, pas de leur place dans le fichier, et un stage en échec arrête les suivants. Annulez-le par un commit inverse :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit HEAD && git push
```

🧪 **Laisser échouer un job sans bloquer.** Le pipeline est rouge à cause de `unit-test-job`. Ajoutez à ce job la clé `allow_failure: true`, au même niveau que `stage` et `script`, puis publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Laisse échouer unit-test-job" && git push
```

Le job reste en échec, mais il s'affiche en orange avec un point d'exclamation, et le pipeline n'est plus rouge : son badge affiche **Warning**, en orange.

![Le pipeline avec allow_failure : build-app en vert, unit-test-job en orange avec un point d'exclamation](assets/03-1-allow-failure.webp)

Une merge request ne verrait plus rien de bloquant : `allow_failure` sert à un contrôle qui prévient sans arrêter, jamais aux tests qui doivent bloquer la fusion. Annulez ce commit :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit HEAD && git push
```

📖 [GitLab : `allow_failure`](https://docs.gitlab.com/ci/yaml/#allow_failure)

🧪 **Ranger `image` sous `default:`.** Dans `.gitlab-ci.yml`, remplacez la ligne `image: python:3.13-slim` par une section `default:` qui la contient, indentée de deux espaces. Publiez, puis comparez le nouveau pipeline au précédent :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Range image sous default" && git push
```

Rien ne change : mêmes deux jobs, même échec de `unit-test-job`, même ligne `Using docker image … for python:3.13-slim` dans chaque log. Une clé posée sous `default:` vaut pour tous les jobs qui ne la redéfinissent pas ; GitLab y range aussi `cache`, `before_script` ou `tags`, ce qui garde le haut du fichier lisible quand ces clés s'accumulent. Gardez la forme que vous préférez pour la suite.

## 03.2 - Partager .venv par un cache

<!-- goal: configure, observe -->

Le **cache** de GitLab garde des fichiers d'un job pour les rendre aux jobs suivants : à la fin de chaque job, le runner archive les chemins listés ; au début de chaque job qui déclare ce cache, il restaure la dernière archive.

```mermaid
flowchart LR
  A["build-app<br/>crée .venv/"] -- "Saving cache" --> C[("cache<br/>default-protected")]
  C -- "Restoring cache" --> B["unit-test-job<br/>trouve .venv/"]
```

🚧 **À écrire** : ajoutez à `.gitlab-ci.yml` un cache pour tous les jobs, qui garde le dossier `.venv/`.

📖 [GitLab : Caching in GitLab CI/CD](https://docs.gitlab.com/ci/caching/) · [`cache:paths`](https://docs.gitlab.com/ci/yaml/#cachepaths)

```hint
Deux niveaux : `cache:` puis, indenté, `paths:` suivi de `  - .venv/`. En haut du fichier, sous la ligne `image` ; ou, si vous avez rangé `image` sous `default:`, sous `default:` à côté d'elle, deux espaces plus à droite.
```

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

Avec `default:`, `image` et `cache` se rangent dessous, deux espaces plus à droite ; le reste ne change pas.
````

Publiez le fichier avec son cache : le `git push` lance un nouveau pipeline.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Partage .venv par un cache" && git push
```

🧪 Le pipeline passe au vert. Lisez la fin du log de `build-app` (`Saving cache…`, `Created cache`), puis le début de celui de `unit-test-job` (`Restoring cache…`, `Successfully extracted cache`). Au début de `build-app`, `Failed to extract cache` est normal ce coup-ci : il n'y avait encore rien à restaurer. Le nom du cache, `default-protected`, vient de sa **clé** : sans clé, `default`, plus `-protected` sur une branche protégée. 📖 [Cache key names](https://docs.gitlab.com/ci/caching/#cache-key-names)

> ⚖️ **Sur une instance GitLab à vous**, le cache est gardé par le runner. Si `unit-test-job` affiche `WARNING: Cache file does not exist`, vos jobs ne partagent pas le même emplacement de cache : plusieurs runners ont besoin d'un cache partagé, par exemple S3. 📖 [Where the caches are stored](https://docs.gitlab.com/ci/caching/#where-the-caches-are-stored)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
JETON=~/byte-layers/git/ci-python/.jeton-gitlab; case "$H" in https://*) [ -s "$JETON" ] || JETON="" ;; *) JETON="" ;; esac
curl() { if [ -n "$JETON" ]; then command curl -H @- "$@" <<EOF
PRIVATE-TOKEN: $(cat "$JETON")
EOF
else command curl "$@"; fi; }
case "$(curl -s -o /dev/null -w '%{http_code}' "$A")" in
  429) if [ -n "$JETON" ]; then echo "GitLab limite les lectures de votre compte : attendez une minute, puis relancez la vérification."; else echo "GitLab limite les lectures sans token : 60 par heure pour une même connexion internet. Votre travail n'est pas en cause. Attendez, ou créez un token (« Plusieurs sur la même connexion ? », étape 01)."; fi; exit 1 ;;
  401) echo "GitLab refuse le token de ~/byte-layers/git/ci-python/.jeton-gitlab : il a expiré ou il est mal copié. Recréez-le, ou supprimez ce fichier."; exit 1 ;;
  403) echo "Le token de ~/byte-layers/git/ci-python/.jeton-gitlab n'a pas la portée read_api : recréez-le avec cette seule portée, ou supprimez ce fichier."; exit 1 ;;
esac
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop."; exit 1; }
echo "$Y" | grep -A3 -E '^ *cache:' | grep -q '\.venv/' || { echo "Le fichier n'a pas de cache sur .venv/ : cache, puis paths (en haut du fichier, ou sous default:)."; exit 1; }
echo "$Y" | sed -n '/^unit-test-job:/,/^$/p' | grep -q 'pip install' && { echo "unit-test-job réinstalle les dépendances : c'est le cache qui doit lui apporter .venv/."; exit 1; }
echo "$Y" | grep -q 'allow_failure' && { echo "unit-test-job a encore allow_failure : annulez le commit « Laisse échouer unit-test-job » (git revert)."; exit 1; }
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

🧪 **Déclarer le cache sur un seul job.** Déplacez la section `cache:` dans `build-app`, au même niveau que `stage` et `script`, et retirez-la du haut du fichier (ou de `default:`). Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Cache sur build-app seulement" && git push
```

`build-app` archive toujours `.venv/` (`Saving cache…`), mais le log de `unit-test-job` n'a plus de ligne `Restoring cache…`, et le job échoue de nouveau : `.venv/bin/pytest: No such file or directory`, code 127.

Un job ne restaure que le cache qu'il déclare : le job qui écrit et celui qui lit doivent porter le même cache, d'où sa place sous `default:` ou en haut du fichier.

Remettez le cache à sa place et republiez, pour repartir d'un pipeline vert :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Cache pour tous les jobs" && git push
```

> ⚖️ Le découpage a un coût : deux conteneurs au lieu d'un, plus l'archivage du cache. Sur trois tests, le pipeline est plus lent qu'à l'étape 02 ; il paie quand l'installation est longue et les jobs nombreux. GitLab ne garantit pas non plus qu'un cache soit restauré : un job qui en dépend peut échouer sans lui. Ce cache sans clé est enfin naïf : il sert le même `.venv/` quelles que soient les dépendances. Le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) lui donne une clé, le compare à un **artefact** et montre comment ne pas en dépendre.

## 03.3 - Voir le pipeline dans la merge request

<!-- goal: observe -->

Le pipeline de `develop` est vert : il reste à porter ce travail sur `main`. La merge request montre ce pipeline à qui la relit, et ferme l'issue des tests.

Fusionnez `develop` dans `main` par une merge request, comme au lab précédent : source `develop`, cible `main`, titre `Tester automatiquement à chaque push`, description `Closes #2` (ou le numéro de votre issue). Puis **Create merge request**. La case **Delete source branch** n'apparaît pas : `develop` est protégée, GitLab ne la supprime pas à la fusion, et elle sert encore aux labs suivants.

🧪 La page de la merge request affiche maintenant un encadré de pipeline : celui du dernier commit de `develop`, avec son statut.

![L'encadré de pipeline de la merge request : Pipeline passed, sur develop](assets/03-3-mr-pipeline.webp)

Cliquez sur **Merge**, puis ouvrez **Build > Pipelines** : la fusion a lancé un pipeline sur `main`.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Si le dernier pipeline de develop avait été rouge, qu'aurait vu le relecteur avant de fusionner ?"
    answers:
      - "Rien : la merge request n'affiche que les fichiers modifiés"
      - "L'encadré de pipeline en rouge, failed, dans la merge request"
      - "Un pipeline sur main"
    correct: 2
    explanation: "La merge request montre le statut du pipeline de sa branche source : le relecteur sait avant de fusionner si les tests passent. Un réglage du projet peut même interdire la fusion tant qu'il n'est pas vert."
```

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
JETON=~/byte-layers/git/ci-python/.jeton-gitlab; case "$H" in https://*) [ -s "$JETON" ] || JETON="" ;; *) JETON="" ;; esac
curl() { if [ -n "$JETON" ]; then command curl -H @- "$@" <<EOF
PRIVATE-TOKEN: $(cat "$JETON")
EOF
else command curl "$@"; fi; }
case "$(curl -s -o /dev/null -w '%{http_code}' "$A")" in
  429) if [ -n "$JETON" ]; then echo "GitLab limite les lectures de votre compte : attendez une minute, puis relancez la vérification."; else echo "GitLab limite les lectures sans token : 60 par heure pour une même connexion internet. Votre travail n'est pas en cause. Attendez, ou créez un token (« Plusieurs sur la même connexion ? », étape 01)."; fi; exit 1 ;;
  401) echo "GitLab refuse le token de ~/byte-layers/git/ci-python/.jeton-gitlab : il a expiré ou il est mal copié. Recréez-le, ou supprimez ce fichier."; exit 1 ;;
  403) echo "Le token de ~/byte-layers/git/ci-python/.jeton-gitlab n'a pas la portée read_api : recréez-le avec cette seule portée, ou supprimez ce fichier."; exit 1 ;;
esac
curl -fsS "$A/repository/files/.gitlab-ci.yml?ref=main" >/dev/null 2>&1 || { echo "main n'a pas encore le .gitlab-ci.yml : la merge request est-elle fusionnée ?"; exit 1; }
curl -fsS "$A/issues?state=closed&in=title&search=push" 2>/dev/null | grep -q '"iid"' || { echo "L'issue « Tester automatiquement à chaque push » est encore ouverte : la description contenait-elle Closes suivi de son numéro ?"; exit 1; }
S=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "main a son pipeline vert, et l'issue des tests est fermée." ;;
  failed) echo "Le pipeline de main a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le pipeline de main est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

Si vous avez créé un token, gardez-le pour le lab suivant, qui s'en sert de la même façon. Si vous vous arrêtez là, supprimez-le : effacez le fichier, puis, dans **Edit profile > Access > Personal access tokens**, ouvrez le menu **⋮** en face de `byte-layers`, choisissez **Revoke** et confirmez.

```exec
label: "Je m'arrête là : supprimer le token"
rm -f ~/byte-layers/git/ci-python/.jeton-gitlab
```

## Récapitulatif

- `.gitlab-ci.yml`, à la racine, décrit le pipeline : des **jobs** rangés dans des **stages**, lancés à chaque push.
- Un job dit son `stage`, son `image` et son `script` ; la première commande qui échoue fait échouer le job, puis le pipeline.
- Chaque job part d'un conteneur neuf : ce qu'un job crée disparaît, sauf ce qu'on transmet, ici par un **cache**.
- La merge request affiche le pipeline avant le bouton **Merge**.

Le lab [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag) repart de ce pipeline.
