---
title: "02 - Un stage, un job"
description: "Écrire dans l'éditeur de pipeline de GitLab un .gitlab-ci.yml d'un seul job qui crée l'environnement virtuel, installe requirements.txt et lance pytest dans l'image python:3.13-slim ; lire le pipeline et le log du job ; faire échouer un test pour voir un pipeline rouge."
---

Un `.gitlab-ci.yml`, à la racine du projet, décrit des **jobs**, des tâches qui lancent des commandes, rangés dans des **stages**, des phases qui s'exécutent l'une après l'autre. Le premier pipeline n'a qu'un stage et qu'un job, qui installe les dépendances et lance les tests.

## 02.1 - Revoir les commandes que le pipeline lance

Sur un poste, les tests d'un projet Python se lancent en trois commandes. Le pipeline les reprend telles quelles :

```bash
python -m venv .venv                      # crée un environnement virtuel dans .venv/
.venv/bin/pip install -r requirements.txt # y installe les dépendances listées
.venv/bin/pytest                          # lance les tests
```

| Commande | Ce qu'elle fait |
|---|---|
| `python -m venv .venv` | crée un **environnement virtuel** : un dossier `.venv/` avec son propre Python et ses paquets |
| `.venv/bin/pip install -r requirements.txt` | installe chaque paquet du fichier, à la version épinglée |
| `.venv/bin/pytest` | lance pytest, qui trouve seul les fichiers `test_*.py` |

Un job démarre dans un **conteneur** neuf, créé à partir d'une **image** Docker que le pipeline nomme par la clé `image`. L'image officielle `python:3.13-slim` contient Python et `pip` : cela suffit. Le conteneur est jeté à la fin du job ; l'environnement virtuel garde pourtant son intérêt : tout ce qu'installe pip tient dans le seul dossier `.venv/`, que l'étape 03 transmettra d'un job à l'autre.

> ⚖️ **Sur une instance GitLab à vous**, si votre runner n'accepte que les jobs étiquetés, ajoutez à chaque job `tags: [docker]`, avec le tag de votre runner. Sur gitlab.com, un job sans `tags` est pris par les runners partagés.

