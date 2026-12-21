---
title: "03 - Démarrer plus tôt, annuler ce qui est dépassé"
description: "Prédire puis mesurer la durée d'un pipeline avant et après needs, annuler les pipelines dépassés avec interruptible et regarder ce qui a été coupé, puis fusionner jusqu'à main et y lancer le déploiement manuel."
---

Les bons jobs entrent maintenant dans le pipeline. Reste le temps qu'ils prennent : des jobs attendent sans raison, et des pipelines continuent alors qu'un push plus récent les a rendus inutiles.

## 03.1 - Démarrer les jobs en parallèle avec needs

<!-- goal: configure, measure -->

Par défaut, un stage attend que **tous** les jobs du stage précédent soient finis. Pour voir ce que cela coûte sur un petit projet, on ajoute deux attentes artificielles de 20 secondes. Dans `.gitlab-ci.yml` :

1. ajoutez `scan` entre `test` et `deploy` dans la liste `stages` ;
2. ajoutez `- sleep 20` en première ligne du `script` de `unit-test-job` ;
3. ajoutez ce faux job d'analyse :

```yaml
fake-scan:
  stage: scan
  script:
    - sleep 20
    - echo "scan ok"
```

Publiez, attendez la fin du pipeline et notez sa durée, affichée dans **Build > Pipelines** :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Ajoute un faux scan" && git push
```

`unit-test-job` attend `build-app`, puis `fake-scan` attend `unit-test-job` : les deux attentes s'additionnent. Pourtant le scan n'a pas besoin du résultat des tests.

Le mot-clé **`needs`** remplace l'attente du stage par des dépendances écrites : un job démarre dès que les jobs qu'il cite ont réussi. Les jobs et leurs dépendances forment alors un graphe, le **DAG**.

```quiz
title: "Avant d'écrire"
questions:
  - prompt: "unit-test-job et fake-scan ne dépendront plus que de build-app. Que devient la durée du pipeline ?"
    answers:
      - "Elle ne change pas : les stages gardent leur ordre"
      - "Elle baisse d'environ 20 secondes"
      - "Elle baisse d'environ 40 secondes"
    correct: 2
    explanation: "Publiez et mesurez : les deux attentes de 20 secondes ont lieu en même temps, il en reste une."
```

🚧 **À écrire** : dans `unit-test-job` et dans `fake-scan`, une dépendance à `build-app`, avec `needs`.

📖 [GitLab : `needs`](https://docs.gitlab.com/ci/yaml/#needs)

```hint
`needs` reçoit une liste de noms de jobs, entre crochets. La même ligne va dans les deux jobs, au même niveau que `stage`.
```

````solution
`.gitlab-ci.yml`, les deux jobs :

```yaml
unit-test-job:
  stage: test
  needs: [build-app]
  script:
    - sleep 20
    - .venv/bin/pytest
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
        - ".gitlab-ci.yml"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

fake-scan:
  stage: scan
  needs: [build-app]
  script:
    - sleep 20
    - echo "scan ok"
```
````

Publiez, et attendez la fin du pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Tests et scan en parallèle" && git push
```

🧪 Comparez les deux durées. Lors de notre essai sur gitlab.com, le pipeline est passé de 91 à 63 secondes ; les vôtres varieront avec la charge des runners. Dans la vue du pipeline, choisissez **Group jobs by > Job dependencies** et activez **Show dependencies** : `unit-test-job` et `fake-scan` partent tous deux de `build-app`.

```mermaid
flowchart LR
  subgraph S["Par stages : les attentes s'additionnent"]
    direction LR
    A1["build-app"] --> B1["unit-test-job<br/>20 s"] --> C1["fake-scan<br/>20 s"]
  end
  subgraph N["Avec needs : elles ont lieu en même temps"]
    direction LR
    A2["build-app"] --> B2["unit-test-job<br/>20 s"]
    A2 --> C2["fake-scan<br/>20 s"]
  end
```

Les stages gardent un rôle : ils rangent les jobs à l'affichage, et ils ordonnent ceux qui n'ont pas de `needs`. `deploy:prod`, sans `needs`, attend toujours la fin des stages précédents.

> ⚖️ `needs` et `rules` se combinent avec une précaution : si un job cité dans `needs` n'entre pas dans le pipeline, à cause de ses `rules`, GitLab refuse de créer le pipeline. Ici, `build-app` y est toujours. Sinon, on écrit la dépendance avec `optional: true`. 📖 [`needs:optional`](https://docs.gitlab.com/ci/yaml/#needsoptional)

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
job() { echo "$Y" | tr -d "\"'" | awk -v k="$1:" '/^[^ #]/{f=(index($0,k)==1)} f'; }
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q '^fake-scan:' || { echo "Le job fake-scan manque."; exit 1; }
for K in unit-test-job fake-scan; do
  job $K | grep -A2 'needs:' | grep -q 'build-app' || { echo "$K doit dépendre de build-app, avec needs."; exit 1; }
