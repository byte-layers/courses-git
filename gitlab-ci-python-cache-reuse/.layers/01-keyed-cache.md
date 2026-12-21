---
title: "01 - Un cache qui suit les dépendances"
description: "Ouvrir la branche feat/cache, remplacer le cache global sans clé par un cache dont la clé est calculée sur requirements.txt, écrit par build-app et seulement lu par les tests, puis mesurer : premier pipeline, relance, changement de requirements.txt."
---

Le cache du lab [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline) n'a pas de clé : tous les pipelines partagent le même `.venv/`, quelles que soient les dépendances, et chaque job le réécrit en finissant. 01.1 est un **support** ; 01.2 est un **objectif** ; 01.3 est une **expérience**.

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

Puis posez sur `develop` le pipeline obtenu à la fin du lab 3, tiré du dépôt du cours :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop
curl -fsSL https://raw.githubusercontent.com/byte-layers/courses-git/refs/tags/gitlab-ci-python-rules-dag/v2/gitlab-ci-python-rules-dag/kit/solutions/03/.gitlab-ci.yml -o .gitlab-ci.yml
echo 'FROM python:3.13-slim' > Dockerfile
git add . && git commit -m "Pipeline : règles et DAG" && git push
```

Protégez `develop`, comme `main` l'est déjà : **Settings > Repository**, dépliez **Branch rules**, puis **Add branch rule > Branch name or pattern** ; choisissez `develop` dans la liste, puis **Create branch rule**.

Lancez ensuite la commande ci-dessous.

</details>

<details>
<summary>Plusieurs sur la même connexion ? **Créer un token**</summary>

Les vérifications lisent votre projet sur GitLab. Sans token, GitLab accepte 60 lectures par heure pour une même connexion internet. Ce lab en fait une cinquantaine, et chaque relance en ajoute. Seul, vous pouvez déjà l'atteindre en relançant souvent. En salle, tout le monde partage la même connexion et la limite arrive vite.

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

Partez de `develop` à jour, créez `feat/cache`, et retirez les attentes de 20 secondes du lab précédent, qui ne servaient qu'à la mesure :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git switch -c feat/cache && sed -i.bak '/sleep 20/d' .gitlab-ci.yml && rm .gitlab-ci.yml.bak && git commit -am "Retire les attentes de mesure" && git push -u origin feat/cache
```

`sed -i.bak '/sleep 20/d'` supprime du fichier chaque ligne qui contient `sleep 20` ; `.bak` est la copie de sécurité qu'exige `sed` sous macOS, effacée aussitôt.

Ouvrez une merge request de `feat/cache` vers **`develop`**, titre `Cache à clé et factorisation`.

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
M=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/cache" 2>/dev/null)
echo "$M" | grep -q '"iid"' || { echo "Aucune merge request ouverte depuis feat/cache."; exit 1; }
echo "$M" | grep -q '"target_branch":"develop"' || { echo "La merge request de feat/cache doit viser develop."; exit 1; }
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null | grep -q 'sleep 20' && { echo "Le fichier de feat/cache contient encore sleep 20."; exit 1; }
echo "feat/cache a sa merge request ouverte vers develop."
```

## 01.2 - Une clé tirée de requirements.txt

<!-- goal: configure -->

Une **clé de cache** donne un nom à chaque cache. Avec **`key:files`**, GitLab calcule ce nom à partir du contenu des fichiers listés : tant que `requirements.txt` ne change pas, la clé est la même et le cache est réutilisé ; dès qu'une ligne change, la clé change, et le cache repart de zéro. Un `.venv/` construit pour d'autres dépendances n'est jamais servi.

La **`policy`** dit ce que le job fait du cache : `pull-push`, la valeur par défaut, le restaure au début et le réécrit à la fin ; `pull` le restaure seulement. Seul `build-app` installe : lui seul doit écrire. Les tests ne font que lire, ce qui leur épargne l'envoi d'une archive inchangée.

🚧 **À écrire** : dans `.gitlab-ci.yml`, supprimez le bloc `cache` global, puis donnez un cache à `build-app` et à `unit-test-job`, à partir de ce squelette.

```yaml
build-app:
  # … stage et script inchangés
  cache:
    # TODO : une clé calculée sur requirements.txt, avec key et files
    # TODO : le dossier .venv/, avec paths
    # TODO : restaurer puis réécrire le cache, avec policy

unit-test-job:
  # … stage, needs, script et rules inchangés
  cache:
    # TODO : la même clé et le même chemin que build-app
    # TODO : restaurer seulement, avec policy
```

📖 [GitLab : `cache:key:files`](https://docs.gitlab.com/ci/yaml/#cachekeyfiles) · [`cache:policy`](https://docs.gitlab.com/ci/yaml/#cachepolicy)

```hint
Dans chaque job : `cache:`, puis `key:` avec `files:` et la ligne `- requirements.txt`, puis `paths:` avec `- .venv/`, puis `policy: pull-push` dans `build-app` et `policy: pull` dans `unit-test-job`.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Cache à clé sur requirements.txt" && git push
```

````solution
`.gitlab-ci.yml`, les deux jobs :

```yaml
build-app:
  stage: build
  cache:
    key:
      files:
        - requirements.txt
    paths:
      - .venv/
    policy: pull-push
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt

