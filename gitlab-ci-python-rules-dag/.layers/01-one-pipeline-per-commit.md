---
title: "01 - Un seul pipeline par commit"
description: "Ouvrir une merge request vers develop, compter les pipelines qu'un push déclenche, puis corriger un bloc workflow:rules qui ne fait pas ce qu'il annonce."
---

GitLab connaît plusieurs sortes de pipelines. Un **pipeline de branche** part d'un push sur une branche. Un **pipeline de merge request** appartient à une merge request ouverte, et s'affiche sur sa page. Vous allez voir ce qui se passe quand un même push concerne les deux.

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

<details>
<summary>Plusieurs sur la même connexion ? **Créer un token**</summary>

Les vérifications lisent votre projet sur GitLab. Sans token, GitLab accepte 60 lectures par heure pour une même connexion internet. Ce lab en fait une quarantaine, et chaque relance en ajoute. Seul, cela suffit en général. En salle, tout le monde partage la même connexion : deux personnes qui avancent dans la même heure peuvent déjà atteindre la limite.

Un token personnel remplace cette limite par celle de votre compte, bien plus large : GitLab compte alors vos lectures sur votre compte, pas sur la connexion. Il ne sert qu'aux vérifications ; le reste du lab ne change pas. Si vous poussez en HTTPS avec un token, créez-en un second : celui-ci ne doit que lire.

Si vous avez gardé le token d'un lab précédent, le fichier existe déjà : il n'y a rien à faire.

Sur GitLab, cliquez sur votre avatar, **Edit profile**, puis **Access > Personal access tokens** dans le menu de gauche. Choisissez **Generate token > Legacy token**. Nommez-le `byte-layers`, gardez la date d'expiration proposée, et cochez la seule portée **read_api**, en lecture seule. Cliquez sur **Generate token**, puis copiez le token affiché.

📖 [Personal access tokens, Create a personal access token](https://docs.gitlab.com/user/profile/personal_access_tokens/#create-a-personal-access-token)

Enregistrez-le : lancez la commande, collez le token (sous Git Bash, clic droit ou Maj+Inser), puis appuyez sur Entrée. Rien ne s'affiche.

```exec
read -rs T && mkdir -p ~/byte-layers/git/ci-python && (umask 077; printf '%s' "$T" > ~/byte-layers/git/ci-python/.jeton-gitlab); unset T
```

> 🔍 **Comprendre la commande** : `read -rs T` lit une ligne au clavier sans l'afficher, dans la variable `T`. `printf` l'écrit dans `.jeton-gitlab`, à côté du clone et non dedans : Git ne peut pas le publier. Sous macOS et Linux, `umask 077` crée ce fichier lisible par vous seul ; sous Windows, votre dossier personnel est déjà protégé. `unset T` efface la variable.

Les vérifications l'utilisent dès que ce fichier existe, si l'adresse du projet est en HTTPS ou en SSH.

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
curl -fsS "$A/repository/branches/feat%2Frules" >/dev/null 2>&1 || { echo "La branche feat/rules n'est pas sur GitLab."; exit 1; }
M=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null)
echo "$M" | grep -q '"iid"' || { echo "Aucune merge request ouverte depuis feat/rules."; exit 1; }
echo "$M" | grep -q '"target_branch":"develop"' || { echo "La merge request de feat/rules doit viser develop, pas main : modifiez sa branche cible (Edit)."; exit 1; }
echo "feat/rules a sa merge request ouverte vers develop."
```

## 01.2 - Compter les pipelines d'un commit

<!-- goal: observe -->

Pour l'instant, aucun job du fichier ne parle de merge request : un push sur `feat/rules` ne lance qu'un pipeline de branche. Ajoutez à la fin de `.gitlab-ci.yml` ce job, que sa règle réserve aux pipelines de merge request :

```yaml
mr-check:
  stage: test
  script:
    - echo "pipeline de merge request"
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
```

```quiz
title: "Avant de publier"
questions:
  - prompt: "Vous allez pousser un seul commit sur feat/rules, qui a une merge request ouverte. Combien de pipelines vont partir ?"
    answers:
      - "Aucun : mr-check attend la fusion"
      - "Un, avec les trois jobs"
      - "Deux, pour le même commit"
    correct: 3
    explanation: "Publiez et comptez : la réponse est dans Build > Pipelines."
```

Publiez ce changement, en un commit et un push :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Ajoute un job de merge request" && git push
```

🧪 Ouvrez **Build > Pipelines**. Deux lignes portent le même commit, l'une étiquetée **branch**, l'autre **merge request**. Ouvrez chacune et regardez ses jobs.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Où se trouvent les jobs ?"
    answers:
      - "Les trois jobs sont dans les deux pipelines"
      - "mr-check dans le pipeline de merge request, build-app et unit-test-job dans celui de branche"
      - "Les trois jobs sont dans le pipeline de merge request, l'autre est vide"
    correct: 2
    explanation: "Un job sans rules n'entre pas dans un pipeline de merge request, tant que le fichier n'a pas de bloc workflow:rules. Le résultat d'un commit est donc coupé en deux : il faut ouvrir deux pipelines pour le connaître."