done
job fake-scan | grep -A3 'needs:' | grep -q 'unit-test-job' && { echo "fake-scan attend encore unit-test-job : il n'a besoin que de build-app."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
S=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{[^}]*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Tests et scan démarrent ensemble, dès que build-app a fini." ;;
  failed) echo "Le dernier pipeline a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le dernier pipeline est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 03.2 - Annuler les pipelines dépassés avec interruptible

<!-- goal: review, configure, observe -->

Quand vous poussez deux commits coup sur coup, le pipeline du premier ne sert plus à rien. GitLab sait l'annuler, si le réglage **Auto-cancel redundant pipelines** est actif (**Settings > CI/CD**, section **General pipelines** ; il l'est par défaut) et si les jobs déjà démarrés sont déclarés **interruptibles**.

Voici une proposition qui le fait en une ligne pour tous les jobs. Une section `default:` donne une valeur à chaque job qui ne dit rien :

```yaml
default:
  image: python:3.13-slim
  interruptible: true
```

Votre fichier a déjà une section `default:` ? Ajoutez-y la ligne `interruptible: true`. Sinon, mettez ces trois lignes à la place de la ligne `image` du haut du fichier.

Pour mettre la proposition à l'épreuve, ajoutez un déploiement d'essai. Avec `needs: []`, il n'attend aucun autre job et démarre tout de suite :

```yaml
deploy:staging:
  stage: deploy
  needs: []
  script:
    - echo "1/2 - nouvelle version copiée"
    - sleep 60
    - echo "2/2 - service redémarré"
```

Publiez les deux changements, ce qui lance un premier pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Pipelines interruptibles, déploiement essai" && git push
```

Ouvrez le pipeline, et attendez que le log de `deploy:staging` affiche `1/2 - nouvelle version copiée`. Poussez alors un second commit, vide, sans attendre la suite :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit --allow-empty -m "Second push" && git push
```

🧪 Le premier pipeline passe à **canceled** : les minutes de runner sont économisées, comme promis. Ouvrez maintenant le log de son job `deploy:staging`.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Dans quel état ce déploiement laisse-t-il le serveur ?"
    answers:
      - "Comme avant : GitLab annule aussi ce que le job a fait"
      - "À jour : le job a fini avant d'être annulé"
      - "Entre deux : la nouvelle version est copiée, le service n'a pas redémarré"
    correct: 3
    explanation: "Le log contient 1/2 et jamais 2/2. GitLab arrête le job là où il en est, il ne défait rien. Un test coupé se relance ; un déploiement coupé laisse un serveur à moitié à jour."
```

Cette fois, c'est à vous de conduire la correction, avec un objectif et la documentation.

🚧 **À corriger**, dans `.gitlab-ci.yml` :

- aucun déploiement, d'essai ou de production, ne peut être coupé ; les autres jobs restent interruptibles ;
- prouvez-le avec deux push rapprochés, comme ci-dessus, et regardez ce que devient le premier pipeline ;
- retirez ensuite `deploy:staging` et publiez.

📖 [GitLab : `interruptible`](https://docs.gitlab.com/ci/yaml/#interruptible) · [`default`](https://docs.gitlab.com/ci/yaml/#default)

```hint
Une clé écrite dans un job l'emporte sur celle de `default`. Deux jobs sont concernés.
```

````solution
`deploy:staging` et `deploy:prod` reçoivent la ligne `interruptible: false`. Après les deux push, le premier pipeline n'est plus annulé du tout : dès qu'un job non interruptible a démarré, GitLab laisse le pipeline finir. C'est le prix de la protection, et la raison de ne pas l'écrire sur tous les jobs.

`.gitlab-ci.yml`, une fois `deploy:staging` retiré :

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH

default:
  image: python:3.13-slim
  interruptible: true

cache:
  paths:
    - .venv/

stages:
  - build
  - test
  - scan
  - deploy

build-app:
  stage: build
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt

unit-test-job:
  stage: test
  needs: [build-app]
  script:
    - sleep 20
    - .venv/bin/pytest
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
        - ".gitlab-ci.yml"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

fake-scan:
  stage: scan
  needs: [build-app]
  script:
    - sleep 20
    - echo "scan ok"

docker-build:
  stage: build
  script:
    - echo "Un Dockerfile existe, l'image se construirait ici."
  rules:
    - exists:
        - Dockerfile

deploy:prod:
  stage: deploy
  interruptible: false
  script:
    - echo "Déploiement (factice) de $CI_COMMIT_SHORT_SHA"
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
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
job() { echo "$Y" | tr -d "\"'" | awk -v k="$1:" '/^[^ #]/{f=(index($0,k)==1)} f'; }
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -qE 'interruptible: *true' || { echo "Aucun job n'est déclaré interruptible."; exit 1; }
safe() { job "$1" | grep -qE 'interruptible: *false' || { ! job "$1" | grep -qE 'interruptible: *true' && ! job default | grep -qE 'interruptible: *true'; }; }
safe deploy:prod || { echo "Un push pourrait encore couper deploy:prod : déclarez-le non interruptible."; exit 1; }
[ -z "$(job deploy:staging)" ] || { echo "deploy:staging est encore dans le fichier : retirez-le une fois l'essai fini."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
case "$IID" in ''|*[!0-9]*) echo "Aucune merge request ouverte depuis feat/rules."; exit 1 ;; esac
CUT=""; KEPT=0
for X in $(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | tr '{' '\n' | sed -nE 's/^"id":([0-9]+),.*"sha":"([0-9a-f]+)".*/\1:\2/p' | head -8); do
  D=$(curl -fsS "$A/pipelines/${X%%:*}/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"deploy:staging"')
  case "$D" in
    *'"status":"canceled"'*) CUT=yes ;;
    *'"status":"success"'*) Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=${X#*:}" 2>/dev/null) && safe deploy:staging && KEPT=$((KEPT + 1)) ;;
  esac
done
[ -n "$CUT" ] || { echo "Aucun deploy:staging annulé dans la merge request : poussez le second commit pendant que ce job tourne."; exit 1; }
[ $KEPT -ge 2 ] || { echo "Il faut deux deploy:staging non interruptibles allés au bout ($KEPT pour l'instant) : corrigez, poussez deux fois de suite, puis attendez la fin."; exit 1; }
echo "Les pipelines dépassés s'annulent, les déploiements vont au bout."
```

