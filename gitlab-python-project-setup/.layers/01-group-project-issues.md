---
title: "01 - Créer le groupe, le projet et ses issues"
description: "Créer un groupe GitLab et y lire son rôle d'Owner, créer le projet ipconvert avec un README, puis écrire les deux issues que les labs vont fermer."
---

Sur GitLab, un projet vit dans un **espace de noms** : votre utilisateur, ou un **groupe**. Un groupe range plusieurs projets et donne les mêmes droits à ses membres sur chacun d'eux ; c'est ce qu'utilise une équipe. Les trois sections de cette étape sont des **objectifs**.

## 01.1 - Créer le groupe

<!-- goal: create, observe -->

Dans GitLab, cliquez sur **Create new** (le bouton **+** en haut à droite de la page), puis **New group** et **Create group**. Remplissez le formulaire ainsi :

| Champ | Valeur |
|---|---|
| **Group name** | `ci-python-` suivi de votre nom ou d'un pseudo, par exemple `ci-python-demo` |
| **Group URL** | rempli par GitLab à partir du nom ; gardez-le |
| **Visibility level** | **Public** |

Sur gitlab.com, l'adresse d'un groupe est unique pour tout le site : si GitLab la dit déjà prise, ajoutez un chiffre. Les deux questions facultatives du formulaire, sur l'usage du groupe, peuvent rester vides. Validez avec **Create group**.

Ouvrez ensuite **Manage > Members** dans le menu du groupe. Vous y êtes seul, avec le rôle **Owner**, le plus élevé : vous pouvez tout régler dans le groupe et dans chacun de ses projets, y compris les protections que vous poserez à l'étape 03.

Les captures suivent le parcours, du bouton **+** à la page des membres ; l'ellipse rouge marque l'endroit où cliquer ou ce qu'il faut lire :

```gallery
- src: assets/01-1a-create-new-group.webp
  caption: "Create new (+), puis New group"
- src: assets/01-1b-create-group-card.webp
  caption: "Create group"
- src: assets/01-1c-group-form.webp
  caption: "Le nom du groupe et la visibilité Public"
- src: assets/01-1d-group-form-submit.webp
  caption: "Valider avec Create group"
- src: assets/01-1e-group-created.webp
  caption: "Le groupe est créé, encore vide"
- src: assets/01-1f-members-owner.webp
  caption: "Manage > Members : vous êtes Owner"
```

