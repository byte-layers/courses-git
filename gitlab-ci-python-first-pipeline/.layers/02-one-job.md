---
title: "02 - Un stage, un job"
description: "Revoir les commandes et l'image du job, écrire dans l'éditeur de pipeline de GitLab un .gitlab-ci.yml d'un seul job qui crée l'environnement virtuel, installe requirements.txt et lance pytest dans l'image python:3.13-slim ; lire le pipeline et le log du job ; faire échouer un test pour voir un pipeline rouge."
---

Un `.gitlab-ci.yml` décrit des **jobs**, des tâches qui lancent des commandes, rangés dans des **stages**, des étapes qui s'exécutent dans l'ordre. Ce premier pipeline n'a qu'un stage et qu'un job, qui fait tout. 02.1 est un **support** ; 02.2 est un **objectif** ; 02.3 et 02.4 sont des **expériences**.

## 02.1 - Rappels sur le fonctionnement du pipeline

Sur votre poste, faire tourner les tests d'un projet Python demande trois commandes, que le pipeline va reprendre telles quelles :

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

Appeler `.venv/bin/pip` et `.venv/bin/pytest` par leur chemin évite d'« activer » l'environnement ; c'est plus lisible dans un pipeline, où chaque ligne se lit seule. Sous Windows, ces programmes sont dans `.venv\Scripts\` ; dans le pipeline, ce sera Linux.

Par défaut, un job de pipeline démarre dans un **conteneur** neuf, créé à partir d'une **image** Docker : le pipeline doit dire laquelle, par la clé `image`. L'image officielle `python:3.13-slim` contient Python 3.13 et `pip`, sans les outils de compilation : cela suffit, pytest s'installe sans rien compiler.

Les **runners partagés** de gitlab.com exécutent les jobs ainsi, dans des conteneurs. Ils portent des **tags**, des étiquettes comme `saas-linux-small-amd64`, mais un job sans `tags` leur est confié par défaut : vous n'en écrirez pas.

> ⚖️ **Sur une instance GitLab à vous**, c'est votre runner qui exécute les jobs. S'il n'accepte que les jobs étiquetés, ajoutez à chaque job la ligne `tags: [docker]`, avec le tag de votre runner ; le reste du fichier ne change pas. S'il accepte les jobs sans tag, il n'y a rien à ajouter.

