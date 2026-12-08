---
title: "01 - Reprendre le projet et lire ce que le pipeline lancera"
description: "Repartir du projet ipconvert sur la branche develop, ou le recréer avec la page de rattrapage, puis lire les commandes Python que le pipeline va lancer et ce que les runners partagés de gitlab.com attendent."
---

Cette étape est un **support** : elle remet le projet dans l'état attendu, puis explique les commandes que le pipeline lancera. Le premier geste objectif est à l'étape 02.

## 01.1 - Reprendre le projet

Si vous avez fait le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup), placez-vous sur `develop` et récupérez la fusion faite sur GitLab :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch develop && git pull && git log --oneline -3
```

**Rattrapage**, si vous arrivez sans le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup) : la [page de rattrapage](https://github.com/byte-layers/courses-git/blob/main/stacks/gitlab-ci-python/RATTRAPAGE.md#lab-2) recrée le projet et `develop` ; elle s'ouvre dans un nouvel onglet : revenez ici ensuite.

Dans les deux cas, vous êtes maintenant sur `develop`, avec le même code que `main`.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/requirements.txt?ref=develop" >/dev/null 2>&1 || { echo "develop n'a pas requirements.txt sur GitLab : suivez la page de rattrapage, section Lab 2 (lien en 01.1)."; exit 1; }
B=$(cd ~/byte-layers/git/ci-python/ipconvert 2>/dev/null && git branch --show-current)
[ "$B" = "develop" ] || { echo "Votre clone n'est pas sur develop (branche actuelle : ${B:-aucun clone}) : git switch develop."; exit 1; }
echo "Le projet est prêt, votre clone est sur develop."
```

## 01.2 - Ce que le pipeline va lancer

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
