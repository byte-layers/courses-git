# Rattrapage : reprendre un lab du stack « Les essentiels de la CI pour les pipelines GitLab »

Chaque lab du stack repart du projet `ipconvert` tel que le précédent l'a laissé. Si vous arrivez sans avoir fait le
lab précédent, recréez cet état ici, puis revenez au lab. Les rattrapages s'enchaînent : pour le lab 4, jouez celui du
lab 2, puis celui du lab 4.

Les labs, dans l'ordre : 1 [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), 2 [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), 3 [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag), 4 [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse), 5 [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security).

Il vous faut Git, un compte GitLab (gitlab.com ou une instance à vous) et `curl`.

## Lab 2

Pour [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), sans le lab
[Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup).

Créez sur GitLab un projet **public** nommé `ipconvert`, avec **Initialize repository with a README** coché, et une
issue intitulée `Tester automatiquement à chaque push`.

Créez le dossier de travail :

```bash
mkdir -p ~/byte-layers/git/ci-python
```

Enregistrez l'adresse de clonage du projet (bouton **Code**), en remplaçant l'exemple : les vérifications des labs lisent ce fichier.

```bash
echo 'git@gitlab.com:ci-python-demo/ipconvert.git' > ~/byte-layers/git/ci-python/url
```

Clonez le projet :

```bash
cd ~/byte-layers/git/ci-python && git clone "$(cat url)" ipconvert
```

Écrivez le script :

```bash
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

Écrivez ses tests :

```bash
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

Écrivez `requirements.txt` :

```bash
cd ~/byte-layers/git/ci-python/ipconvert && echo 'pytest==9.0.3' > requirements.txt
```

Écrivez `.gitignore` :

```bash
cd ~/byte-layers/git/ci-python/ipconvert && printf '.venv/\n__pycache__/\n.pytest_cache/\nnotes.txt\n' > .gitignore
```

Publiez sur `main` :

```bash
cd ~/byte-layers/git/ci-python/ipconvert && git add . && git commit -m "Ajoute le convertisseur et ses tests" && git push
```

Créez et publiez `develop` :

```bash
cd ~/byte-layers/git/ci-python/ipconvert && git switch -c develop && git push -u origin develop
```

Vous êtes sur `develop`, avec le même code que `main`. Si vous rattrapez le lab 2, revenez-y. Si vous rattrapez un lab suivant, continuez à sa section : [Lab 3](#lab-3), [Lab 4](#lab-4) ou [Lab 5](#lab-5).

## Lab 3

Pour [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag), sans le lab
[GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline) : jouez d'abord
le [rattrapage du lab 2](#lab-2), puis ce bloc, qui pose sur `develop` le pipeline obtenu à la fin de ce lab.

```bash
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

Revenez au lab et lancez la commande de son étape 01.1.
## Lab 4

Pour [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse), sans le
lab [Décider quand un job tourne](https://byte-layers.com/fr/labs/gitlab-ci-python-rules-dag) : jouez d'abord le
[rattrapage du lab 2](#lab-2), puis ce bloc, qui pose sur `develop` le pipeline obtenu à la fin de ce lab, tiré de ce
dépôt.

```bash
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop
curl -fsSL https://raw.githubusercontent.com/byte-layers/courses-git/refs/tags/gitlab-ci-python-rules-dag/v2/gitlab-ci-python-rules-dag/kit/solutions/03/.gitlab-ci.yml -o .gitlab-ci.yml
echo 'FROM python:3.13-slim' > Dockerfile
git add . && git commit -m "Pipeline : règles et DAG" && git push
```

Revenez au lab et lancez la commande de son étape 01.1.
## Lab 5

Pour [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security), sans le lab
[Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) : jouez
d'abord le [rattrapage du lab 2](#lab-2), puis ce bloc, qui pose sur `develop` le pipeline obtenu à la fin de ce lab,
tiré de ce dépôt.

```bash
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && mkdir -p .gitlab/ci
B=https://raw.githubusercontent.com/byte-layers/courses-git/main/gitlab-ci-python-cache-reuse/kit/solutions/04
curl -fsSL "$B/.gitlab-ci.yml" -o .gitlab-ci.yml
curl -fsSL "$B/.gitlab/ci/test.yml" -o .gitlab/ci/test.yml
echo 'FROM python:3.13-slim' > Dockerfile
git add . && git commit -m "Pipeline : cache et factorisation" && git push
```

Revenez au lab et lancez la commande de son étape 01.1.
