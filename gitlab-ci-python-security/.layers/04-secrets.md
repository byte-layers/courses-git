---
title: "04 - Un secret dans l'historique"
description: "Écrire un job Gitleaks qui lit tout l'historique Git avec GIT_DEPTH 0, pousser puis effacer un faux fichier de configuration avec une clé, voir que l'effacement ne suffit pas, puis déclarer la clé révoquée dans .gitleaksignore."
---

Un mot de passe poussé puis effacé reste dans l'historique : n'importe qui peut cloner le dépôt et remonter au commit qui le contenait. Un contrôle de secrets doit donc lire **tout** l'historique, pas seulement les fichiers d'aujourd'hui. 04.1 est un **objectif** ; 04.2 est une **expérience** ; 04.3 est un **objectif**.

## 04.1 - Gitleaks sur tout l'historique

<!-- goal: configure, secure -->

**Gitleaks** cherche dans les commits des chaînes qui ressemblent à des secrets : formats connus (clés AWS, jetons GitLab, clés privées) et chaînes à forte entropie placées après un nom comme `key` ou `secret`. **`gitleaks git`** lit l'historique du dépôt ; `--redact` masque les valeurs trouvées dans le journal, qui serait sinon une seconde fuite.

Par défaut, GitLab ne clone que les derniers commits de la branche : un clone **superficiel**, réglé par la variable **`GIT_DEPTH`** (20 commits sur un projet récent). Gitleaks ne verrait alors qu'une partie de l'historique. `GIT_DEPTH: "0"` demande le clone complet, pour ce job seulement.

🚧 **À écrire** : dans `.gitlab-ci.yml`, un job `gitleaks` à partir de ce squelette.

```yaml
gitleaks:
  stage: scan
  needs: []
  image:
    name: zricethezav/gitleaks:v8.30.1
    entrypoint: [""]
  variables:
    # TODO : un clone complet de l'historique, avec GIT_DEPTH
  script:
    # TODO : gitleaks git sur le dossier courant, avec --verbose et --redact
  allow_failure: true
```

