---
title: "02 - Un stage, un job"
description: "Écrire un .gitlab-ci.yml d'un seul job qui crée l'environnement virtuel, installe requirements.txt et lance pytest dans l'image python:3.13-slim ; lire le pipeline et le log du job ; faire échouer un test pour voir un pipeline rouge."
---

Un `.gitlab-ci.yml` décrit des **jobs**, des tâches qui lancent des commandes, rangés dans des **stages**, des étapes qui s'exécutent dans l'ordre. Ce premier pipeline n'a qu'un stage et qu'un job, qui fait tout. 02.1 est un **objectif** ; 02.2 et 02.3 sont des **expériences**.

## 02.1 - Écrire le pipeline

<!-- goal: configure, test -->

Quatre mots-clés suffisent :

| Mot-clé | Où | Rôle |
|---|---|---|
| `stages` | en haut du fichier | la liste ordonnée des stages du pipeline |
| `stage` | dans un job | le stage auquel le job appartient |
| `image` | dans un job, ou en haut du fichier pour tous | l'image Docker du conteneur où le job s'exécute |
| `script` | dans un job | la liste des commandes shell, lancées l'une après l'autre ; la première qui échoue arrête le job |

Tout ce qui n'est pas un mot-clé réservé, en haut du fichier, est un **job** : son nom est libre.

🚧 **À écrire** : créez `.gitlab-ci.yml` à la racine de `~/byte-layers/git/ci-python/ipconvert`, à partir de ce squelette.

```yaml
# TODO : la liste des stages, avec stages : un seul, nommé test

tests:
  # TODO : rattacher le job au stage test, avec stage
  # TODO : l'image du conteneur, avec image : python, en 3.13-slim
  script:
    # TODO : créer l'environnement virtuel .venv avec python -m venv
    # TODO : y installer requirements.txt avec le pip de .venv/bin
    # TODO : lancer les tests avec le pytest de .venv/bin
```

Les trois commandes du `script` sont celles de l'étape 01, une par ligne de la liste. Le fichier peut aussi s'écrire dans GitLab : **Build > Pipeline editor** ouvre un éditeur qui valide la syntaxe au fil de la frappe, et commite le fichier sur la branche choisie. Ici, écrivez-le dans votre clone : il suivra le même chemin que le reste du code.

📖 [GitLab : `stages`](https://docs.gitlab.com/ci/yaml/#stages) · [`stage`](https://docs.gitlab.com/ci/yaml/#stage) · [`image`](https://docs.gitlab.com/ci/yaml/#image) · [`script`](https://docs.gitlab.com/ci/yaml/#script)

```hint
La liste des stages s'écrit `stages:` puis `  - test`. Dans le job : `stage: test`, `image: python:3.13-slim`, puis sous `script:` trois lignes de liste, `- python -m venv .venv`, `- .venv/bin/pip install -r requirements.txt` et `- .venv/bin/pytest`.
```

Publiez le fichier sur `develop` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add .gitlab-ci.yml && git commit -m "Lance les tests à chaque push" && git push
```

Ce `git push` est le premier qui trouve un `.gitlab-ci.yml` : GitLab crée un pipeline aussitôt.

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

Le contrôle suivant attend la fin du pipeline de `develop` ; s'il tourne encore, relancez-le dans une minute.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=develop" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur develop : le git push a-t-il réussi ?"; exit 1; }
echo "$Y" | grep -q 'python:3.13' || { echo "Le job doit tourner dans l'image python:3.13-slim."; exit 1; }
echo "$Y" | grep -q 'pytest' || { echo "Le script ne lance pas pytest."; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le fichier est-il bien à la racine et nommé .gitlab-ci.yml ?"; exit 1; }
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Le pipeline de develop est vert." ;;
  failed) echo "Le pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job, et lisez la fin du log."; exit 1 ;;
  *) echo "Le pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 02.2 - Lire le pipeline et le log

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

## 02.3 - Faire échouer un test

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