```

## 01.3 - Corriger un workflow:rules qui laisse passer le doublon

<!-- goal: review, configure, observe -->

Le bloc **`workflow:rules`**, en haut du fichier, décide si un pipeline a le droit d'exister. GitLab lit ses règles dans l'ordre et s'arrête à la **première** qui correspond : sans `when`, le pipeline existe ; avec `when: never`, il est refusé. Si aucune règle ne correspond, il n'y a pas de pipeline.

Les règles s'écrivent avec des **variables prédéfinies**, que GitLab remplit pour chaque pipeline :

| Variable | Ce qu'elle contient |
|---|---|
| `CI_PIPELINE_SOURCE` | l'origine du pipeline : `push`, `merge_request_event`, `web` (bouton **New pipeline**)… |
| `CI_COMMIT_BRANCH` | la branche, pour un pipeline de branche ; vide dans un pipeline de merge request |
| `CI_DEFAULT_BRANCH` | la branche par défaut du projet, ici `main` |
| `CI_OPEN_MERGE_REQUESTS` | les merge requests ouvertes depuis cette branche ; vide s'il n'y en a pas |

Une variable seule, comme `if: $CI_COMMIT_BRANCH`, est vraie quand elle n'est pas vide.

Voici une proposition qui doit ne garder que le pipeline de merge request. Elle a **un défaut**, que GitLab ne signalera pas. Collez-la telle quelle en tête de `.gitlab-ci.yml` :

```yaml
workflow:
  rules:
    # un pipeline de merge request : on le lance
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    # un push sur la branche par défaut : on le lance
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    # un push sur une autre branche : on le lance
    - if: $CI_COMMIT_BRANCH
    # un push sur une branche qui a une merge request ouverte : refusé
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
```

Publiez la proposition sans la corriger, pour voir ce qu'elle fait :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Un seul pipeline par commit" && git push
```

🧪 Le fichier est accepté et tout passe au vert. Pourtant **Build > Pipelines** montre encore deux pipelines pour ce commit, et c'est pire qu'avant : avec `workflow:rules`, les jobs sans `rules` entrent aussi dans le pipeline de merge request. `build-app` et `unit-test-job` tournent maintenant deux fois.

🚧 **À corriger** : trouvez pourquoi le pipeline de branche n'est pas refusé, et corrigez le bloc. Une branche **sans** merge request doit garder son pipeline de branche.

Pour chercher, prenez un push sur `feat/rules` et lisez les règles de haut en bas, comme GitLab : laquelle correspond la première ?

Le job `mr-check` a fini de servir : supprimez-le du fichier.

📖 [GitLab : `workflow:rules`](https://docs.gitlab.com/ci/yaml/#workflowrules) · [Switch between branch pipelines and merge request pipelines](https://docs.gitlab.com/ci/yaml/workflow/#switch-between-branch-pipelines-and-merge-request-pipelines)

```hint
Les quatre règles sont justes, c'est leur ordre qui ne l'est pas. Une règle placée après une autre qui correspond toujours avant elle n'est jamais lue.
```

````solution
Pour un push sur `feat/rules`, la troisième règle, `if: $CI_COMMIT_BRANCH`, correspond toujours : GitLab s'arrête là et ne lit jamais celle qui refuse. Le cas particulier passe avant le cas général.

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

Publiez la correction, puis comptez de nouveau les pipelines du dernier commit :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Refuse le pipeline de branche en double" && git push
```

Le nouveau commit n'a plus qu'un pipeline, étiqueté **merge request**.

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
echo "$Y" | grep -q '^workflow:' || { echo "Le bloc workflow manque en tête de .gitlab-ci.yml."; exit 1; }
echo "$Y" | grep -q '^mr-check:' && { echo "Le job mr-check est encore dans le fichier : retirez-le."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
job workflow | grep -qE '(if: *\$CI_COMMIT_BRANCH|- *when: *always) *$' || { echo "Aucune règle générale trouvée : une branche sans merge request doit garder son pipeline, avec if: \$CI_COMMIT_BRANCH."; exit 1; }
L=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null)
N=$(echo "$L" | grep -o '"source":"[a-z_]*"' | wc -l | tr -d ' ')
[ "$N" = "1" ] || { echo "Le dernier commit de feat/rules a $N pipeline(s) au lieu d'un seul : quelle règle correspond la première pour un push sur feat/rules ?"; exit 1; }
echo "$L" | grep -q '"source":"merge_request_event"' || { echo "Il reste le pipeline de branche : c'est celui de la merge request qu'il faut garder."; exit 1; }
echo "Un seul pipeline pour le dernier commit, celui de la merge request."
```

> ⚖️ Ces règles ne prévoient pas les **tags** Git : pousser un tag ne lance aucun pipeline. Un projet qui livre par tag ajoute une règle `if: $CI_COMMIT_TAG`. 📖 [GitLab : variables prédéfinies](https://docs.gitlab.com/ci/variables/predefined_variables/)