📖 [GitLab : Create a group](https://docs.gitlab.com/user/group/#create-a-group) · [Roles and permissions](https://docs.gitlab.com/user/permissions/#roles)

## 01.2 - Créer le projet avec un README

<!-- goal: create -->

Depuis la page du groupe, cliquez sur **Create project** (**New project** sur d'anciennes versions de GitLab), puis **Create blank project** :

| Champ | Valeur |
|---|---|
| **Project name** | `ipconvert` |
| **Project URL** | votre groupe, déjà choisi |
| **Visibility Level** | **Public** |
| **Initialize repository with a README** | coché |

Laissez décochées les cases d'analyse de sécurité : le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) les remplace par des jobs que vous écrirez vous-même. Validez avec **Create project**.

GitLab connaît trois niveaux de **visibilité** : **Private**, visible des seuls membres ; **Internal**, de tout compte connecté à l'instance ; **Public**, de tout le monde, même sans compte. Ce lab demande **Public** parce que ses vérifications lisent le projet par l'API sans jeton.

> ⚖️ Un vrai script d'équipe, avec ses adresses internes, se range dans un projet **Private** ; un projet public est lu par des robots qui cherchent des secrets et des adresses. Gardez ici un contenu d'exemple.

Le README coché, GitLab fait un premier commit sur la branche **par défaut**, `main` : le projet n'est pas vide, on peut le cloner tout de suite.

Le parcours en images, du bouton **Create project** au projet créé :

```gallery
- src: assets/01-2a-group-new-project.webp
  caption: "Create project, depuis la page du groupe"
- src: assets/01-2b-create-blank-project.webp
  caption: "Create blank project"
- src: assets/01-2c-project-form.webp
  caption: "Le nom ipconvert et la visibilité Public"
- src: assets/01-2d-project-readme-submit.webp
  caption: "README coché, analyses de sécurité décochées, puis Create project"
- src: assets/01-2e-project-created.webp
  caption: "Le projet et son premier commit, Initial commit"
```

Créez le dossier de travail du lab sur votre poste :

```bash
mkdir -p ~/byte-layers/git/ci-python
```

Copiez l'adresse de clonage : bouton **Code**, puis **Clone with SSH**, ou **Clone with HTTPS** si vous poussez avec un jeton. Les vérifications de ce lab et des suivants lisent un fichier `url` pour retrouver votre projet : enregistrez-y l'adresse, en remplaçant l'exemple par la vôtre.

```bash
echo 'git@gitlab.com:ci-python-demo/ipconvert.git' > ~/byte-layers/git/ci-python/url
```

Sur une instance GitLab à vous, enregistrez l'adresse **HTTPS** ou **HTTP** du projet : les vérifications en déduisent l'adresse de l'API.

La capture montre le menu **Code** ouvert, sur une instance locale :

```gallery
- src: assets/01-2f-clone-url.webp
  caption: "Code, puis l'adresse de clonage (ici HTTP, sur une instance locale)"
```

📖 [GitLab : Create a blank project](https://docs.gitlab.com/user/project/#create-a-blank-project)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
P=$(echo "$P" | sed -E 's#\.git$##')
NS=$(echo "$P" | sed -E 's#/[^/]*$##')
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#/#%2F#g')"
case "$P" in */ipconvert) ;; *) echo "Le projet doit s'appeler ipconvert ; l'adresse enregistrée finit par $P."; exit 1 ;; esac
curl -fsS "$H/api/v4/groups/$(echo "$NS" | sed -E 's#/#%2F#g')" >/dev/null 2>&1 || { echo "Le groupe $NS n'est pas visible : le projet est-il bien dans un groupe public ?"; exit 1; }
J=$(curl -fsS "$A" 2>/dev/null) || { echo "Le projet $P n'est pas visible sans connexion : est-il public ?"; exit 1; }
echo "$J" | grep -q '"visibility":"public"' || { echo "Le projet n'est pas public."; exit 1; }
curl -fsS "$A/repository/files/README.md?ref=main" >/dev/null 2>&1 || { echo "Pas de README.md sur main : cochez Initialize repository with a README à la création, ou ajoutez-en un."; exit 1; }
echo "Le projet $P est public et a son README sur main."
```

## 01.3 - Écrire deux issues

<!-- goal: create -->

Une **issue** décrit un travail à faire : un besoin, un défaut, une idée. Chacune reçoit un **numéro** dans le projet, `#1`, `#2`…, qu'un commit ou une merge request peut citer, et même fermer.

Ouvrez **Plan > Work items** (**Plan > Issues** puis **New issue** sur d'anciennes versions), puis **New item** : la fenêtre **New issue** s'ouvre avec le type **Issue** déjà choisi. Créez ces deux issues, dans cet ordre, en validant chacune avec **Create issue** :

| Numéro | Titre | Description |
|---|---|---|
| #1 | `Retrouver l'IPv4 d'une adresse IPv6 mappée` | Le script sait écrire une IPv4 en IPv6 ; il doit aussi faire le chemin inverse. |
| #2 | `Tester automatiquement à chaque push` | Les tests doivent tourner à chaque git push, sans qu'on pense à les lancer. |

Sur un projet neuf, GitLab leur donne les numéros #1 et #2. Si le projet avait déjà des issues, les vôtres reçoivent les numéros suivants : notez-les, les merge requests les citeront.

L'étape 03 ferme la première ; le lab suivant, [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), ferme la seconde.

En images, de **Work items** aux deux issues ouvertes :

```gallery
- src: assets/01-3a-work-items-new.webp
  caption: "Plan > Work items, puis New item"
- src: assets/01-3b-issue-form.webp
  caption: "Le titre, la description, puis Create issue"
- src: assets/01-3c-issues-list.webp
  caption: "Les deux issues ouvertes, #1 et #2"
```

📖 [GitLab : Create an issue](https://docs.gitlab.com/user/project/issues/create_issues/)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/issues" >/dev/null 2>&1 || { echo "Les issues du projet ne sont pas visibles sans connexion : le projet est-il public ?"; exit 1; }
curl -fsS "$A/issues?in=title&search=IPv4" 2>/dev/null | grep -q '"iid"' || { echo "Aucune issue dont le titre parle de retrouver l'IPv4."; exit 1; }
curl -fsS "$A/issues?in=title&search=push" 2>/dev/null | grep -q '"iid"' || { echo "Aucune issue dont le titre parle des tests à chaque push."; exit 1; }
echo "Les deux issues sont en place."
```
