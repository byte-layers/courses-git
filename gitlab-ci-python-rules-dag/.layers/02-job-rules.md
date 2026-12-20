---
title: "02 - Des jobs qui tournent au bon moment"
description: "Écrire la consigne d'un déploiement manuel réservé à main et vérifier le job obtenu, trouver le changement que des tests filtrés par rules:changes laissent passer, et ajouter un job qui n'existe que si un Dockerfile est présent."
---

Le mot-clé **`rules`**, écrit dans un job, décide si ce job entre dans le pipeline, et comment. Il se lit comme `workflow:rules` : la première règle qui correspond l'emporte ; si aucune ne correspond, le job n'est pas dans le pipeline.

> ⚖️ Les anciens mots-clés `only` et `except` font le même genre de tri. GitLab refuse un job qui les mélange avec `rules`, et les projets récents n'utilisent que `rules`. Un assistant de code peut encore les proposer. 📖 [`only` / `except`](https://docs.gitlab.com/ci/yaml/deprecated_keywords/#only--except)

## 02.1 - Commander un déploiement manuel

<!-- goal: configure, review -->

L'équipe veut mettre `ipconvert` en production depuis GitLab : toujours la version de la branche par défaut, et jamais sans que quelqu'un l'ait décidé. Le job s'appellera `deploy:prod` et sera factice : il affiche le commit, rien de plus. Ce qui compte est **quand** il tourne.

Vous pouvez faire écrire ce job par un assistant de code, ou l'écrire vous-même. Dans les deux cas, la consigne vient avant, et elle est de vous : ce qu'elle ne dit pas sera décidé à votre place.

🚧 **À écrire** : dans le fichier `notes.txt` du projet, que Git ignore, écrivez votre consigne pour le job `deploy:prod`, en le nommant. Elle répond à trois questions :

1. Sur quelle branche le job existe-t-il ?
2. Qu'est-ce qui le lance ?
3. Tant que personne ne l'a lancé, le pipeline est-il terminé, ou en attente ?

Puis faites écrire le job, ou écrivez-le, à partir de cette consigne. Dans `.gitlab-ci.yml`, il va dans un nouveau stage `deploy`, à la fin de la liste `stages`, avec ce script :

```yaml
deploy:prod:
  stage: deploy
  script:
    - echo "Déploiement (factice) de $CI_COMMIT_SHORT_SHA"
  # TODO : les règles que demande votre consigne, avec rules
```

