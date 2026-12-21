---
title: "05 - Installer exactement ce qui a été vérifié"
description: "Remplacer l'installation depuis requirements.txt par un fichier de hashes installé avec --require-hashes, en reprendre la clé du cache, épingler les images par digest, et lire pourquoi un outil de sécurité est lui-même une dépendance."
---

Les scanners ont lu des **noms** et des **versions**. Rien ne garantit encore que le paquet téléchargé par `build-app` est celui qu'ils ont jugé, ni que l'image `python:3.13-slim` d'aujourd'hui est celle d'hier : un nom et une étiquette peuvent pointer ailleurs du jour au lendemain. 05.1 et 05.2 sont des **objectifs** ; 05.3 est un **support**.

## 05.1 - Un fichier de hashes

<!-- goal: secure, configure -->

Un **fichier de hashes** liste chaque paquet, y compris les dépendances des dépendances, à une version exacte, suivi de l'empreinte SHA-256 de chaque fichier publié pour cette version. Avec **`--require-hashes`**, pip refuse d'installer un fichier dont l'empreinte ne figure pas dans la liste, et refuse toute ligne sans version exacte. `--only-binary=:all:` interdit en plus les paquets sources, qui exécutent du code à l'installation.

Ce fichier se fabrique avec `pip-compile --generate-hashes`, de l'outil pip-tools, à partir de `requirements.txt`. Le cours le fournit déjà calculé pour votre `requirements.txt` : récupérez-le et lisez-en le début.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && curl -fsSL https://raw.githubusercontent.com/byte-layers/courses-git/main/gitlab-ci-python-security/kit/requirements.lock -o requirements.lock && grep -c '^[a-z]' requirements.lock && sed -n '1,20p' requirements.lock
```

`grep -c '^[a-z]'` compte les lignes qui commencent par un nom de paquet : 11 paquets, pour deux lignes dans `requirements.txt`. Les commentaires `# via` disent quelle ligne a tiré chaque paquet.

🚧 **À écrire** : dans `.gitlab-ci.yml`, faites installer `build-app` depuis ce fichier, et calculez la clé du cache sur lui plutôt que sur `requirements.txt`.

```yaml
.python-job:
  # … before_script inchangé
  cache:
    key:
      files:
        # TODO : la clé suit requirements.lock

build-app:
  # … extends, stage et cache inchangés
  script:
    - python -m venv .venv
    # TODO : pip install depuis requirements.lock avec -r,
    #        --require-hashes et --only-binary=:all:
```

Mettez cette ligne de `script` entre guillemets doubles : elle contient `:all: -r`, et YAML lit un deux-points suivi d'une espace comme le début d'une clé ; sans guillemets, GitLab refuse le fichier avec `script config should be a string`.

La règle de `unit-test-job`, dans `.gitlab/ci/test.yml`, lance les tests quand `requirements*.txt` change : élargissez le motif à `requirements*`, pour qu'un changement de `requirements.lock` les lance aussi.