📖 [Python : venv](https://docs.python.org/3/library/venv.html) · [pip install -r](https://pip.pypa.io/en/stable/cli/pip_install/#cmdoption-r) · [GitLab : Hosted runners on Linux](https://docs.gitlab.com/ci/runners/hosted_runners/linux/)

```acknowledge
J'ai lu les trois commandes que le pipeline va lancer
```

## 02.2 - Écrire le pipeline

<!-- goal: configure, test -->

Quatre mots-clés suffisent :

| Mot-clé | Où | Rôle |
|---|---|---|
| `stages` | en haut du fichier | la liste ordonnée des stages du pipeline |
| `stage` | dans un job | le stage auquel le job appartient |
| `image` | dans un job, ou en haut du fichier pour tous | l'image Docker du conteneur où le job s'exécute |
| `script` | dans un job | la liste des commandes shell, lancées l'une après l'autre ; la première qui échoue arrête le job |

Tout ce qui n'est pas un mot-clé réservé, en haut du fichier, est un **job** : son nom est libre.

Écrivez le fichier directement dans GitLab, avec l'éditeur de pipeline, qui vérifie la syntaxe pendant la frappe :

1. Ouvrez l'éditeur sur la branche `develop`. Le menu **Build > Pipeline editor** l'ouvre sur `main` ; pour `develop`, ajoutez `/-/ci/editor?branch_name=develop` à l'adresse du projet, par exemple `https://gitlab.com/ci-python-demo/ipconvert/-/ci/editor?branch_name=develop`.
2. Le projet n'a pas encore de `.gitlab-ci.yml` : dans la carte **Write your own**, cliquez sur **Start building**.
3. L'éditeur s'ouvre sur un pipeline d'exemple de GitLab. Sélectionnez tout son contenu (Ctrl+A, ou Cmd+A sur Mac) et effacez-le.

🚧 **À écrire** : dans l'éditeur, écrivez le pipeline à partir de ce squelette. Le stage, le nom du job, l'image et la première commande sont donnés ; complétez le reste.

```yaml
stages:          # la liste ordonnée des stages ; un seul ici
  - test

tests:           # un job : son nom est libre
  # TODO : rattacher le job au stage test, avec stage
  image: python:3.13-slim   # le conteneur du job : Python 3.13 et pip
  script:
    # les trois commandes de 02.1, une par ligne, précédées de « - »
    - python -m venv .venv
    # TODO : installer requirements.txt avec le pip de .venv/bin
    # TODO : lancer les tests avec le pytest de .venv/bin
```

En haut de l'éditeur, un message dit si la syntaxe est correcte : **Pipeline syntax is correct**. Pour publier, descendez au formulaire sous l'éditeur : **Commit message** `Lance les tests à chaque push` ; **Branch** affiche déjà `develop`, laissez-le ; puis **Commit changes**. GitLab commite le fichier sur `develop` et lance aussitôt le premier pipeline.

📖 [GitLab : Pipeline editor](https://docs.gitlab.com/ci/pipeline_editor/#commit-changes-to-ci-configuration) · [`stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`stage`](https://docs.gitlab.com/ci/yaml/#stage) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`script`](https://docs.gitlab.com/ci/yaml/#script)

```hint
Dans le job : `stage: test`, au même niveau que `image`. Sous `script:`, deux lignes de liste en plus : `- .venv/bin/pip install -r requirements.txt` et `- .venv/bin/pytest`.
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

Le commit a eu lieu sur GitLab : récupérez-le dans votre clone, où vous travaillerez ensuite.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull
```

> ⚖️ Vous auriez pu écrire le fichier dans votre clone, puis le publier comme le reste du code : `git add .gitlab-ci.yml`, `git commit`, `git push`. L'éditeur de GitLab valide la syntaxe avant le commit ; votre éditeur local, lui, ne le fait qu'avec une extension, comme GitLab Workflow. Les étapes suivantes modifient le fichier en local.

Le contrôle suivant attend la fin du pipeline de `develop` ; s'il tourne encore, relancez-le dans une minute.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop : le commit de l'éditeur visait-il bien la branche develop ?"; exit 1; }
echo "$Y" | grep -Eq '^ +stage: *test' || { echo "Le job tests n'est pas rattaché au stage test : il manque stage: test."; exit 1; }
echo "$Y" | grep -Eq '^ +- *\.venv/bin/pip install -r requirements\.txt' || { echo "Le script n'installe pas requirements.txt avec .venv/bin/pip."; exit 1; }
echo "$Y" | grep -Eq '^ +- *\.venv/bin/pytest' || { echo "Le script ne lance pas .venv/bin/pytest."; exit 1; }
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

🧪 **Expérience.** Ouvrez **Build > Pipelines** : le pipeline est en tête, avec la branche `develop`, le commit, et son statut. Cliquez dessus : la vue montre une colonne par stage, ici `test`, et une case par job. Cliquez sur le job `tests` pour lire son **log**, le journal de tout ce que le runner a fait :

| Partie du log | Ce qu'elle dit |
|---|---|
| `Preparing the "docker…" executor`, `Using docker image python:3.13-slim` | le runner prépare un conteneur à partir de l'image demandée |
| `Getting source from Git repository`, `Fetching changes` | il y récupère le code du commit |
| `$ python -m venv .venv`, puis les deux autres `$ …` | chaque ligne du `script`, précédée de `$`, suivie de ce qu'elle a affiché |
| `Collecting pytest==9.0.3`, `Downloading …`, `Successfully installed …` | pip télécharge pytest et ce dont il dépend |
| `3 passed` | pytest a trouvé et réussi les trois tests |
| `Job succeeded` | toutes les commandes ont réussi |

Notez la durée du job, en haut à droite du log : une bonne part est passée à préparer le conteneur et à télécharger les paquets. Le cache de l'étape 03 s'attaque au second point.

```acknowledge
J'ai lu le log du job tests jusqu'à Job succeeded
```

## 02.4 - Faire échouer un test

<!-- goal: test, observe -->

🧪 **Expérience.** Un pipeline sert surtout le jour où un test échoue. Changez la valeur attendue d'un test, puis publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && sed -i.bak 's/== "192.168.1.10"/== "192.168.1.11"/' test_ipconvert.py && rm test_ipconvert.py.bak && git commit -am "Casse un test, pour voir" && git push
```

`sed -i.bak 's/avant/après/'` remplace le texte dans le fichier ; `.bak` est la copie de sécurité que `sed` exige sous macOS, supprimée aussitôt.

Dans **Build > Pipelines**, le nouveau pipeline passe au rouge, **failed**. Le log du job se termine ainsi :

```text
test_ipconvert.py ..F                                                    [100%]

=================================== FAILURES ===================================
_________________________________ test_to_ipv4 _________________________________

    def test_to_ipv4():
>       assert ipconvert.to_ipv4("::ffff:192.168.1.10") == "192.168.1.11"
E       AssertionError: assert '192.168.1.10' == '192.168.1.11'
...
========================= 1 failed, 2 passed in 0.02s ==========================
ERROR: Job failed: exit code 1
```

pytest dit quel test a échoué, à quelle ligne, ce qu'il a obtenu et ce qui était attendu. Il rend le code de sortie `1`, la commande échoue, donc le job, donc le pipeline. GitLab vous envoie aussi un mail : un pipeline rouge se remarque sans qu'on aille le chercher.

Annulez le changement avec un nouveau commit, qui défait le précédent, et publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit HEAD && git push
```

Le pipeline suivant repasse au vert.

📖 [GitLab : Pipelines, View pipelines](https://docs.gitlab.com/ci/pipelines/#view-pipelines) · [pytest : How to use pytest, `assert`](https://docs.pytest.org/en/stable/how-to/assert.html)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/pipelines?ref=develop&status=failed&per_page=1" 2>/dev/null | grep -q '"id"' || { echo "Aucun pipeline rouge sur develop : le test cassé a-t-il été poussé ?"; exit 1; }
curl -fsS "$A/repository/commits?ref_name=develop&per_page=20" 2>/dev/null | grep -q '"title":"Revert ' || { echo "Pas de commit Revert sur develop : lancez git revert --no-edit HEAD, puis git push."; exit 1; }
S=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Vous avez vu un pipeline rouge, et le dernier pipeline de develop est revenu au vert." ;;
  failed) echo "Le dernier pipeline de develop est encore rouge : git revert --no-edit HEAD, puis git push."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```
