---
title: "02 - Des jobs qui tournent au bon moment"
description: "Écrire un job de déploiement factice qui n'existe que sur main et attend un clic (rules:if, when: manual), ne lancer les tests que si le code ou les dépendances changent (rules:changes), et un job qui n'existe que si un Dockerfile est présent (rules:exists)."
---

`workflow:rules` décide pour tout le pipeline. Le mot-clé **`rules`**, dans un job, décide pour ce job seul : s'il entre dans le pipeline, et comment. Comme pour `workflow`, la première règle qui correspond l'emporte ; si aucune ne correspond, le job n'est pas dans le pipeline. 02.1 et 02.3 sont des **objectifs** ; 02.2 est un **objectif**, mené comme une **expérience**.

> ⚖️ Les anciens mots-clés `only` et `except` font le même genre de tri. Ne les mélangez pas avec `rules` dans un même job : GitLab refuse le fichier. Les projets récents n'utilisent que `rules`. 📖 [`only` / `except`](https://docs.gitlab.com/ci/yaml/deprecated_keywords/#only--except)

## 02.1 - Un job seulement sur main, et à la main

<!-- goal: configure -->

Un déploiement ne part pas de n'importe quelle branche, ni sans qu'un humain le décide. La clé `when: manual`, dans une règle, ajoute le job au pipeline sans le lancer : il attend un clic sur son bouton ▶.

🚧 **À écrire** : dans `.gitlab-ci.yml`, ajoutez un stage `deploy` à la fin de la liste `stages`, puis ce job, et complétez sa règle.

```yaml
deploy:prod:
  stage: deploy
  script:
    - echo "Déploiement (factice) de $CI_COMMIT_SHORT_SHA"
  rules:
    # TODO : seulement sur la branche par défaut, avec if
    #        (CI_COMMIT_BRANCH comparée à CI_DEFAULT_BRANCH),
    #        et lancé à la main, avec when
```

Le déploiement est factice : il affiche le commit court, rien de plus. Le job n'apparaîtra pas dans les pipelines de `feat/rules` ; vous le verrez sur `main`, à la fin du lab.

📖 [GitLab : `rules:if`](https://docs.gitlab.com/ci/yaml/#rulesif) · [`when: manual`](https://docs.gitlab.com/ci/jobs/job_control/#create-a-job-that-must-be-run-manually)

```hint
`- if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH`, puis, alignée sous `if`, `when: manual`. La liste des stages devient `build`, `test`, `deploy`.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Déploiement manuel sur main" && git push
```

````solution
`.gitlab-ci.yml`, les parties ajoutées :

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
````

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q '^deploy:prod:' || { echo "Le job deploy:prod manque."; exit 1; }
echo "$Y" | grep -q 'when: manual' || { echo "deploy:prod doit attendre un clic : when: manual."; exit 1; }
echo "$Y" | grep -q -- '- deploy' || { echo "Le stage deploy manque dans la liste stages."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
L=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline pour le dernier commit : GitLab a peut-être refusé le fichier ; ouvrez Build > Pipeline editor pour lire l'erreur."; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | grep -q '"name":"deploy:prod"' && { echo "deploy:prod est dans le pipeline de feat/rules : sa règle doit le réserver à la branche par défaut."; exit 1; }
echo "deploy:prod est déclaré, et absent du pipeline de feat/rules."
```

## 02.2 - Ne tester que si le code change

<!-- goal: configure, observe -->

**`rules:changes`** fait entrer un job seulement si certains fichiers ont changé. Dans un pipeline de merge request, GitLab compare la branche source à la branche cible : un fichier compte s'il diffère entre `feat/rules` et `develop`. Ailleurs, il compare au commit précédent, ce qui donne des surprises : un nouveau push d'une branche, ou un pipeline lancé à la main, peuvent faire entrer le job à tort. On réserve donc `changes` aux pipelines de merge request.

🚧 **À écrire** : dans `.gitlab-ci.yml`, ajoutez ces règles au job `unit-test-job`.

```yaml
  rules:
    # TODO : dans une merge request (CI_PIPELINE_SOURCE), et seulement si
    #        un fichier Python ou un requirements a changé : if, puis changes
    #        avec deux motifs, "**/*.py" et "requirements*.txt"
    # TODO : toujours sur la branche par défaut, avec un second if
```

`**/` veut dire « dans n'importe quel dossier, racine comprise » ; les guillemets sont nécessaires, car en YAML une valeur qui commence par `*` a un autre sens.

📖 [GitLab : `rules:changes`](https://docs.gitlab.com/ci/yaml/#ruleschanges) · [Jobs or pipelines run unexpectedly when using `changes`](https://docs.gitlab.com/ci/jobs/job_troubleshooting/#jobs-or-pipelines-run-unexpectedly-when-using-changes)

```hint
Première règle : `- if: $CI_PIPELINE_SOURCE == "merge_request_event"`, puis, alignée sous `if`, `changes:` avec deux lignes `- "**/*.py"` et `- "requirements*.txt"`. Seconde règle : `- if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH`.
```

🧪 **Expérience.** Modifiez seulement le README, et publiez avec le fichier du pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo "Convertit une IPv4 en IPv6 mappée, et inversement." >> README.md && git commit -am "Tests selon les fichiers changés, et README" && git push
```

Ouvrez le pipeline de la merge request : `build-app` tourne, `unit-test-job` n'y est pas. Depuis `develop`, la merge request ne change que `README.md` et `.gitlab-ci.yml`, aucun des deux motifs. Modifiez maintenant le script, même d'un commentaire :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo "# Exemple : python -c 'import ipconvert; print(ipconvert.to_ipv6(\"10.0.0.1\"))'" >> ipconvert.py && git commit -am "Ajoute un exemple d'usage" && git push
```

Le nouveau pipeline a de nouveau `unit-test-job`. Il l'aura désormais à chaque push de cette merge request : la comparaison se fait avec `develop`, pas avec le push précédent, et `ipconvert.py` reste différent tant que la merge request n'est pas fusionnée. Sur un projet de cette taille, l'économie est mince ; sur un dépôt qui regroupe plusieurs applications, c'est ce qui évite de tout tester quand une seule bouge.

````solution
`.gitlab-ci.yml`, le job `unit-test-job` :

```yaml
unit-test-job:
  stage: test
  script:
    - .venv/bin/pytest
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
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
case "$IID" in ''|*[!0-9]*) echo "Aucune merge request ouverte depuis feat/rules."; exit 1 ;; esac
IDS=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | cut -d: -f2 | head -10)
LAST=""; ABSENT=""; FIRST=1
for I in $IDS; do
  J=$(curl -fsS "$A/pipelines/$I/jobs" 2>/dev/null)
  if echo "$J" | grep -q '"name":"unit-test-job"'; then [ $FIRST = 1 ] && LAST=yes; else echo "$J" | grep -q '"name":"build-app"' && ABSENT=yes; fi
  FIRST=0
