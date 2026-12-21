---
title: "01 - Créer le groupe, le projet et ses issues"
description: "Créer un groupe GitLab et y lire son rôle d'Owner, créer le projet ipconvert avec un README, puis écrire les deux issues que les labs vont fermer."
---

Sur GitLab, un projet vit dans un **espace de noms** : votre utilisateur, ou un **groupe**. Un groupe range plusieurs projets et donne les mêmes droits à ses membres sur chacun d'eux ; c'est ce qu'utilise une équipe. Les trois sections de cette étape sont des **objectifs**.

## 01.1 - Créer le groupe

<!-- goal: create, observe -->

Dans GitLab, cliquez sur **Create new** (le bouton **+** en haut de la barre latérale), puis **New group** et **Create group**. Remplissez le formulaire ainsi :

| Champ | Valeur |
|---|---|
| **Group name** | `ci-python-` suivi de votre nom ou d'un pseudo, par exemple `ci-python-demo` |
| **Group URL** | rempli par GitLab à partir du nom ; gardez-le |
| **Visibility level** | **Public** |

Sur gitlab.com, l'adresse d'un groupe est unique pour tout le site : si GitLab la dit déjà prise, ajoutez un chiffre. Les deux questions facultatives du formulaire, sur l'usage du groupe, peuvent rester vides. Validez avec **Create group**.

Ouvrez ensuite **Manage > Members** dans le menu du groupe. Vous y êtes seul, avec le rôle **Owner**, le plus élevé : vous pouvez tout régler dans le groupe et dans chacun de ses projets, y compris les protections que vous poserez à l'étape 03.

📖 [GitLab : Create a group](https://docs.gitlab.com/user/group/#create-a-group) · [Roles and permissions](https://docs.gitlab.com/user/permissions/#roles)

## 01.2 - Créer le projet avec un README

<!-- goal: create -->

Depuis la page du groupe, cliquez sur **New project**, puis **Create blank project** :

| Champ | Valeur |
|---|---|
| **Project name** | `ipconvert` |
| **Project URL** | votre groupe, déjà choisi |
| **Visibility Level** | **Public** |
| **Initialize repository with a README** | coché |

Laissez décochées les cases d'analyse de sécurité : le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) les remplace par des jobs que vous écrirez vous-même. Validez avec **Create project**.

GitLab connaît trois niveaux de **visibilité** : **Private**, visible des seuls membres ; **Internal**, de tout compte connecté à l'instance ; **Public**, de tout le monde, même sans compte. Ce lab demande **Public** parce que ses vérifications lisent le projet par l'API sans connexion, comme les labs suivants.

> ⚖️ Un vrai script d'équipe, avec ses adresses internes, se range dans un projet **Private** ; un projet public est lu par des robots qui cherchent des secrets et des adresses. Gardez ici un contenu d'exemple.

Le README coché, GitLab fait un premier commit sur la branche **par défaut**, `main` : le projet n'est pas vide, on peut le cloner tout de suite.

Créez le dossier de travail du lab sur votre poste :

```bash
mkdir -p ~/byte-layers/git/ci-python
```

Copiez l'adresse de clonage : bouton **Code**, puis **Clone with SSH**, ou **Clone with HTTPS** si vous poussez avec un jeton. Les vérifications de ce lab et des suivants lisent un fichier `url` pour retrouver votre projet : enregistrez-y l'adresse, en remplaçant l'exemple par la vôtre.

```bash
echo 'git@gitlab.com:ci-python-demo/ipconvert.git' > ~/byte-layers/git/ci-python/url
```

Sur une instance GitLab à vous, enregistrez l'adresse **HTTPS** ou **HTTP** du projet : les vérifications en déduisent l'adresse de l'API.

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
case "$P" in */ipconvert) ;; *) echo "Le projet doit s'appeler ipconvert ; l'adresse enregistrée finit par $P."; exit 1 ;; esac
curl -fsS "$H/api/v4/groups/$(echo "$NS" | sed -E 's#/#%2F#g')" >/dev/null 2>&1 || { echo "Le groupe $NS n'est pas visible : le projet est-il bien dans un groupe public ?"; exit 1; }
J=$(curl -fsS "$A" 2>/dev/null) || { echo "Le projet $P n'est pas visible sans connexion : est-il public ?"; exit 1; }
echo "$J" | grep -q '"visibility":"public"' || { echo "Le projet n'est pas public."; exit 1; }
curl -fsS "$A/repository/files/README.md?ref=main" >/dev/null 2>&1 || { echo "Pas de README.md sur main : cochez Initialize repository with a README à la création, ou ajoutez-en un."; exit 1; }
echo "Le projet $P est public et a son README sur main."
```

<details>
<summary>Plusieurs sur la même connexion ? **Créer un token**</summary>

Les vérifications lisent votre projet sur GitLab. Sans token, GitLab accepte 60 lectures par heure pour une même connexion internet. Ce lab en fait environ 25, et chaque relance en ajoute. Seul, cela suffit en général. En salle, tout le monde partage la même connexion : deux personnes qui avancent dans la même heure peuvent déjà atteindre la limite.

Un token personnel remplace cette limite par celle de votre compte, bien plus large : GitLab compte alors vos lectures sur votre compte, pas sur la connexion. Il ne sert qu'aux vérifications ; le reste du lab ne change pas. Si vous poussez en HTTPS avec un token, créez-en un second : celui-ci ne doit que lire.

Sur GitLab, cliquez sur votre avatar, **Edit profile**, puis **Access > Personal access tokens** dans le menu de gauche. Choisissez **Generate token > Legacy token**. Nommez-le `byte-layers`, gardez la date d'expiration proposée, et cochez la seule portée **read_api**, en lecture seule. Cliquez sur **Generate token**, puis copiez le token affiché.

📖 [Personal access tokens, Create a personal access token](https://docs.gitlab.com/user/profile/personal_access_tokens/#create-a-personal-access-token)

Enregistrez-le : lancez la commande, collez le token (sous Git Bash, clic droit ou Maj+Inser), puis appuyez sur Entrée. Rien ne s'affiche.

```exec
read -rs T && mkdir -p ~/byte-layers/git/ci-python && (umask 077; printf '%s' "$T" > ~/byte-layers/git/ci-python/.jeton-gitlab); unset T
```

> 🔍 **Comprendre la commande** : `read -rs T` lit une ligne au clavier sans l'afficher, dans la variable `T`. `printf` l'écrit dans `.jeton-gitlab`, à côté du futur clone et non dedans : Git ne pourra pas le publier. Sous macOS et Linux, `umask 077` crée ce fichier lisible par vous seul ; sous Windows, votre dossier personnel est déjà protégé. `unset T` efface la variable.

Les vérifications l'utilisent dès que ce fichier existe, si l'adresse du projet est en HTTPS ou en SSH.

</details>

## 01.3 - Écrire deux issues

<!-- goal: create -->

Une **issue** décrit un travail à faire : un besoin, un défaut, une idée. Chacune reçoit un **numéro** dans le projet, `#1`, `#2`…, qu'un commit ou une merge request peut citer, et même fermer.

