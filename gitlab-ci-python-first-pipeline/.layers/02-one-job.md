---
title: "02 - Un stage, un job"
description: "Lancer un pipeline d'un seul job donné, qui crée l'environnement virtuel, installe requirements.txt et lance pytest dans l'image python:3.13-slim ; lire le pipeline et le log du job ; casser un test exprès pour voir un pipeline rouge."
---

Un `.gitlab-ci.yml` décrit des **jobs**, des tâches qui lancent des commandes, rangés dans des **stages**, des étapes qui s'exécutent dans l'ordre. Ce premier pipeline n'a qu'un stage et qu'un job, qui fait tout. 02.1 est un **support** ; 02.2 est un **objectif** ; 02.3 et 02.4 sont des **expériences**.

## 02.1 - Revoir ce que le pipeline va lancer

Sur un poste, faire tourner les tests d'un projet Python demande trois commandes, que le pipeline reprend telles quelles :

```bash
python -m venv .venv                      # crée un environnement virtuel dans .venv/
.venv/bin/pip install -r requirements.txt # y installe les dépendances listées
.venv/bin/pytest                          # lance les tests
```

| Commande | Ce qu'elle fait |
|---|---|
| `python -m venv .venv` | crée un **environnement virtuel** : un dossier `.venv/` avec son propre Python et ses propres paquets, séparés de ceux du système |
| `.venv/bin/pip install -r requirements.txt` | lance le `pip` de cet environnement, qui télécharge et installe chaque paquet du fichier, à la version épinglée |
| `.venv/bin/pytest` | lance pytest, installé dans l'environnement ; il trouve seul les fichiers `test_*.py` et les fonctions `test_*` |

Par défaut, un job de pipeline démarre dans un **conteneur** neuf, créé à partir d'une **image** Docker : le pipeline dit laquelle, par la clé `image`. L'image officielle `python:3.13-slim` contient Python 3.13 et `pip` : cela suffit, pytest s'installe sans rien compiler.

Les **runners partagés** de gitlab.com exécutent les jobs ainsi, dans des conteneurs. Ils portent des **tags**, des étiquettes comme `saas-linux-small-amd64`, mais un job sans `tags` leur est confié par défaut.

> ⚖️ **Sur une instance GitLab à vous**, c'est votre runner qui exécute les jobs. S'il n'accepte que les jobs étiquetés, ajoutez à chaque job la ligne `tags: [docker]`, avec le tag de votre runner ; le reste du fichier ne change pas.

