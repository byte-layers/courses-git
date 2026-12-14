---
title: "01 - Reprendre le projet"
description: "Repartir du projet ipconvert sur la branche develop, ou le recréer avec les commandes du pli « Récupérer le projet »."
---

## 01.1 - Reprendre le projet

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

Protégez `develop`, comme `main` l'est déjà : **Settings > Repository**, dépliez **Branch rules**, puis **Add branch rule > Branch name or pattern** ; choisissez `develop` dans la liste, puis **Create branch rule**.

Lancez ensuite la commande ci-dessous.

</details>

Si vous avez fait le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), placez-vous sur `develop` et récupérez la fusion faite sur GitLab :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git log --oneline -3
```

Dans les deux cas, vous êtes maintenant sur `develop`, avec le même code que `main`.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/requirements.txt?ref=develop" >/dev/null 2>&1 || { echo "develop n'a pas requirements.txt sur GitLab : dépliez « Récupérer le projet » en 01.1."; exit 1; }
B=$(cd ~/byte-layers/git/ci-python/ipconvert 2>/dev/null && git branch --show-current)
[ "$B" = "develop" ] || { echo "Votre clone n'est pas sur develop (branche actuelle : ${B:-aucun clone}) : git switch develop."; exit 1; }
echo "Le projet est prêt, votre clone est sur develop."
```
