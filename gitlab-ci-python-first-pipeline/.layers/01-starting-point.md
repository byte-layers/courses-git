---
title: "01 - Ouvrir le lab et cloner son projet"
description: "Ouvrir le lab avec l'extension, copier le kit dans atelier/, cloner son projet ipconvert dans atelier/ipconvert sur la branche develop, ou le recréer par le rattrapage."
---

Cette étape est un **support** : elle prépare votre dossier de travail. Le premier geste objectif est à l'étape 02.

## 01.1 - Ouvrir le lab et cloner son projet

Ouvrez ce lab avec l'extension byte_layers : le bouton **Ouvrir dans VSCode** de la page du lab, ou **Open a Course from Git** dans le panneau byte_layers. VS Code ouvre le dossier du lab : vous y trouvez ces étapes (`.layers/`) et le kit (`kit/`). Toutes les commandes partent de ce dossier, où s'ouvre le terminal de l'extension.

Le kit de départ est dans `kit/start`. Il contient trois dossiers : `pipelines/`, les versions successives du `.gitlab-ci.yml`, une par partie du lab ; `tools/`, un petit script qui affiche le contenu de l'archive de l'étape 04 ; `catch-up/`, les fichiers du rattrapage. Copiez-le dans `atelier/`, votre dossier de travail. Git l'ignore : une mise à jour du lab ne touchera pas à vos fichiers. Une seule fois : relancée, la copie créerait `atelier/start/`.

```exec
label: "Copier le kit dans atelier/"
---
cp -R kit/start atelier && ls atelier
```

Votre projet, lui, vit sur GitLab. Clonez-le dans `atelier/ipconvert` : dans GitLab, sur la page du projet, le bouton **Code** donne son adresse de clonage. Remplacez l'adresse d'exemple par la vôtre :

```bash
git clone git@gitlab.com:ci-python-demo/ipconvert.git atelier/ipconvert
```

Le clone a son propre dépôt git, distinct de celui du lab : vos commits partent vers votre projet, pas vers le lab.

**Rattrapage**, si vous arrivez sans le lab [Préparer un projet GitLab avant sa CI](https://byte-layers.com/fr/labs/gitlab-python-project-setup) : créez sur GitLab un projet **public** nommé `ipconvert`, avec **Initialize repository with a README** coché, et une issue intitulée `Tester automatiquement à chaque push`. Clonez-le comme ci-dessus, puis posez le code et créez `develop` :

```exec
label: "Rattrapage : poser le code et créer develop"
---
cp -R atelier/catch-up/. atelier/ipconvert/ && (cd atelier/ipconvert && git add . && git commit -m "Ajoute le convertisseur et ses tests" && git push && git switch -c develop && git push -u origin develop)
```

Dans les deux cas, placez-vous sur `develop` :

```exec
label: "Passer sur develop"
---
(cd atelier/ipconvert && git switch develop && git pull && ls)
```

La commande affiche les fichiers du projet : `README.md`, `ipconvert.py`, `requirements.txt` et `test_ipconvert.py`.

Dans la suite, les commandes qui entrent dans un dossier sont entre parenthèses, comme `(cd atelier/ipconvert && git status)`. Les parenthèses lancent la commande dans un sous-shell : le terminal reste à la racine du lab, et la commande suivante part du même endroit (sans elles, le `cd` resterait actif).

```verify
[ -d atelier/pipelines ] || { echo "atelier/pipelines est absent : copiez le kit (premier bloc), depuis le dossier du lab ; si atelier/ existe déjà mais incomplet, supprimez-le avant de copier."; exit 1; }
[ -d atelier/ipconvert/.git ] || { echo "atelier/ipconvert n'est pas un clone : git clone <adresse de votre projet> atelier/ipconvert."; exit 1; }
[ -f atelier/ipconvert/requirements.txt ] || { echo "atelier/ipconvert n'a pas requirements.txt : suivez le rattrapage."; exit 1; }
B=$(git -C atelier/ipconvert branch --show-current)
[ "$B" = "develop" ] || { echo "Votre clone n'est pas sur develop (branche actuelle : $B) : relancez le bloc « Passer sur develop »."; exit 1; }
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A" >/dev/null 2>&1 || { echo "Le projet n'est pas visible sans connexion : dans GitLab, Settings > General > Visibility, passez-le en Public."; exit 1; }
echo "Le kit est dans atelier/, votre clone est sur develop."
```