📖 [Python : venv](https://docs.python.org/3/library/venv.html) · [pip install -r](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-r) · [GitLab : Hosted runners on Linux](https://docs.gitlab.com/ci/runners/hosted_runners/linux/)

```acknowledge
J'ai lu les trois commandes que le pipeline va lancer
```

## 02.2 - Lancer un pipeline d'un job

<!-- goal: run -->

Ouvrez `atelier/pipelines/02-one-job.yml` dans VS Code. C'est le pipeline complet, commenté :

```yaml
stages:          # la liste ordonnée des stages ; un seul ici
  - test

tests:           # un job : son nom est libre
  stage: test                # le stage du job
  image: python:3.13-slim    # le conteneur du job : Python 3.13 et pip
  script:                    # les commandes, l'une après l'autre
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt
    - .venv/bin/pytest
```

| Mot-clé | Rôle |
|---|---|
| `stages` | la liste ordonnée des stages du pipeline |
| `stage` | le stage auquel le job appartient |
| `image` | l'image Docker du conteneur où le job s'exécute |
| `script` | les commandes shell, lancées l'une après l'autre ; la première qui échoue arrête le job |

Tout ce qui n'est pas un mot-clé réservé, en haut du fichier, est un **job** : son nom est libre.

```quiz
prompt: "Avant de lancer : vous allez commiter ce fichier sur develop. Que va faire GitLab ?"
answers:
  - "Lancer aussitôt un pipeline sur develop, avec un job tests"
  - "Rien, tant qu'on n'a pas cliqué sur un bouton Run"
  - "Lancer le pipeline sur main, la branche par défaut"
correct: 1
explanation: "Un .gitlab-ci.yml à la racine suffit : chaque commit poussé lance un pipeline sur sa branche."
```

Publiez-le avec l'éditeur de pipeline de GitLab, qui vérifie la syntaxe avant le commit :

1. Ouvrez l'éditeur sur `develop` : ajoutez `/-/ci/editor?branch_name=develop` à l'adresse de votre projet, par exemple `https://gitlab.com/ci-python-demo/ipconvert/-/ci/editor?branch_name=develop`. Le menu **Build > Pipeline editor**, lui, l'ouvre sur `main`.
2. Le projet n'a pas encore de `.gitlab-ci.yml` : dans la carte **Write your own**, cliquez sur **Start building**.
3. Sélectionnez tout le pipeline d'exemple (Ctrl+A, ou Cmd+A sur Mac) et remplacez-le par le contenu de `atelier/pipelines/02-one-job.yml`.
4. En haut, l'éditeur affiche **Pipeline syntax is correct**. Sous l'éditeur : **Commit message** `Lance les tests à chaque push` ; **Branch** affiche `develop` ; puis **Commit changes**.

GitLab commite le fichier sur `develop` et lance le pipeline. Récupérez le commit dans votre clone :

```exec
label: "Récupérer le commit de l'éditeur"
---
(cd atelier/ipconvert && git pull && ls -a)
```

📖 [GitLab : Pipeline editor](https://docs.gitlab.com/ci/pipeline_editor/#commit-changes-to-ci-configuration) · [`stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`script`](https://docs.gitlab.com/ci/yaml/#script)

Le contrôle attend la fin du pipeline ; s'il tourne encore, relancez-le dans une minute.

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null | grep -q 'pytest' || { echo "Pas de .gitlab-ci.yml sur develop : le commit de l'éditeur visait-il bien la branche develop ?"; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
echo "Le pipeline de develop est vert."
```

## 02.3 - Lire le pipeline et le log

<!-- goal: observe -->

🧪 **Expérience.** Ouvrez **Build > Pipelines** : le pipeline est en tête, avec la branche `develop`, le commit et son statut. Cliquez dessus : la vue montre une colonne par stage, ici `test`, et une case par job. Cliquez sur le job `tests` pour lire son **log**, le journal de tout ce que le runner a fait. Repérez-y ces parties, dans l'ordre :

| Partie du log | Ce qu'elle dit |
|---|---|
| `Using docker image python:3.13-slim` | le runner prépare un conteneur à partir de l'image demandée |
| `Getting source from Git repository` | il y récupère le code du commit |
| `$ python -m venv .venv`, puis les deux autres `$ …` | chaque ligne du `script`, précédée de `$`, suivie de ce qu'elle a affiché |
| `Successfully installed …` | pip a installé pytest et ce dont il dépend |
| `3 passed` | pytest a trouvé et réussi les trois tests |
| `Job succeeded` | toutes les commandes ont réussi |

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Que fait le runner avant la première ligne $ python -m venv .venv ?"
    answers:
      - "Il crée un conteneur à partir de python:3.13-slim, puis y récupère le code du commit"
      - "Il installe Python sur votre poste"
      - "Il lance une première fois les tests pour vérifier le projet"
    correct: 1
    explanation: "Le log commence par la préparation du conteneur (Using docker image…), puis la récupération du code (Getting source from Git repository)."
  - prompt: "Où pytest a-t-il été installé pendant ce job ?"
    answers:
      - "Dans .venv/, à l'intérieur du conteneur du job"
      - "Dans atelier/ipconvert/.venv, sur votre poste"
      - "Dans l'image python:3.13-slim, pour les pipelines suivants"
    correct: 1
    explanation: "Tout se passe dans le conteneur, qui disparaît à la fin du job. Votre poste n'a rien reçu, et l'image ne change pas : le prochain job repartira de zéro. L'étape 03 s'en sert."
```

## 02.4 - Casser un test exprès

<!-- goal: run, observe -->

🧪 **Expérience.** Un pipeline sert surtout le jour où un test échoue. Le bloc suivant change la valeur attendue du test `test_to_ipv4` :

```exec
label: "Casser un test"
---
sed -i.bak 's/== "192.168.1.10"/== "192.168.1.11"/' atelier/ipconvert/test_ipconvert.py && rm atelier/ipconvert/test_ipconvert.py.bak
```

`sed -i.bak 's/avant/après/'` remplace le texte dans le fichier ; `.bak` est la copie de sécurité que `sed` exige sous macOS, supprimée aussitôt. Publiez le test cassé : `git commit -am` enregistre d'un coup tous les fichiers suivis qui ont changé (`-a`) avec le message donné (`-m`), puis `git push` l'envoie à GitLab.

```exec
label: "Publier le test cassé"
---
(cd atelier/ipconvert && git commit -am "Casse un test, pour voir" && git push)
```

Dans **Build > Pipelines**, le nouveau pipeline passe au rouge, **failed**. Ouvrez le log du job : sa fin dit quel test a échoué, à quelle ligne, ce qu'il a obtenu et ce qui était attendu, puis `ERROR: Job failed: exit code 1`. GitLab vous envoie aussi un mail : un pipeline rouge se remarque sans qu'on aille le chercher.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Qu'est-ce qui a fait échouer le job ?"
    answers:
      - "pytest a rendu le code de sortie 1, donc sa commande a échoué, donc le job"
      - "GitLab a relu le test et l'a jugé faux"
      - "Le runner n'a pas pu télécharger pytest"
    correct: 1
    explanation: "Un job échoue dès qu'une commande de son script rend un code de sortie différent de 0. pytest rend 1 quand un test échoue : le pipeline n'a rien d'autre à comprendre."
```

Annulez le changement par un nouveau commit, `git revert`, qui défait le précédent, puis publiez-le : le pipeline suivant repasse au vert.

```exec
label: "Annuler le changement et publier"
---
(cd atelier/ipconvert && git revert --no-edit HEAD && git push)
```

📖 [GitLab : Pipelines, View pipelines](https://docs.gitlab.com/ci/pipelines/#view-pipelines) · [pytest : `assert`](https://docs.pytest.org/en/stable/how-to/assert.html)

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/pipelines?ref=develop&status=failed&per_page=1" 2>/dev/null | grep -q '"id"' || { echo "Aucun pipeline rouge sur develop : le test cassé a-t-il été poussé ?"; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
echo "Vous avez vu un pipeline rouge, et le dernier pipeline de develop est revenu au vert."
```
