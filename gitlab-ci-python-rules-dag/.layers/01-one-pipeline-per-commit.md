---
title: "01 - Un seul pipeline par commit"
description: "Créer la branche feat/rules et sa merge request vers develop, comprendre pourquoi GitLab peut lancer deux pipelines pour un même commit, puis l'en empêcher avec les quatre règles de workflow:rules."
---

GitLab connaît plusieurs sortes de pipelines. Un **pipeline de branche** part d'un push sur une branche. Un **pipeline de merge request** part d'un push sur la branche source d'une merge request ouverte, et s'affiche dans la merge request. Cette étape les règle une fois pour toutes. 01.1 et 01.2 sont des **supports** ; 01.3 est un **objectif**.

## 01.1 - Ouvrir la branche et sa merge request

<details>
<summary>Vous arrivez sans le lab précédent ? **Récupérer le projet**</summary>

Ces commandes recréent le projet `ipconvert` dans l'état où le lab précédent le laisse.

Créez sur GitLab un projet **public** nommé `ipconvert`, avec **Initialize repository with a README** coché, et une
issue intitulée `Tester automatiquement à chaque push`.

Créez le dossier de travail :

```exec
mkdir -p ~/byte-layers/git/ci-python
```

Enregistrez l'adresse de clonage du projet (bouton **Code**) : copiez cette ligne dans un terminal en remplaçant l'exemple par votre adresse. Les vérifications des labs lisent ce fichier.

```bash
echo 'git@gitlab.com:ci-python-demo/ipconvert.git' > ~/byte-layers/git/ci-python/url
```

Clonez le projet dans le dossier de travail :

```exec
cd ~/byte-layers/git/ci-python && git clone "$(cat url)" ipconvert
```

> 🔍 **Comprendre la commande** : `$(cat url)` est remplacé, avant que `git clone` ne s'exécute, par le contenu du fichier `url`, l'adresse que vous venez d'enregistrer.

Écrivez `ipconvert.py`, le convertisseur que les tests vérifient :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat > ipconvert.py <<'EOF'
"""Petit convertisseur d'adresses IP, pour l'exemple."""
import ipaddress


def to_ipv6(ipv4):
    """192.168.1.10 -> ::ffff:192.168.1.10 (IPv4 notée en IPv6)"""
    return str(ipaddress.IPv6Address(f"::ffff:{ipaddress.IPv4Address(ipv4)}"))


def to_ipv4(ipv6):
    """::ffff:192.168.1.10 -> 192.168.1.10"""
    return str(ipaddress.IPv6Address(ipv6).ipv4_mapped)
EOF
```

> 🔍 **Comprendre la commande** : `cat > ipconvert.py <<'EOF'` écrit dans `ipconvert.py` toutes les lignes qui suivent, jusqu'à la ligne `EOF`. Les guillemets autour de `EOF` empêchent le shell d'interpréter le contenu. Les deux commandes suivantes écrivent leurs fichiers de la même façon.

Écrivez `test_ipconvert.py`, les trois tests que lance `pytest` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat > test_ipconvert.py <<'EOF'
import pytest

import ipconvert


def test_to_ipv6():
    assert ipconvert.to_ipv6("192.168.1.10") == "::ffff:192.168.1.10"


def test_refuse_une_adresse_invalide():
    with pytest.raises(ValueError):
        ipconvert.to_ipv6("999.1.1.1")


def test_to_ipv4():
    assert ipconvert.to_ipv4("::ffff:192.168.1.10") == "192.168.1.10"
EOF
```

Écrivez `requirements.txt`, la seule dépendance du projet, `pytest` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo 'pytest==9.0.3' > requirements.txt
```

Écrivez `.gitignore`, pour que l'environnement virtuel et les caches ne soient pas versionnés :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && printf '.venv/\n__pycache__/\n.pytest_cache/\nnotes.txt\n' > .gitignore
```

Publiez ces quatre fichiers sur `main`, en un commit :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add . && git commit -m "Ajoute le convertisseur et ses tests" && git push
```

Créez `develop` à partir de `main` (`git switch -c`), puis publiez-la sur GitLab (`git push -u`) :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch -c develop && git push -u origin develop
```

Puis posez sur `develop` le pipeline obtenu à la fin du lab 2 :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop
cat > .gitlab-ci.yml <<'EOF'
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
EOF
git add .gitlab-ci.yml && git commit -m "Pipeline en deux stages avec cache" && git push
```

Protégez `develop`, comme `main` l'est déjà : **Settings > Repository**, dépliez **Branch rules**, puis **Add branch rule > Branch name or pattern** ; choisissez `develop` dans la liste, puis **Create branch rule**.

Lancez ensuite la commande ci-dessous.

</details>

Partez de `develop` à jour, créez la branche `feat/rules` et publiez-la :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git switch -c feat/rules && git push -u origin feat/rules
```