> ⚖️ La protection a un prix : dès qu'un job non interruptible a démarré, GitLab n'annule plus le pipeline du tout, tests compris. On la réserve donc aux jobs qui modifient quelque chose hors du pipeline.

## 03.3 - Fusionner jusqu'à main et déployer

<!-- goal: observe -->

Le job `deploy:prod` n'a encore jamais été vu dans un pipeline : sa règle le réserve à `main`.

Fusionnez la merge request de `feat/rules` dans `develop`, une fois son pipeline vert, avec **Merge**. Ouvrez ensuite une merge request de `develop` vers `main`, titre `Pipeline : règles et DAG`, et fusionnez-la de la même façon.

> ℹ️ Le dernier commit de `develop` a deux pipelines, et c'est normal : le premier est parti à la fusion de `feat/rules`, avant que la merge request vers `main` existe.

🧪 La fusion lance un pipeline sur `main` : ouvrez-le dans **Build > Pipelines**. `deploy:prod` y est, avec un bouton ▶.

Attendez la fin des autres jobs et regardez le statut du pipeline : **blocked**, ou **passed** si votre job a `allow_failure: true`. Est-ce ce que demandait la troisième réponse de votre consigne ?

Cliquez enfin sur ▶ : le log affiche le commit déployé.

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
job() { echo "$Y" | tr -d "\"'" | awk -v k="$1:" '/^[^ #]/{f=(index($0,k)==1)} f'; }
M=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=main" 2>/dev/null)
echo "$M" | grep -q 'needs:' || { echo "main n'a pas encore le pipeline de ce lab : les deux merge requests sont-elles fusionnées ?"; exit 1; }
ID=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"unit-test-job"' || { echo "Le pipeline de main doit lancer unit-test-job : sa seconde règle vise la branche par défaut."; exit 1; }
D=$(echo "$J" | tr '{' '\n' | grep '"name":"deploy:prod"')
[ -n "$D" ] || { echo "Le dernier pipeline de main n'a pas deploy:prod : vérifiez sa règle."; exit 1; }
case "$D" in *'"status":"success"'*) echo "Déployé depuis main, d'un clic." ;; *) echo "deploy:prod attend encore : lancez-le avec son bouton, puis attendez sa fin."; exit 1 ;; esac
```

Les fusions ont eu lieu sur GitLab. Ramenez `main` et `develop` dans votre clone :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull && git switch develop && git pull
```

Si vous avez créé un token, gardez-le pour le lab suivant, qui s'en sert de la même façon. Si vous vous arrêtez là, supprimez-le : effacez le fichier, puis, dans **Edit profile > Access > Personal access tokens**, ouvrez le menu **⋮** en face de `byte-layers`, choisissez **Revoke** et confirmez.

```exec
label: "Je m'arrête là : supprimer le token"
rm -f ~/byte-layers/git/ci-python/.jeton-gitlab
```

## Récapitulatif

Quatre réglages décident quand un pipeline et ses jobs tournent. Chacun peut être faux sans qu'aucun message ne le dise :

| Réglage | Ce qu'il décide | L'erreur silencieuse à chercher |
|---|---|---|
| `workflow:rules` | si le pipeline existe | une règle générale placée avant l'exception |
| `rules` dans un job | si le job entre dans le pipeline | un fichier oublié dans `changes` ; un `when: manual` bloquant que personne n'a demandé |
| `needs` | quand le job démarre | une attente inutile entre deux stages |
| `interruptible` | si un push peut couper le job | un déploiement qui hérite du `true` de `default` |

Que la configuration vienne d'un collègue, d'un assistant ou de vous, la question est la même : que verrait-on si elle était fausse ? Quand la réponse est « rien », faites l'essai.

Le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) repart de ce pipeline.
