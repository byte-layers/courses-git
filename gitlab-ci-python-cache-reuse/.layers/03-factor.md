---
title: "03 - Factoriser le fichier"
description: "Ranger ce que build-app et unit-test-job répètent dans un job caché repris par extends, vérifier dans Full configuration que rien n'a changé, réutiliser une seule clé d'un job avec !reference, comparer avec les ancres YAML, puis sortir le job de tests dans un fichier inclus avec include:local."
---

`build-app` et `unit-test-job` répètent leur clé de cache, et le fichier va encore grossir. GitLab offre plusieurs façons de ne pas se répéter, de la plus courante à la plus large. 03.1 est un **objectif moins guidé** ; 03.2 et 03.3 sont des **objectifs**.

## 03.1 - Un job caché et extends

<!-- goal: configure, observe -->

Cette section est **moins guidée** : un objectif, la documentation, et une vérification.

Un job dont le nom commence par un point, comme `.python-job`, est un **job caché** : GitLab ne le lance jamais, il sert de modèle. **`extends`** fait hériter un job de ce modèle : GitLab fusionne les deux, clé par clé, et ce que le job déclare lui-même l'emporte. La fusion descend dans les sous-clés : un job qui hérite d'un `cache` complet et déclare seulement `cache: policy: pull` garde la clé et le chemin du modèle.

**Objectif** : dans `.gitlab-ci.yml`, créer un job caché `.python-job` qui porte la clé et le chemin du cache, faire hériter `build-app` et `unit-test-job` de ce modèle, et ne garder dans chacun que sa `policy`. Ajoutez au modèle un `before_script` d'une ligne, `python --version`, qui affichera la version de Python au début de chaque job qui en hérite.

Publiez avec `git commit -am "Factorise avec extends"` et `git push`. Puis ouvrez **Build > Pipeline editor**, choisissez la branche `feat/cache`, et l'onglet **Full configuration** : il montre le fichier tel que GitLab le lit, après la fusion des `extends`. `build-app` et `unit-test-job` doivent y avoir le même cache qu'avant, plus le `before_script`, et le pipeline les mêmes jobs.

📖 [GitLab : `extends`](https://docs.gitlab.com/ci/yaml/#extends) · [Hide a job](https://docs.gitlab.com/ci/jobs/#hide-a-job) · [View full configuration](https://docs.gitlab.com/ci/pipeline_editor/#view-full-configuration)

```hint
`.python-job:` avec `before_script:` (une ligne `- python --version`) et le bloc `cache:` complet sans `policy`. Dans chaque job : `extends: .python-job`, puis `cache:` avec seulement `policy: pull-push` ou `policy: pull`.
```

````solution
`.gitlab-ci.yml`, le modèle et `build-app` :

```yaml
.python-job:
  before_script:
    - python --version
  cache:
    key:
      files:
        - requirements.txt
    paths:
      - .venv/

build-app:
  extends: .python-job
  stage: build
  cache:
    policy: pull-push
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt
```

Dans `unit-test-job`, la même chose : `extends: .python-job`, et un `cache` réduit à `policy: pull`.
````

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/cache."; exit 1; }
echo "$Y" | grep -q '^\.python-job:' || { echo "Le job caché .python-job manque."; exit 1; }
[ "$(echo "$Y" | grep -c 'extends: \.python-job')" -ge 2 ] || { echo "build-app et unit-test-job doivent tous deux hériter de .python-job, avec extends."; exit 1; }
[ "$(echo "$Y" | grep -cE '^ *- requirements\.txt$')" -le 1 ] || { echo "La clé du cache est encore répétée : elle ne doit plus être que dans .python-job."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Fcache" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
S=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{[^}]*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Le modèle .python-job est en place, et le pipeline est vert." ;;
  failed) echo "Le dernier pipeline a échoué : comparez Full configuration avec le fichier d'avant."; exit 1 ;;
  *) echo "Le dernier pipeline est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 03.2 - !reference, et les ancres YAML

<!-- goal: configure -->

`extends` reprend tout un modèle. Pour n'en reprendre **qu'une clé**, GitLab propose la balise **`!reference`** : `!reference [<job>, <clé>]` est remplacé par la valeur de cette clé dans ce job. Dans une liste, il peut se combiner avec d'autres lignes.

🚧 **À écrire** : dans `.gitlab-ci.yml`, donnez à `fake-scan` un `before_script` qui reprend celui de `.python-job`, puis ajoute sa propre ligne.

```yaml
fake-scan:
  stage: scan
  needs: [build-app]
  before_script:
    # TODO : le before_script de .python-job, avec !reference
    - echo "Analyse du dépôt"
  script:
    - echo "scan ok"
```

`fake-scan` n'hérite pas du cache de `.python-job` : il n'en a pas besoin. C'est la différence avec `extends`.