📖 [pip : hash-checking mode](https://pip.pypa.io/en/stable/topics/secure-installs/#hash-checking-mode) · [pip-tools : `--generate-hashes`](https://pip-tools.readthedocs.io/en/stable/cli/pip-compile/)

```hint
Dans `.python-job`, la ligne `- requirements.lock` sous `files:`. Dans `build-app`, `- ".venv/bin/pip install --require-hashes --only-binary=:all: -r requirements.lock"`, entre guillemets. Dans `.gitlab/ci/test.yml`, `- "requirements*"`.
```

````solution
`.gitlab-ci.yml` :

```yaml
.python-job:
  before_script:
    - python --version
  cache:
    key:
      files:
        - requirements.lock
    paths:
      - .venv/

build-app:
  extends: .python-job
  stage: build
  cache:
    policy: pull-push
  script:
    - python -m venv .venv
    - ".venv/bin/pip install --require-hashes --only-binary=:all: -r requirements.lock"
```

`.gitlab/ci/test.yml` :

```yaml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```
````

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add requirements.lock && git commit -am "Installation vérifiée par hashes" && git push
```

Le journal de `build-app` montre chaque paquet téléchargé, puis installé ; une empreinte qui ne correspond pas arrêterait le job avec `THESE PACKAGES DO NOT MATCH THE HASHES`.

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
curl -fsS "$A/repository/files/requirements.lock/raw?ref=feat%2Fsecurity" 2>/dev/null | grep -q -- '--hash=sha256:' || { echo "requirements.lock, avec ses lignes --hash, n'est pas sur feat/security."; exit 1; }
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null)
echo "$Y" | grep -q -- '--require-hashes' || { echo "build-app doit installer avec --require-hashes."; exit 1; }
echo "$Y" | grep -q -- '-r requirements.lock' || { echo "build-app doit installer depuis requirements.lock."; exit 1; }
echo "$Y" | grep -A3 'files:' | grep -q 'requirements.lock' || { echo "La clé du cache doit suivre requirements.lock."; exit 1; }
curl -fsS "$A/repository/files/.gitlab%2Fci%2Ftest.yml/raw?ref=feat%2Fsecurity" 2>/dev/null | grep -q '"requirements\*"' || { echo "Dans .gitlab/ci/test.yml, le motif de rules:changes doit devenir \"requirements*\"."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n')
echo "$J" | grep '"name":"build-app"' | grep -q '"status":"success"' || { echo "build-app n'est pas vert dans le dernier pipeline : attendez sa fin, ou lisez son journal."; exit 1; }
echo "$J" | grep '"name":"unit-test-job"' | grep -q '"status":"success"' || { echo "unit-test-job n'a pas tourné ou n'est pas vert : la règle de .gitlab/ci/test.yml couvre-t-elle requirements.lock ?"; exit 1; }
echo "build-app installe exactement ce que le fichier de hashes décrit."
```

## 05.2 - Des images épinglées par digest

<!-- goal: secure -->

Une étiquette comme `python:3.13-slim` est un nom que l'éditeur déplace à chaque nouvelle image. Le **digest**, `sha256:…`, est l'empreinte d'une image précise : il ne bouge jamais. `image@sha256:…` garde l'étiquette pour le lecteur et fait télécharger l'image exacte.

Remplacez l'image du `default` et celle de `trivy-fs` par leur version épinglée :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && sed -i.bak -e 's#image: python:3.13-slim$#image: python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7#' -e 's#name: aquasec/trivy:0.77.0$#name: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36#' .gitlab-ci.yml && rm .gitlab-ci.yml.bak && grep -n '@sha256' .gitlab-ci.yml && git commit -am "Images épinglées par digest" && git push
```

Les deux `-e` sont deux remplacements dans la même passe ; `$` ancre chaque motif en fin de ligne, pour qu'un second passage ne rajoute pas un digest. Le digest d'une image se lit avec `docker buildx imagetools inspect python:3.13-slim`, ou sur sa page du registre.

L'épinglage a un prix : l'image ne reçoit plus les correctifs de sécurité publiés sous la même étiquette. Un outil comme Renovate ou Dependabot ouvre une merge request quand un nouveau digest sort : on garde la maîtrise, sans rester figé.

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null)
echo "$Y" | grep -q 'python:3.13-slim@sha256:' || { echo "L'image du default n'est pas épinglée par digest."; exit 1; }
echo "$Y" | grep -q 'aquasec/trivy:0.77.0@sha256:' || { echo "L'image de trivy-fs n'est pas épinglée par digest."; exit 1; }
echo "Les images sont épinglées."
```

## 05.3 - L'outil de sécurité est une dépendance

Les scanners tournent dans des images que vous n'avez pas construites, avec les droits du job. Le 19 mars 2026, des attaquants ont compromis la publication de Trivy : les étiquettes de ses actions GitHub ont été déplacées vers du code malveillant, et une version 0.69.4 de l'outil a été publiée, binaire et images Docker comprises, étiquette `latest` incluse. Ce code récoltait les secrets accessibles au pipeline et les envoyait aux attaquants. Les pipelines qui suivaient une étiquette mobile l'ont exécuté pendant les heures d'exposition ; d'après l'avis, ceux qui référençaient l'image par digest, ou l'action par un commit sûr, n'ont pas été touchés.

📖 [Avis de sécurité de Trivy](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) · [Analyse de Microsoft](https://www.microsoft.com/en-us/security/blog/2026/03/24/detecting-investigating-defending-against-trivy-supply-chain-compromise/)

La même règle vaut pour les autres images de ce lab : `osv-scanner`, `semgrep` et `gitleaks` restent sur une étiquette de version pour que le fichier se lise ; un projet réel les épingle aussi. Deux contrôles complètent ce lab sans y entrer : l'analyse des images construites (`trivy image`), et les outils qui jugent le comportement d'un paquet à sa publication, comme Socket, avant même qu'une faille ait un identifiant.

```acknowledge
J'ai lu pourquoi les outils de sécurité s'épinglent aussi
```