📖 [Gitleaks : usage](https://github.com/gitleaks/gitleaks#usage) · [GitLab : `GIT_DEPTH`](https://docs.gitlab.com/ci/runners/configure_runners/#shallow-cloning)

```hint
`variables:` puis `GIT_DEPTH: "0"`, avec les guillemets ; dans `script`, `- gitleaks git --verbose --redact .`
```

````solution
`.gitlab-ci.yml` :

```yaml
gitleaks:
  stage: scan
  needs: []
  image:
    name: zricethezav/gitleaks:v8.30.1
    entrypoint: [""]
  variables:
    GIT_DEPTH: "0"
  script:
    - gitleaks git --verbose --redact .
  allow_failure: true
```
````

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Recherche de secrets avec Gitleaks" && git push
```

Le journal de `gitleaks` se termine par le nombre de commits lus et `no leaks found`.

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/security."; exit 1; }
echo "$Y" | grep -q '^gitleaks:' || { echo "Le job gitleaks n'est pas dans .gitlab-ci.yml."; exit 1; }
echo "$Y" | grep -q 'GIT_DEPTH: "0"' || { echo "gitleaks doit lire tout l'historique : GIT_DEPTH: \"0\"."; exit 1; }
echo "$Y" | grep -q 'gitleaks git' || { echo "Le job doit lancer gitleaks git."; exit 1; }
echo "Les secrets sont recherchés dans tout l'historique."
```

## 04.2 - Pousser une clé, puis l'effacer

<!-- goal: observe -->

🧪 **Expérience.** Créez un fichier de configuration avec une **fausse** clé d'accès, poussez-le, puis effacez-le dans le commit suivant, comme on le fait quand on s'aperçoit de l'erreur :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && printf 'AWS_ACCESS_KEY_ID=AKIAEXEMPLEFAUSSE01\nAWS_SECRET_ACCESS_KEY=Zq8vT2mN4xK7pL9wR3sB6yH1cF5jD0gA8eU2iO4t\n' > config.env && git add config.env && git commit -m "Configuration d'accès" && git push && git rm config.env && git commit -m "Retire config.env" && git push
```

Cette clé est inventée : elle ne donne accès à rien. Elle a la forme d'une vraie, ce qui suffit à Gitleaks.

Ouvrez le pipeline du second commit, celui où `config.env` n'existe plus. `gitleaks` est orange : son journal donne le commit, le fichier `config.env`, la ligne, la règle qui l'a reconnue, et une ligne **Fingerprint** ; la valeur est masquée par `REDACT`. Le fichier n'est plus dans la branche, il est toujours dans l'historique.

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
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
curl -fsS "$A/repository/files/config.env?ref=feat%2Fsecurity" >/dev/null 2>&1 && { echo "config.env est encore sur feat/security : le second commit est-il poussé ?"; exit 1; }
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"gitleaks"' | grep -q '"status":"failed"' || { echo "Dans le dernier pipeline, gitleaks n'est pas en échec : attendez sa fin."; exit 1; }
echo "Gitleaks trouve la clé dans l'historique, même effacée."
```

## 04.3 - Révoquer, puis déclarer

<!-- goal: secure -->

Une clé poussée est une clé **compromise** : la seule réponse sûre est de la **révoquer** chez le service qui l'a émise et d'en créer une autre. Réécrire l'historique pour l'effacer vient ensuite, si on le juge utile, et ne remplace jamais la révocation : des clones et des pipelines l'ont déjà copiée.

Ici, la clé est fausse : considérez-la révoquée. Il reste à le dire à Gitleaks, pour que le job ne signale plus une fuite traitée. Le fichier **`.gitleaksignore`**, à la racine du dépôt, liste les empreintes à ignorer, une par ligne.

Dans le journal de `gitleaks`, copiez chaque valeur qui suit `Fingerprint:`, de la forme `<commit>:config.env:<règle>:<ligne>`. Créez avec votre éditeur le fichier `.gitleaksignore` à la racine de `~/byte-layers/git/ci-python/ipconvert`, et collez-y ces empreintes, une par ligne. Dans le rejeu de ce lab, le journal n'en donnait qu'une, sur la ligne 2 de `config.env`, reconnue par la règle `generic-api-key`. Relisez le fichier :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && cat .gitleaksignore
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git add .gitleaksignore && git commit -m "Clé révoquée, déclarée dans .gitleaksignore" && git push
```

`gitleaks` repasse au vert. L'empreinte contient le commit : une nouvelle fuite, même du même fichier, sera signalée.

📖 [Gitleaks : `.gitleaksignore`](https://github.com/gitleaks/gitleaks#gitleaksignore)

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
G=$(curl -fsS "$A/repository/files/.gitleaksignore/raw?ref=feat%2Fsecurity" 2>/dev/null) || { echo "Pas de .gitleaksignore sur feat/security."; exit 1; }
echo "$G" | grep -q ':config.env:' || { echo ".gitleaksignore ne contient pas l'empreinte de config.env, de la forme <commit>:config.env:<règle>:<ligne>."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"gitleaks"' | grep -q '"status":"success"' || { echo "Dans le dernier pipeline, gitleaks n'est pas vert : l'empreinte est-elle complète, et le pipeline terminé ?"; exit 1; }
echo "La clé révoquée est déclarée ; gitleaks est vert."
```

⚖️ **Arrêter le secret avant le push.** Le pipeline voit le secret une fois qu'il est sur le serveur, donc trop tard. Deux protections agissent avant : un hook `pre-commit` qui lance Gitleaks sur le poste (`gitleaks git --pre-commit`), et la **protection des pushs** de GitLab (secret push protection), qui refuse un push contenant un secret reconnu, sur les offres qui la proposent.

📖 [GitLab : secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/)