📖 [GitLab : `!reference` tags](https://docs.gitlab.com/ci/yaml/yaml_optimization/#reference-tags)

```hint
`- !reference [.python-job, before_script]`, en première ligne de la liste.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Reprend le before_script du modèle" && git push
```

Le log de `fake-scan` commence par `$ python --version`, puis `$ echo "Analyse du dépôt"`.

> ⚖️ Le YAML a son propre mécanisme de réutilisation, les **ancres** : `.defaults: &defaults` nomme un bloc, et `<<: *defaults` le recopie ailleurs. Elles marchent dans GitLab, mais seulement à l'intérieur d'un même fichier, et leur fusion ne descend pas dans les sous-clés : un job qui redéclare `cache` remplace tout le `cache` de l'ancre. `extends` fusionne en profondeur et traverse les fichiers inclus : c'est lui qu'on préfère. 📖 [YAML anchors](https://docs.gitlab.com/ci/yaml/yaml_optimization/#anchors)

````solution
`.gitlab-ci.yml`, le job `fake-scan` :

```yaml
fake-scan:
  stage: scan
  needs: [build-app]
  before_script:
    - !reference [.python-job, before_script]
    - echo "Analyse du dépôt"
  script:
    - echo "scan ok"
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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/cache."; exit 1; }
echo "$Y" | grep -q '!reference \[\.python-job, *before_script\]' || { echo "fake-scan ne reprend pas le before_script de .python-job avec !reference."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Fcache" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
S=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{[^}]*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "fake-scan reprend le before_script du modèle." ;;
  failed) echo "Le dernier pipeline a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le dernier pipeline est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 03.3 - Découper le fichier avec include

<!-- goal: configure, observe -->

Un `.gitlab-ci.yml` de plusieurs centaines de lignes se lit mal. **`include`** assemble le pipeline à partir de plusieurs fichiers ; GitLab les fusionne avant tout le reste, si bien qu'un job inclus peut hériter d'un modèle du fichier principal par `extends`.

🚧 **À écrire** : déplacez le job `unit-test-job` tel quel dans un nouveau fichier `.gitlab/ci/test.yml`, retirez-le de `.gitlab-ci.yml`, et faites inclure le nouveau fichier.

```yaml
# TODO : en haut de .gitlab-ci.yml, sous default, inclure le fichier
#        .gitlab/ci/test.yml du même dépôt, avec include et local
```

📖 [GitLab : `include:local`](https://docs.gitlab.com/ci/yaml/#includelocal)

```hint
`include:` puis `  - local: .gitlab/ci/test.yml`. Créez le dossier avec `mkdir -p .gitlab/ci`, et ajoutez le nouveau fichier à Git avec `git add`.
```

Publiez les deux fichiers :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add .gitlab/ci/test.yml .gitlab-ci.yml && git commit -m "Sort les tests dans un fichier inclus" && git push
```

Le pipeline a les mêmes jobs qu'avant. Dans **Build > Pipeline editor**, l'onglet **Full configuration** montre `unit-test-job` à sa place, fusionné avec `.python-job`.

`include` va plus loin que le dépôt lui-même :

| Forme | Ce qu'elle inclut |
|---|---|
| `local: .gitlab/ci/test.yml` | un fichier du même dépôt |
| `project: mon-groupe/ci-templates` avec `file` et `ref` | un fichier d'un autre projet, partagé par une équipe |
| `template: Jobs/SAST.gitlab-ci.yml` | un modèle fourni par GitLab |
| `component: gitlab.com/components/sast/sast@3.0.0` avec `inputs` | un **composant CI/CD**, publié et versionné dans un catalogue |

Les **composants** sont la forme que GitLab pousse aujourd'hui : une équipe plateforme publie des briques de pipeline versionnées, et chaque projet les inclut avec ses paramètres, les `inputs`, plutôt que de copier du YAML d'un dépôt à l'autre. Comme pour une image, on épingle une version précise plutôt que `~latest`. Le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) revient sur cet épinglage.

📖 [GitLab : `include`](https://docs.gitlab.com/ci/yaml/includes/) · [CI/CD components](https://docs.gitlab.com/ci/components/) · [CI/CD Catalog](https://gitlab.com/explore/catalog)

````solution
`.gitlab-ci.yml`, en haut, sous `default` :

```yaml
include:
  - local: .gitlab/ci/test.yml
```

`.gitlab/ci/test.yml` :

```yaml
unit-test-job:
  extends: .python-job
  stage: test
  needs: [build-app]
  cache:
    policy: pull
  script:
    - .venv/bin/pytest --junitxml=report.xml
  artifacts:
    when: always
    reports:
      junit: report.xml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/cache."; exit 1; }
echo "$Y" | grep -q 'local: .*\.gitlab/ci/test.yml' || { echo ".gitlab-ci.yml n'inclut pas .gitlab/ci/test.yml."; exit 1; }
echo "$Y" | grep -q '^unit-test-job:' && { echo "unit-test-job est encore dans .gitlab-ci.yml : il ne doit plus être que dans le fichier inclus."; exit 1; }
curl -fsS "$A/repository/files/.gitlab%2Fci%2Ftest.yml/raw?ref=feat%2Fcache" 2>/dev/null | grep -q '^unit-test-job:' || { echo ".gitlab/ci/test.yml n'est pas sur feat/cache, ou n'a pas unit-test-job."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Fcache" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
ID=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | grep -q '"name":"unit-test-job"' || { echo "Le dernier pipeline n'a pas unit-test-job : l'include est-il bien lu ? Voyez Full configuration."; exit 1; }
echo "unit-test-job vient du fichier inclus, et tourne toujours."
```