done
[ -n "$ABSENT" ] || { echo "Aucun pipeline de la merge request sans unit-test-job : publiez un changement du README seul, avant de toucher au script."; exit 1; }
[ -n "$LAST" ] || { echo "Le dernier pipeline de la merge request n'a pas unit-test-job : modifiez ipconvert.py et publiez."; exit 1; }
echo "Vous avez vu unit-test-job absent quand seul le README changeait, puis présent quand le script a changé."
```

## 02.3 - Un job qui n'existe que si un fichier existe

<!-- goal: configure, observe -->

**`rules:exists`** fait entrer un job si un fichier est présent dans le dépôt. C'est utile dans un modèle de pipeline partagé entre plusieurs projets : le job qui construit une image ne tourne que dans ceux qui ont un `Dockerfile`.

🚧 **À écrire** : dans `.gitlab-ci.yml`, ajoutez ce job dans le stage `build`, et complétez sa règle.

```yaml
docker-build:
  stage: build
  script:
    - echo "Un Dockerfile existe, l'image se construirait ici."
  rules:
    # TODO : seulement si le fichier Dockerfile existe, avec exists
```

📖 [GitLab : `rules:exists`](https://docs.gitlab.com/ci/yaml/#rulesexists)

```hint
`- exists:` puis, indenté, `- Dockerfile`.
```

Publiez le fichier seul : `docker-build` n'est pas dans le pipeline. Puis ajoutez un `Dockerfile` d'une ligne et publiez : il y apparaît.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Build d'image si Dockerfile" && git push && echo 'FROM python:3.13-slim' > Dockerfile && git add Dockerfile && git commit -m "Ajoute un Dockerfile" && git push
```

Les deux push se suivent de près : regardez les deux derniers pipelines de la merge request. Le premier n'a pas `docker-build`, le second l'a.

````solution
`.gitlab-ci.yml`, le job `docker-build` :

```yaml
docker-build:
  stage: build
  script:
    - echo "Un Dockerfile existe, l'image se construirait ici."
  rules:
    - exists:
        - Dockerfile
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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q 'exists:' || { echo "docker-build n'a pas de règle exists."; exit 1; }
curl -fsS "$A/repository/files/Dockerfile?ref=feat%2Frules" >/dev/null 2>&1 || { echo "Pas de Dockerfile sur feat/rules."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
ID=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | grep -q '"name":"docker-build"' || { echo "Le pipeline du dernier commit n'a pas docker-build : vérifiez la règle exists."; exit 1; }
echo "docker-build entre dans le pipeline dès que le Dockerfile existe."
```