📖 [Python : venv](https://docs.python.org/3/library/venv.html) · [GitLab : Hosted runners on Linux](https://docs.gitlab.com/ci/runners/hosted_runners/linux/)

## 02.2 - Écrire le pipeline

<!-- goal: configure, test -->

| Mot-clé | Où | Rôle |
|---|---|---|
| `stages` | en haut du fichier | la liste ordonnée des stages |
| `stage` | dans un job | le stage du job |
| `image` | dans un job | l'image Docker du conteneur |
| `script` | dans un job | les commandes, l'une après l'autre ; la première qui échoue arrête le job |

Un nom en haut du fichier qui n'est pas un mot-clé de GitLab est un **job** : son nom est libre. L'étape 03 présente les autres mots-clés de ce niveau, comme `default` et `cache`.

Écrivez le fichier dans GitLab, avec l'éditeur de pipeline, qui vérifie la syntaxe pendant la frappe :

1. Ouvrez l'éditeur sur `develop` : ajoutez `/-/ci/editor?branch_name=develop` à l'adresse du projet (par exemple `https://gitlab.com/ci-python-demo/ipconvert/-/ci/editor?branch_name=develop`). Le menu **Build > Pipeline editor** l'ouvrirait sur `main`.
2. Dans la carte **Write your own**, cliquez sur **Start building**, puis effacez le pipeline d'exemple (Ctrl+A ou Cmd+A).

🚧 **À écrire** : l'éditeur crée `.gitlab-ci.yml` à la racine du projet ; complétez-y ce squelette. Le script reprend les trois commandes de 02.1 ; la première y est déjà, placez les deux autres.

```yaml
stages:
  - test

tests:
  # TODO : rattacher le job au stage test, avec stage
  image: python:3.13-slim
  script:
    - python -m venv .venv
    # TODO : installer requirements.txt avec le pip de .venv/bin
    # TODO : lancer les tests avec le pytest de .venv/bin
```

Quand l'éditeur affiche **Pipeline syntax is correct**, publiez avec le formulaire sous l'éditeur : **Commit message** `Lance les tests à chaque push`, **Branch** `develop`, puis **Commit changes**. GitLab lance aussitôt le premier pipeline.

![L'éditeur de pipeline sur la branche develop, avec le bandeau Pipeline syntax is correct](assets/02-2-pipeline-editor.webp)

📖 [GitLab : Pipeline editor](https://docs.gitlab.com/ci/pipeline_editor/#commit-changes-to-ci-configuration) · [`stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`stage`](https://docs.gitlab.com/ci/yaml/#stage) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`script`](https://docs.gitlab.com/ci/yaml/#script)

```hint
Dans le job : `stage: test`, au même niveau que `image`. Sous `script:`, deux lignes de plus : `- .venv/bin/pip install -r requirements.txt` et `- .venv/bin/pytest`.
```

````solution
`.gitlab-ci.yml` :

```yaml
stages:
  - test

tests:
  stage: test
  image: python:3.13-slim
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt
    - .venv/bin/pytest
```
````

Le commit a eu lieu sur GitLab : récupérez-le dans votre clone, où se feront les étapes suivantes.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull
```

Le contrôle attend la fin du pipeline ; s'il tourne encore, relancez-le dans une minute.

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop : le commit de l'éditeur visait-il bien la branche develop ?"; exit 1; }
echo "$Y" | grep -Eq '^ +stage: *"?test"?' || { echo "Le job tests n'est pas rattaché au stage test : il manque stage: test."; exit 1; }
echo "$Y" | grep -Eq '^ +- .*pip install -r requirements\.txt' || { echo "Le script n'installe pas requirements.txt avec le pip de .venv."; exit 1; }
echo "$Y" | grep -Eq '^ +- .*pytest' || { echo "Le script ne lance pas pytest."; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le fichier est-il bien à la racine et nommé .gitlab-ci.yml ?"; exit 1; }
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Le pipeline de develop est vert." ;;
  failed) echo "Le pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job, et lisez la fin du log."; exit 1 ;;
  *) echo "Le pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 02.3 - Lire le pipeline et le log

<!-- goal: observe -->

🧪 **Expérience.** Dans **Build > Pipelines**, ouvrez le pipeline : une colonne par stage, une case par job. Cliquez sur le job `tests` pour lire son **log**, tout ce que le runner a fait :

| Partie du log | Ce qu'elle dit |
|---|---|
| `Using docker image sha256:… for python:3.13-slim` | le runner crée le conteneur |
| `Getting source from Git repository` | il y récupère le code du commit |
| `$ python -m venv .venv`, puis les autres `$ …` | chaque ligne du `script` et sa sortie |
| `3 passed`, puis `Job succeeded` | pytest a réussi les trois tests, le job aussi |

![La fin du log du job tests : l'installation de pytest, puis 3 passed et Job succeeded](assets/02-3-job-log.webp)

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Où le job a-t-il passé l'essentiel de sa durée ?"
    answers:
      - "À préparer le conteneur et à télécharger les paquets"
      - "À lancer les trois tests"
      - "À attendre la fin du commit"
    correct: 1
    explanation: "Les tests prennent moins d'une seconde. Le conteneur et pip install font presque tout le temps du job : c'est le coût que paie chaque job, et ce qu'un cache réduit quand l'installation devient longue."
```

🧪 **Changer d'image.** Dans `.gitlab-ci.yml`, dans votre clone, remplacez `python:3.13-slim` par `python:3.12-slim`, puis publiez ; `git commit -am` enregistre tous les fichiers suivis modifiés, avec un message :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Essaie python:3.12-slim" && git push
```

Dans le log du nouveau job, la ligne `Using docker image … for python:3.12-slim` a changé, et l'en-tête de pytest affiche `platform linux -- Python 3.12…`. L'image est tout l'environnement du job : changer une ligne du pipeline change la version de Python des tests, sans rien installer nulle part. Laissez `python:3.12-slim` : en 03.1, vous remplacez tout le fichier, image comprise.

## 02.4 - Faire échouer un test

<!-- goal: test, observe -->

🧪 **Expérience.** Un pipeline sert surtout le jour où un test échoue. Changez la valeur attendue d'un test :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && sed -i.bak 's/== "192.168.1.10"/== "192.168.1.11"/' test_ipconvert.py && rm test_ipconvert.py.bak
```

🔍 `sed -i.bak 's/avant/après/' fichier` remplace le texte dans le fichier ; `.bak` est la copie que `sed` exige sous macOS, supprimée aussitôt.

Publiez le test cassé :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Casse un test, pour voir" && git push
```

Le nouveau pipeline passe au rouge, **failed**, et GitLab vous envoie un mail. Le log du job montre l'assertion qui échoue, la différence entre les deux valeurs, puis le bilan :

```text
>       assert ipconvert.to_ipv4("::ffff:192.168.1.10") == "192.168.1.11"
E       AssertionError: assert '192.168.1.10' == '192.168.1.11'
E
E         - 192.168.1.11
E         ?            ^
E         + 192.168.1.10
E         ?            ^
…
========================= 1 failed, 2 passed in 0.02s ==========================
Cleaning up project directory and file based variables
ERROR: Job failed: exit code 1
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi le pipeline entier est-il rouge ?"
    answers:
      - "GitLab relit les tests et refuse le commit"
      - "pytest rend le code 1, la commande échoue, donc le job, donc le pipeline"
      - "Le runner a manqué de temps"
    correct: 2
    explanation: "Un job échoue dès qu'une commande de son script rend un code différent de 0 ; le pipeline prend le statut de ses jobs."
```

Annulez le changement par un commit qui défait le précédent, et publiez ; le pipeline repasse au vert.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit HEAD && git push
```

📖 [GitLab : View pipelines](https://docs.gitlab.com/ci/pipelines/#view-pipelines) · [pytest : `assert`](https://docs.pytest.org/en/stable/how-to/assert.html)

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
curl -fsS "$A/pipelines?ref=develop&status=failed&per_page=1" 2>/dev/null | grep -q '"id"' || { echo "Aucun pipeline rouge sur develop : le test cassé a-t-il été poussé ?"; exit 1; }
curl -fsS "$A/repository/commits?ref_name=develop&per_page=20" 2>/dev/null | grep -q '"title":"Revert ' || { echo "Pas de commit Revert sur develop : lancez git revert --no-edit HEAD, puis git push."; exit 1; }
S=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Vous avez vu un pipeline rouge, et le dernier pipeline de develop est revenu au vert." ;;
  failed) echo "Le dernier pipeline de develop est encore rouge : git revert --no-edit HEAD, puis git push."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```