Ouvrez **Plan > Issues**, puis **New issue**, et créez ces deux issues, dans cet ordre :

| Numéro | Titre | Description |
|---|---|---|
| #1 | `Retrouver l'IPv4 d'une adresse IPv6 mappée` | Le script sait écrire une IPv4 en IPv6 ; il doit aussi faire le chemin inverse. |
| #2 | `Tester automatiquement à chaque push` | Les tests doivent tourner à chaque git push, sans qu'on pense à les lancer. |

L'étape 03 ferme la première ; le lab suivant, [GitLab CI : lancer les tests d'un projet Python à chaque push](https://byte-layers.com/fr/labs/gitlab-ci-python-first-pipeline), ferme la seconde.

📖 [GitLab : Create an issue](https://docs.gitlab.com/user/project/issues/create_issues/)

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
I1=$(curl -fsS "$A/issues/1" 2>/dev/null) || { echo "L'issue #1 n'existe pas, ou les issues ne sont pas visibles sans connexion."; exit 1; }
I2=$(curl -fsS "$A/issues/2" 2>/dev/null) || { echo "L'issue #2 n'existe pas encore."; exit 1; }
if [ -n "$JETON" ]; then case "$(command curl -s -o /dev/null -w '%{http_code}' "$A/issues/1")" in 200|429) ;; *) echo "Les issues ne sont pas visibles sans connexion : vérifiez leur réglage dans Settings > General > Visibility, project features, permissions."; exit 1 ;; esac; fi
echo "$I1" | grep -qi '"title":"[^"]*IPv4' || { echo "L'issue #1 doit parler de retrouver l'IPv4 : vérifiez l'ordre de création."; exit 1; }
echo "$I2" | grep -qi '"title":"[^"]*push' || { echo "L'issue #2 doit parler des tests à chaque push."; exit 1; }
echo "Les issues #1 et #2 sont en place."
```
