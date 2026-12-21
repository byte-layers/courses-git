---
title: "02 - Cloner le projet et publier le script"
description: "Cloner ipconvert, y ajouter le script, ses tests, requirements.txt et un .gitignore, publier le premier commit sur main, puis constater qu'un fichier ignoré ne part pas sur GitLab."
---

Le projet n'a pour l'instant qu'un README. Vous y ajoutez le script et ses tests, en local, puis vous les publiez. 02.1 est un **objectif** ; 02.2 est une **expérience**.

## 02.1 - Cloner et publier le code

<!-- goal: create -->

Clonez le projet dans `~/byte-layers/git/ci-python` :

```exec
cd ~/byte-layers/git/ci-python && git clone "$(cat url)" ipconvert
```

> 🔍 **Comprendre la commande**
>
> | Morceau | Rôle |
> |---|---|
> | `cd ~/byte-layers/git/ci-python` | se place dans le dossier du lab |
> | `&&` | lance la suite seulement si la commande précédente a réussi |
> | `"$(cat url)"` | remplacé par le contenu du fichier `url`, l'adresse enregistrée à l'étape 01 |
> | `git clone … ipconvert` | clone le projet dans un dossier `ipconvert` |

Créez d'abord le script en lançant le bloc : `ipconvert.py`, avec une fonction `to_ipv6` qui écrit une IPv4 en notation IPv6 :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat > ipconvert.py <<'EOF'
"""Petit convertisseur d'adresses IP, pour l'exemple."""
import ipaddress


def to_ipv6(ipv4):
    """192.168.1.10 -> ::ffff:192.168.1.10 (IPv4 notée en IPv6)"""
    return str(ipaddress.IPv6Address(f"::ffff:{ipaddress.IPv4Address(ipv4)}"))
EOF
```

> 🔍 **Comprendre la commande**
>
> | Morceau | Rôle |
> |---|---|
> | `cd ~/byte-layers/git/ci-python/ipconvert &&` | se place dans le clone, puis lance la suite si cela a réussi |
> | `cat > ipconvert.py` | écrit ce que `cat` reçoit dans `ipconvert.py`, en le créant ou en le remplaçant |
> | `<<'EOF'` … `EOF` | donne à `cat` toutes les lignes jusqu'au `EOF` suivant ; les guillemets autour de `'EOF'` gardent le texte tel quel |

`ipaddress` est un module livré avec Python : il valide l'adresse et lève une erreur `ValueError` si elle est fausse. Écrire `::ffff:` devant une IPv4 donne une **adresse IPv4 mappée**, une notation IPv6 qu'utilisent par exemple les serveurs qui écoutent à la fois en IPv4 et en IPv6.

Créez ensuite ses tests, dans `test_ipconvert.py`, pour **pytest**, l'outil de test le plus courant en Python. Le second test vérifie qu'une adresse fausse lève bien `ValueError` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat > test_ipconvert.py <<'EOF'
import pytest

import ipconvert


def test_to_ipv6():
    assert ipconvert.to_ipv6("192.168.1.10") == "::ffff:192.168.1.10"


def test_refuse_une_adresse_invalide():
    with pytest.raises(ValueError):
        ipconvert.to_ipv6("999.1.1.1")
EOF
```

Déclarez la dépendance du projet dans `requirements.txt`, le fichier que lit `pip install -r`. Ici, pytest seul, avec sa version **épinglée** par `==` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo 'pytest==9.0.3' > requirements.txt
```

Listez dans `.gitignore` les fichiers que Git doit ignorer : ceux que Python et pytest créent en local. `printf` écrit les trois lignes d'un coup, `\n` étant un retour à la ligne :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && printf '.venv/\n__pycache__/\n.pytest_cache/\n' > .gitignore
```

Enfin, publiez les quatre fichiers en un commit sur `main` :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add . && git commit -m "Ajoute le convertisseur et ses tests" && git push
```

Le `git push` part sur `main`, la branche par défaut, sans que GitLab ne refuse : vous êtes membre du projet avec les droits **Owner**.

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
for F in ipconvert.py test_ipconvert.py requirements.txt .gitignore; do
  curl -fsS "$A/repository/files/$F?ref=main" >/dev/null 2>&1 || { echo "$F n'est pas sur main : le git push a-t-il réussi ?"; exit 1; }
done
echo "Le script, ses tests, requirements.txt et .gitignore sont sur main."
```

## 02.2 - Garder les fichiers locaux hors du dépôt

<!-- goal: configure, observe -->

🧪 **Expérience.** Si vous lancez un jour les tests sur votre poste, Python créera un dossier `__pycache__/`, pytest un dossier `.pytest_cache/`, et l'environnement virtuel des labs suivants vivra dans `.venv/`. Simulez-les, sans installer Python :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && mkdir -p .venv __pycache__ .pytest_cache && touch .venv/pyvenv.cfg __pycache__/ipconvert.cpython-313.pyc .pytest_cache/CACHEDIR.TAG
```

Demandez à Git ce qu'il voit, y compris ce qu'il ignore :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git status --short --ignored
```

La commande affiche les trois dossiers, et rien d'autre :

```text
!! .pytest_cache/
!! .venv/
!! __pycache__/
```

`--short` donne une ligne par fichier, et `--ignored` montre aussi les fichiers ignorés, marqués `!!`. Sans cette option, `git status` dit simplement que l'arbre est propre : un `git add .` ne prendra jamais ces dossiers.

Ajoutez maintenant à `.gitignore` une ligne pour un fichier que vous voulez garder sur votre poste seulement, `notes.txt`. `>>` ajoute la ligne à la fin du fichier, sans effacer les autres :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo 'notes.txt' >> .gitignore
```

Créez ce fichier de notes, comme vous le feriez pour garder sous la main des adresses à essayer :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && echo "ma liste d'adresses de test" > notes.txt
```

Demandez à Git ce qu'il voit maintenant, sans l'option `--ignored` cette fois :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git status --short
```

Le fichier `notes.txt` existe bien, pourtant `git status` ne montre qu'une ligne :

```text
 M .gitignore
```

Seul `.gitignore` a changé ; `notes.txt` n'apparaît pas. Publiez le changement :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Ignore les notes locales" && git push
```

> ⚖️ `.gitignore` empêche d'**ajouter** un fichier, pas d'en garder un qui est déjà suivi : un fichier commité avant d'être ignoré reste dans le dépôt, et dans son historique. Le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) y revient avec un faux secret.

📖 [Git : gitignore](https://git-scm.com/docs/gitignore) · [`git status --ignored`](https://git-scm.com/docs/git-status#Documentation/git-status.txt---ignoredltmodegt)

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
curl -fsS "$A/repository/files/.gitignore/raw?ref=main" 2>/dev/null | grep -qx 'notes.txt' || { echo "La ligne notes.txt n'est pas dans le .gitignore de main : le dernier git push a-t-il réussi ?"; exit 1; }
if curl -fsS "$A/repository/files/notes.txt?ref=main" >/dev/null 2>&1; then echo "notes.txt est sur GitLab : il a été ajouté avant la ligne du .gitignore."; exit 1; fi
echo "notes.txt reste sur votre poste, .gitignore est à jour sur main."
```