unit-test-job:
  stage: test
  needs: [build-app]
  cache:
    key:
      files:
        - requirements.txt
    paths:
      - .venv/
    policy: pull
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
echo "$Y" | grep -q '^cache:' && { echo "Le cache global est encore là : chaque job déclare le sien."; exit 1; }
[ "$(echo "$Y" | grep -c 'requirements.txt$')" -ge 2 ] || { echo "Les deux jobs doivent avoir une clé files sur requirements.txt."; exit 1; }
echo "$Y" | grep -q 'policy: pull-push' && echo "$Y" | grep -q 'policy: pull$' || { echo "build-app doit avoir policy: pull-push, et unit-test-job policy: pull."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Fcache" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
S=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{[^}]*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Le cache a une clé, et le pipeline est vert." ;;
  failed) echo "Le dernier pipeline a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le dernier pipeline est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 01.3 - Mesurer ce que la clé fait gagner

<!-- goal: measure, observe -->

🧪 **Expérience.** Trois pipelines, trois comportements du cache. Pour chacun, ouvrez le log de `build-app` et notez sa durée.

**Le premier**, celui que vous venez de lancer. La clé est neuve, aucun cache ne porte ce nom :

```text
Checking cache for 0_requirements-abf89be3dc1a6cebc6db21f957620deaf1ae1aba-protected...
WARNING: Cache file does not exist
...
Successfully installed iniconfig-2.3.1 packaging-26.4 pluggy-1.7.0 pygments-2.21.0 pytest-9.0.3
Creating cache 0_requirements-abf89be3dc1a6cebc6db21f957620deaf1ae1aba-protected...
```

Le nom de la clé contient l'empreinte de `requirements.txt` : la vôtre sera différente si votre fichier diffère d'un caractère. Le suffixe final sépare les caches des pipelines qui ont accès aux ressources protégées du projet de ceux qui n'y ont pas accès : selon votre rôle et la branche, vous lirez `-protected` ou `-non_protected`. `unit-test-job` n'est pas dans ce pipeline : la merge request ne change encore aucun fichier Python ni `requirements.txt`, sa règle `changes` du lab précédent le laisse dehors.

**Le deuxième** : relancez sans rien changer, avec un commit vide.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit --allow-empty -m "Relance, sans changement" && git push
```

Le log de `build-app` restaure le cache, et `pip` ne télécharge plus rien :

```text
Successfully extracted cache
...
Requirement already satisfied: pytest==9.0.3 in ./.venv/lib/python3.13/site-packages (from -r requirements.txt (line 1))
```

**Le troisième** : changez `requirements.txt`, sans toucher aux dépendances, en ajoutant un commentaire en première ligne.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && printf '# Outils de test\n%s\n' "$(cat requirements.txt)" > requirements.txt && git commit -am "Commente requirements.txt" && git push
```

| Morceau | Rôle |
|---|---|
| `"$(cat requirements.txt)"` | le contenu actuel du fichier, lu avant d'être écrasé |
| `printf '# Outils de test\n%s\n' …` | écrit la ligne de commentaire, puis ce contenu à la place de `%s` |
| `> requirements.txt` | remplace le fichier par ce qu'écrit `printf` |

Le nom du cache change, `build-app` réinstalle tout, comme au premier pipeline. La clé suit le **contenu** du fichier, pas le sens des lignes : un commentaire suffit à l'invalider. Comme `requirements.txt` a changé, `unit-test-job` revient aussi dans le pipeline.

Comparez vos trois durées de `build-app`. Sur un projet qui a une seule dépendance, l'écart est de quelques secondes ; sur un vrai projet, avec des dizaines de paquets à télécharger et parfois à compiler, il se compte en minutes, à chaque pipeline.

> ⚖️ Deux réglages complètent la clé. **`fallback_keys`** donne une liste de clés de secours, essayées dans l'ordre quand la clé exacte n'a pas de cache : on repart d'un cache proche plutôt que de rien. **`key:prefix`** ajoute un préfixe au nom calculé ; changer ce préfixe, par exemple par une variable, invalide tous les caches sans toucher aux fichiers. La documentation de GitLab propose aussi, pour Python, de garder en cache le dossier de téléchargements de pip, `PIP_CACHE_DIR`, plutôt que l'environnement entier. 📖 [`cache:fallback_keys`](https://docs.gitlab.com/ci/yaml/#cachefallback_keys) · [`cache:key:prefix`](https://docs.gitlab.com/ci/yaml/#cachekeyprefix) · [Caching examples : Python](https://docs.gitlab.com/ci/caching/examples/#python)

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
R=$(curl -fsS "$A/repository/files/requirements.txt/raw?ref=feat%2Fcache" 2>/dev/null)
echo "$R" | grep -q '^#' || { echo "requirements.txt de feat/cache n'a pas de ligne de commentaire."; exit 1; }
echo "$R" | grep -q '^pytest==' || { echo "requirements.txt de feat/cache a perdu la ligne de pytest."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/cache" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
N=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | wc -l | tr -d ' ')
[ "$N" -ge 3 ] || { echo "La merge request n'a que $N pipelines : il en faut trois, clé neuve, relance, puis requirements.txt modifié."; exit 1; }
echo "Trois pipelines : cache créé, cache réutilisé, puis nouvelle clé."
```