Ouvrez ensuite une merge request de `feat/rules` vers **`develop`** : **Code > Merge requests**, **New merge request**, source `feat/rules`, cible `develop`, titre `Décider quand les jobs tournent`, puis **Create merge request**. Attention à la cible : GitLab propose `main`, la branche par défaut.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/branches/feat%2Frules" >/dev/null 2>&1 || { echo "La branche feat/rules n'est pas sur GitLab."; exit 1; }
M=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null)
echo "$M" | grep -q '"iid"' || { echo "Aucune merge request ouverte depuis feat/rules."; exit 1; }
echo "$M" | grep -q '"target_branch":"develop"' || { echo "La merge request de feat/rules doit viser develop, pas main : modifiez sa branche cible (Edit)."; exit 1; }
echo "feat/rules a sa merge request ouverte vers develop."
```

## 01.2 - Deux pipelines pour un commit

Pour l'instant, aucun job de votre fichier ne parle de merge request : GitLab ne lance que des pipelines de branche, et la merge request affiche celui de sa branche source. Tout change dès qu'un job a une règle qui vise les merge requests, comme celle de l'étape 02 : GitLab lance alors, pour **chaque** push sur `feat/rules`, un pipeline de branche **et** un pipeline de merge request, pour le même commit. Les deux font le même travail, et vous payez deux fois les minutes de runner.

Si vous voulez le voir, ajoutez provisoirement ce job à la fin de `.gitlab-ci.yml`, publiez, puis ouvrez **Build > Pipelines** : deux lignes portent le même commit, l'une étiquetée **branch**, l'autre **merge request**.

```yaml
mr-check:
  stage: test
  script:
    - echo "pipeline de merge request"
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
```

Retirez ensuite ce job avant de continuer. 📖 [GitLab : Avoid duplicate pipelines](https://docs.gitlab.com/ci/jobs/job_rules/#avoid-duplicate-pipelines)

```acknowledge
J'ai compris d'où vient le doublon : un pipeline de branche et un pipeline de merge request pour le même commit
```

## 01.3 - Un seul pipeline avec workflow:rules

<!-- goal: configure, observe -->

Le bloc **`workflow:rules`**, en haut du fichier, décide si un pipeline a le droit d'exister. GitLab lit ses règles dans l'ordre et s'arrête à la **première** qui correspond : sans `when`, elle laisse le pipeline exister ; avec `when: never`, elle l'interdit. Si aucune ne correspond, pas de pipeline.

Les règles s'écrivent avec des **variables prédéfinies**, que GitLab remplit pour chaque pipeline :

| Variable | Ce qu'elle contient |
|---|---|
| `CI_PIPELINE_SOURCE` | l'origine du pipeline : `push`, `merge_request_event`, `web` (bouton **Run pipeline**)… |
| `CI_COMMIT_BRANCH` | la branche, pour un pipeline de branche ; vide dans un pipeline de merge request |
| `CI_DEFAULT_BRANCH` | la branche par défaut du projet, ici `main` |
| `CI_OPEN_MERGE_REQUESTS` | les merge requests ouvertes depuis cette branche ; vide s'il n'y en a pas |

🚧 **À écrire** : ajoutez ce bloc en tête de `.gitlab-ci.yml`, et complétez la troisième règle.

```yaml
workflow:
  rules:
    # 1) un pipeline de merge request : on le lance
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    # 2) un push sur la branche par défaut : on le lance
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    # TODO : 3) un push sur une branche qui a une merge request ouverte :
    #        pas de pipeline de branche ; un if qui teste CI_COMMIT_BRANCH
    #        et CI_OPEN_MERGE_REQUESTS (opérateur &&), avec when: never
    # 4) un push sur une autre branche : on le lance
    - if: $CI_COMMIT_BRANCH
```

📖 [GitLab : `workflow:rules`](https://docs.gitlab.com/ci/yaml/#workflowrules) · [`rules:if`, expressions et `&&`](https://docs.gitlab.com/ci/jobs/job_rules/#cicd-variable-expressions) · [Predefined CI/CD variables](https://docs.gitlab.com/ci/variables/predefined_variables/)

```hint
Deux lignes : `- if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS`, puis, alignée sous `if`, `when: never`. Une variable seule dans une expression est vraie si elle n'est pas vide.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Un seul pipeline par commit" && git push
```

Dans **Build > Pipelines**, le nouveau commit n'a qu'un pipeline, étiqueté **merge request** : la règle 3 a refusé le pipeline de branche, puisque `feat/rules` a une merge request ouverte, et la règle 1 a laissé passer celui de la merge request. Sur `develop` ou sur une branche sans merge request, la règle 4 lance le pipeline de branche comme avant ; sur `main`, la règle 2.

> ⚖️ Ces quatre règles sont celles que GitLab recommande pour passer des pipelines de branche aux pipelines de merge request sans doublon ; GitLab les fournit aussi en modèle prêt à inclure, `Workflows/MergeRequest-Pipelines.gitlab-ci.yml`. 📖 [Switch between branch pipelines and merge request pipelines](https://docs.gitlab.com/ci/yaml/workflow/#switch-between-branch-pipelines-and-merge-request-pipelines)

````solution
`.gitlab-ci.yml` :

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH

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
echo "$Y" | grep -q 'CI_OPEN_MERGE_REQUESTS' || { echo "La règle 3 de workflow:rules manque."; exit 1; }
echo "$Y" | grep -q 'when: never' || { echo "La règle 3 doit finir par when: never."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
L=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null)
N=$(echo "$L" | grep -o '"source":"[a-z_]*"' | wc -l | tr -d ' ')
[ "$N" = "1" ] || { echo "Le dernier commit de feat/rules a $N pipelines au lieu d'un seul."; exit 1; }
echo "$L" | grep -q '"source":"merge_request_event"' || { echo "Le pipeline du dernier commit n'est pas un pipeline de merge request : la merge request est-elle ouverte ?"; exit 1; }
echo "Un seul pipeline pour le dernier commit, celui de la merge request."
```