📖 [GitLab : `rules:if`](https://docs.gitlab.com/ci/yaml/#rulesif) · [`when: manual`](https://docs.gitlab.com/ci/jobs/job_control/#create-a-job-that-must-be-run-manually) · [les deux sortes de jobs manuels](https://docs.gitlab.com/ci/jobs/job_control/#types-of-manual-jobs)

```hint
Une consigne complète : « deploy:prod n'existe que sur la branche par défaut ; quelqu'un le lance d'un clic ; le pipeline reste en attente tant que ce clic n'a pas eu lieu. » Le job se sert de `rules`, avec `if` (`CI_COMMIT_BRANCH` comparée à `CI_DEFAULT_BRANCH`) et `when`. La troisième réponse dépend de `allow_failure`.
```

````solution
`.gitlab-ci.yml`, les parties ajoutées, pour un pipeline qui attend le clic :

```yaml
stages:
  - build
  - test
  - deploy

deploy:prod:
  stage: deploy
  script:
    - echo "Déploiement (factice) de $CI_COMMIT_SHORT_SHA"
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
```

Pour un pipeline qui se termine sans attendre, ajoutez `allow_failure: true` sous `when: manual`.
````

Relisez le job avec votre consigne à côté : chaque réponse y est-elle ? La troisième est la plus facile à oublier.

```quiz
title: "Relire le job"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Un job a when: manual dans ses rules, et aucune ligne allow_failure. Que fait le pipeline tant que personne ne clique ?"
    answers:
      - "Il se termine, marqué passed"
      - "Il reste en attente, marqué blocked"
      - "Il échoue au bout d'une heure"
    correct: 2
    explanation: "Dans rules, when: manual est bloquant par défaut (allow_failure: false). Hors de rules, c'est l'inverse. Aucun message ne le dit : si votre consigne ne tranche pas, la valeur par défaut tranche pour vous."
```

Publiez le job, puis ouvrez le pipeline de la merge request :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Déploiement manuel sur main" && git push
```

`deploy:prod` n'y est pas : `feat/rules` n'est pas la branche par défaut. Vous le verrez sur `main`, à la fin du lab.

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
grep -q 'deploy:prod' ~/byte-layers/git/ci-python/ipconvert/notes.txt 2>/dev/null || { echo "Votre consigne pour deploy:prod n'est pas dans notes.txt."; exit 1; }
D=$(job deploy:prod)
[ -n "$D" ] || { echo "Le job deploy:prod manque."; exit 1; }
echo "$D" | grep -qE 'when: *manual' || { echo "deploy:prod doit attendre un clic : when: manual."; exit 1; }
echo "$D" | grep -qE '!= *(\$CI_DEFAULT_BRANCH|main)' && { echo "Cette règle écarte la branche par défaut au lieu de la choisir."; exit 1; }
echo "$D" | grep -qE 'CI_DEFAULT_BRANCH|(==|=~) */?\^?main' || { echo "deploy:prod doit être réservé à la branche par défaut : comparez la branche à CI_DEFAULT_BRANCH."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
L=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline pour le dernier commit : GitLab a peut-être refusé le fichier ; ouvrez Build > Pipeline editor pour lire l'erreur."; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"build-app"' || { echo "Le dernier pipeline n'a pas de jobs : ouvrez Build > Pipeline editor pour lire l'erreur du fichier."; exit 1; }
echo "$J" | grep -q '"name":"deploy:prod"' && { echo "deploy:prod est dans le pipeline de feat/rules : sa règle doit le réserver à la branche par défaut."; exit 1; }
echo "deploy:prod est déclaré, et absent du pipeline de feat/rules."
```

## 02.2 - Trouver le changement que les tests ne voient pas

<!-- goal: review, configure, observe -->

Corriger une faute dans le README relance aujourd'hui tous les tests. **`rules:changes`** fait entrer un job seulement si certains fichiers ont changé. Dans un pipeline de merge request, GitLab compare la branche source à la branche cible : un fichier compte s'il diffère entre `feat/rules` et `develop`.

Voici une proposition. Ajoutez ces lignes au job `unit-test-job`, au même niveau que `script` :

```yaml
  rules:
    # dans une merge request : si un fichier Python ou un requirements change
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
    # sur la branche par défaut : toujours
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

`**/` veut dire « dans n'importe quel dossier, racine comprise ». Les guillemets sont nécessaires : sans eux, YAML prend une valeur qui commence par `*` pour un alias, le rappel d'un bloc défini ailleurs.

Ajoutez une phrase au README :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo "Convertit une IPv4 en IPv6 mappée, et inversement." >> README.md
```

Publiez ensemble les règles de `unit-test-job` et ce changement du README :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Tests selon les fichiers changés, et README" && git push
```

🧪 Ouvrez le pipeline de la merge request : `build-app` tourne, `unit-test-job` n'y est pas. Le README ne casse aucun test : c'est l'effet voulu.

Essayez maintenant un changement qui casse les tests. Un collègue veut ranger les tests dans un dossier `tests/`, et commence par la commande : dans `.gitlab-ci.yml`, remplacez `.venv/bin/pytest` par `.venv/bin/pytest tests/`. Le dossier n'existe pas encore. Publiez ce changement :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Range les tests dans un dossier" && git push
```

🧪 Ouvrez le nouveau pipeline, regardez sa couleur et ses jobs.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Le pipeline est vert. Que sait-on de la nouvelle commande ?"
    answers:
      - "Rien : unit-test-job n'est pas dans le pipeline"
      - "Que les trois tests passent avec elle"
      - "Qu'elle a échoué, sans bloquer le pipeline"
    correct: 1
    explanation: "Un job absent ne rend pas le pipeline rouge. Le relecteur de la merge request voit un pipeline vert et croit le changement testé."
```

🚧 **À corriger** : trouvez ce que la liste `changes` oublie, et complétez-la.

📖 [GitLab : `rules:changes`](https://docs.gitlab.com/ci/yaml/#ruleschanges)

```hint
Quel fichier venez-vous de modifier pour changer la commande des tests ? Correspond-il à l'un des deux motifs ?
```

````solution
La commande des tests et l'image Python sont dans `.gitlab-ci.yml` : il compte autant que le code.

`.gitlab-ci.yml`, les règles du job `unit-test-job` ; ne touchez pas encore à sa commande :

```yaml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
        - ".gitlab-ci.yml"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```
````

Publiez la correction, puis cherchez `unit-test-job` dans le pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Complète les règles des tests" && git push
```

`unit-test-job` est de retour, et le pipeline devient **rouge** : `ERROR: file or directory not found: tests/`. L'erreur était là depuis le commit précédent, derrière un pipeline vert.

Annulez seulement le commit de votre collègue :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit ':/^Range les tests' && git push
```

> 🔍 **Comprendre la commande** : `git revert` crée un commit qui défait celui qu'on lui donne. `':/^Range les tests'` désigne le commit le plus récent dont le message commence par ces mots ; vos corrections, dans d'autres commits, restent en place.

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
T=$(job unit-test-job)
echo "$T" | grep -q 'changes:' || { echo "unit-test-job n'a pas de règle changes."; exit 1; }
echo "$T" | grep -qE '^ *- *\*\*(/\*)?$' && { echo "Ce motif vise tous les fichiers : le README relancerait les tests."; exit 1; }
echo "$T" | grep -qE 'gitlab|\.ya?ml' || { echo "Un changement de la commande des tests ne les lancerait toujours pas : quel fichier manque dans changes ?"; exit 1; }
echo "$T" | grep -q 'pytest tests/' && { echo "La commande vise encore le dossier tests/ : annulez le commit « Range les tests dans un dossier »."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
case "$IID" in ''|*[!0-9]*) echo "Aucune merge request ouverte depuis feat/rules."; exit 1 ;; esac
IDS=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | cut -d: -f2 | head -6)
LAST=""; ABSENT=""; FIRST=1
for I in $IDS; do
  J=$(curl -fsS "$A/pipelines/$I/jobs" 2>/dev/null)
  if echo "$J" | grep -q '"name":"unit-test-job"'; then [ $FIRST = 1 ] && LAST=yes; else echo "$J" | grep -q '"name":"build-app"' && ABSENT=yes; fi
  FIRST=0
done
[ -n "$ABSENT" ] || { echo "Aucun pipeline de la merge request sans unit-test-job : publiez d'abord la proposition telle quelle, avec le README."; exit 1; }
[ -n "$LAST" ] || { echo "Le dernier pipeline de la merge request n'a pas unit-test-job : vérifiez la liste changes."; exit 1; }
echo "Les tests voient maintenant les changements du pipeline."
```

> ⚖️ Les tests tourneront désormais à chaque push de cette merge request : `.gitlab-ci.yml` y diffère de `develop`, et la comparaison se fait avec `develop`, pas avec le push précédent.

> ⚖️ `changes` ne sert bien que dans un pipeline de merge request. Ailleurs, GitLab compare au commit précédent, et une nouvelle branche compte comme un changement de tous les fichiers. C'est aussi pourquoi `unit-test-job` ne tourne ni sur `develop` après la fusion, ni sur une branche sans merge request : ici, c'est la merge request qui garantit les tests. Sur trois tests, le gain est mince ; il devient réel dans un dépôt qui regroupe plusieurs applications. 📖 [Jobs or pipelines run unexpectedly when using `changes`](https://docs.gitlab.com/ci/jobs/job_troubleshooting/#jobs-or-pipelines-run-unexpectedly-when-using-changes)

## 02.3 - Faire entrer un job si un fichier existe

<!-- goal: observe -->

Un même pipeline sert parfois à plusieurs projets, dont certains seulement ont une image à construire. **`rules:exists`** fait entrer un job si un fichier est présent dans le dépôt. Ajoutez ce job, complet, à la fin de `.gitlab-ci.yml` :

```yaml
docker-build:
  stage: build
  script:
    - echo "Un Dockerfile existe, l'image se construirait ici."
  rules:
    - exists:
        - Dockerfile
```

Publiez-le, sans rien ajouter d'autre :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Build d'image si Dockerfile" && git push
```

Le projet n'a pas de `Dockerfile` : le pipeline n'a pas `docker-build`. Créez-en un, d'une ligne :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo 'FROM python:3.13-slim' > Dockerfile
```

Publiez ce `Dockerfile`, le seul fichier du commit :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add Dockerfile && git commit -m "Ajoute un Dockerfile" && git push
```

🧪 Le job `docker-build` apparaît dans le nouveau pipeline, sans que `.gitlab-ci.yml` ait changé. 📖 [GitLab : `rules:exists`](https://docs.gitlab.com/ci/yaml/#rulesexists)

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q 'exists:' || { echo "docker-build n'a pas de règle exists."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
ID=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | grep -q '"name":"docker-build"' || { echo "Le pipeline du dernier commit n'a pas docker-build : le Dockerfile est-il publié sur feat/rules ?"; exit 1; }
echo "docker-build entre dans le pipeline dès que le Dockerfile existe."
```
