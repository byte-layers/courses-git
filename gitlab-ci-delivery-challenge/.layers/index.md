---
title: "Livrer la calculatrice : un pipeline GitLab complet, sans guide"
description: "Challenge GitLab CI : écrire seul le pipeline complet d'une petite API Node, de la merge request au registre. Un pipeline par changement, des jobs qui partent dès que possible, un cache qui suit le lockfile, des scans Trivy qui bloquent, l'image du commit au Container Registry et une review app par merge request qui s'arrête seule. Six contrôles lisent votre fichier et l'API de votre projet."
tags:
  - challenge
  - gitlab
  - ci
  - docker
  - javascript
difficulty: intermediate
duration: 150
introTitle: "Le défi"
requires: "0.8.0"
options:
  allowManualProgress: false
  autoCompleteOnNext: unverifiable
contract:
  goal: "Prouver en autonomie qu'on sait écrire un pipeline GitLab complet : un pipeline par changement, des jobs en DAG, des scans, une image taguée par commit et un environnement de review qui s'arrête."
  goal_verbs: [configure, run, deploy, secure]
  level: intermediate
  profile: [learner, professional]
  knows: ["workflow:rules, needs et cache par fichiers (gitlab-ci-fast-pipeline)", "les scans Trivy (gitlab-ci-security-scans)", "gitlab-ci-build-image", "gitlab-review-environments"]
  subject: ["workflow:rules", "needs", "cache:key:files", "scans", "Container Registry", "CI_COMMIT_SHA", "environment", "on_stop", "auto_stop_in"]
  delivery: platform
  proof: verify
  validated_by: boris
  validated_on: 2026-12-07
---

La **calculatrice** est une petite API Node.js : `/add?a=2&b=3` répond `{"result":5}`. Son dépôt a tout ce qu'il faut pour être livrée : des tests, un `Dockerfile` et une page de review app. Il ne lui manque que son **pipeline**. Ce challenge prouve que vous savez l'écrire seul, du premier commit à la review app d'une merge request.

Il n'y a **aucun fichier de pipeline à copier** : chaque tâche donne un objectif et des critères, puis un **contrôle** lit votre `.gitlab-ci.yml` et l'API de votre projet sur gitlab.com. Les contrôles regardent ce qui s'est passé (un pipeline vert, une image au registre, un environnement arrêté), pas la forme de vos lignes : plusieurs pipelines conviennent. Répondez d'abord **sans indice**. Les **indices** se dévoilent un par un ; la **solution** (un pipeline de référence, à lire) reste le dernier recours.

## Le cahier des charges

Un seul fichier, `atelier/calculatrice/.gitlab-ci.yml`, qui remplit cinq objectifs :

1. **Un pipeline par changement** : un commit sur `main` lance un pipeline ; un commit sur une branche dont la merge request est ouverte n'en lance qu'un, celui de la merge request. Deux pipelines pour le même commit coûtent deux fois les minutes de runner, et la merge request afficherait deux statuts qui peuvent se contredire.
2. **Des jobs qui partent dès que possible** : les tests n'attendent pas la construction, et le cache npm se reconstruit seulement quand `package-lock.json` change.
3. **L'image du commit au registre** : chaque pipeline construit l'image de la calculatrice et la pousse dans le Container Registry du projet, taguée par le SHA complet du commit. Le SHA relie chaque image au commit exact qui l'a produite : un tag par commit, que le commit suivant ne réécrit pas.
4. **Des scans qui bloquent** : Trivy scanne l'image et la configuration du dépôt (le `Dockerfile`), et un problème critique fait échouer le pipeline.
5. **Une review app par merge request, qui s'arrête seule** : chaque merge request a son environnement, nommé `review/` suivi de la branche réduite pour une URL, avec une adresse ; il s'arrête par un bouton, après un délai, et à la fusion.

**Les contraintes**, que les contrôles vérifient :

- pas de Docker in Docker (`docker:dind`) : l'image se construit sans démon ni privilège ; un démon Docker dans un job demande un conteneur privilégié, qui a la main sur la machine du runner ;
- chaque image du pipeline est **épinglée** : une version, jamais `latest` ni une image sans tag ; relancé dans six mois, le pipeline tourne avec les mêmes versions d'outils, au correctif près ; un digest `@sha256:` fige l'image exacte ;
- un job de scan ne laisse pas passer un échec : ni `allow_failure: true`, ni `|| true`.

**Le rendu** : votre projet sur gitlab.com, avec un pipeline vert sur `main`, une merge request fusionnée dont la review app est arrêtée, et une seconde ouverte dont la review app tourne. Le pipeline de `main` ressemblera à celui-ci ; vos noms de jobs et de stages peuvent différer :

![Le pipeline de main groupé par Job dependencies, flèches affichées : build-app, lint, trivy-config et unit-tests partent ensemble ; build-image attend unit-tests, trivy-image attend build-image (projet de test calculatrice-livraison-r9, décembre 2026)](assets/pipeline-main-needs.webp)

Et une merge request, avec sa review app :

![Le bloc d'une merge request ouverte : son pipeline de merge request est vert, et le bloc Deployed to review/puissance donne le bouton View app et le carré qui arrête l'environnement (projet de test calculatrice-livraison-r9, décembre 2026)](assets/mr-review-app.webp)

## Avant de commencer

- **Ce qu'il faut savoir** : `workflow:rules`, `needs` et le cache par fichiers, que pratique le lab [Un pipeline plus rapide, retouche par retouche](https://byte-layers.com/fr/labs/gitlab-ci-fast-pipeline) ; les scans avec Trivy, du lab [Chercher les failles d'une application Node, puis bloquer le pipeline](https://byte-layers.com/fr/labs/gitlab-ci-security-scans) ; l'image et le registre, du lab [Construire l'image Docker d'une app Node](https://byte-layers.com/fr/labs/gitlab-ci-build-image) ; les environnements de review, du lab [Une review app par merge request, qui s'arrête seule](https://byte-layers.com/fr/labs/gitlab-review-environments).
- **Ce qu'il faut avoir** : un compte gitlab.com dont les **runners partagés** sont activés (gitlab.com demande de vérifier son identité avant le premier pipeline), Git avec une clé SSH déclarée sur gitlab.com, et `curl`. Node.js n'est pas nécessaire : tout tourne dans le pipeline.
- **L'ordre compte** : chaque tâche reprend l'état laissé par la précédente.

Ouvrez ce challenge avec l'extension byte_layers : le bouton **Ouvrir dans VSCode** de sa page, ou **Open a Course from Git** dans le panneau byte_layers. Toutes les commandes partent du dossier qu'ouvre VS Code, où s'ouvre le terminal de l'extension.

Copiez le kit dans `atelier/`, votre dossier de travail, une seule fois :

```exec
label: "Copier le kit dans atelier/"
---
cp -R kit/start atelier && ls atelier atelier/calculatrice
```

| Dans `atelier/` | Ce que c'est |
|---|---|
| `calculatrice/` | le projet : le code, ses tests (`npm test`), le build (`npm run build`), la syntaxe (`npm run lint`), un `Dockerfile` soigné, et `review/index.html`, la page de la review app ; **pas de `.gitlab-ci.yml`** |
| `tools/api.sh` | lit l'API de votre projet avec votre jeton ; les contrôles s'en servent |

Les contrôles lisent l'API de GitLab avec un **jeton d'accès personnel** en lecture seule. Sur gitlab.com : votre avatar, **Edit profile**, **Personal access tokens**, **Generate token**, **Legacy token** ; un nom (`byte-layers-challenge`), une expiration courte (une semaine), la seule portée **read_api**. Copiez le jeton `glpat-` affiché, puis rangez-le dans `atelier/.jeton-gitlab` ; la commande le lit au clavier sans l'afficher :

```bash
printf 'Jeton : '; stty -echo; read -r T; stty echo; echo; printf '%s' "$T" > atelier/.jeton-gitlab; chmod 600 atelier/.jeton-gitlab; unset T
```

| Morceau | Rôle |
|---|---|
| `stty -echo; read -r T; stty echo` | lit le jeton sans l'afficher, dans la variable `T` |
| `printf '%s' "$T" > atelier/.jeton-gitlab` | l'écrit dans le fichier, sans retour à la ligne |
| `chmod 600` | rend le fichier lisible par vous seul |
| `unset T` | efface le jeton de la mémoire du terminal |

> ⚖️ **Un jeton dans un fichier.** Git ignore `atelier/`, et le jeton ne peut que lire, mais il lit tout ce que votre compte voit, projets privés compris. Il reste en clair sur votre disque jusqu'à son expiration : la fin du challenge le supprime, et vous le révoquez sur gitlab.com.

# Tâche 1 : un pipeline par changement

## Le projet et ses premiers jobs

<!-- goal: configure, run -->

Créez sur gitlab.com un projet **vide** et **public** nommé `calculatrice-livraison`, sans README. Public, parce que gitlab.io ne sert sans connexion que les artefacts d'un projet public, et la review app de la tâche 5 en est un. Faites de `atelier/calculatrice` un dépôt Git relié à ce projet.

Puis écrivez `atelier/calculatrice/.gitlab-ci.yml` : la construction, la syntaxe et les tests, et un `workflow:rules` qui tient l'objectif 1. Poussez `main`.

**Critères :**

1. Le pipeline a des jobs qui lancent `npm run build`, `npm run lint` et `npm test`, sur une image Node épinglée (le contrôle 03 vérifie l'épinglage de toutes les images).
2. Le fichier a un bloc `workflow:` avec ses `rules` : un pipeline de merge request quand une merge request est ouverte, aucun pipeline de branche à côté, un pipeline de branche sinon.
3. Le dernier commit de `main` a un pipeline, un seul, et il est vert.

Le critère 2 se prouve à la tâche 5, avec la première merge request.

```hint
Les commandes du dépôt, dans l'ordre : `git init -b main`, `git add .`, `git commit`, `git remote add origin` avec l'adresse SSH du projet (bouton **Code**), puis `git push -u origin main`. Lancez-les dans le dépôt, entre parenthèses pour que le terminal reste à la racine du challenge : `(cd atelier/calculatrice && git init -b main)`.
```

```hint
Un `workflow:rules` se lit de haut en bas, et la première règle qui correspond décide. Trois règles suffisent : une pour les pipelines de merge request, une qui écarte (`when: never`) le pipeline de branche quand la branche a une merge request ouverte, une pour toute autre branche. Cherchez dans les variables prédéfinies de GitLab celle qui donne la source du pipeline et celle qui dit si la branche a une merge request ouverte.
```

```verify
# Contrôle 01 : le pipeline construit, vérifie et teste, et le dernier commit de main sur GitLab a un pipeline, un seul, vert
# Poids : 2
D=atelier/calculatrice
[ -d "$D/.git" ] || { echo "ÉCHEC : $D n'est pas un dépôt Git : git init -b main, dans $D."; exit 1; }
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
Y=$(sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//' "$F")
echo "$Y" | grep -q '^workflow:' || { echo "ÉCHEC : $F n'a pas de bloc workflow: (attendu : workflow, avec ses rules)."; exit 1; }
for c in "npm run build" "npm run lint" "npm (run )?test"; do
  echo "$Y" | grep -qE "$c" || { echo "ÉCHEC : aucun job de $F ne lance $(echo "$c" | sed 's/ (run )?/ /')."; exit 1; }
done
git -C "$D" fetch -q origin 2>/dev/null
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab : git push -u origin main, dans $D."; exit 1; }
git -C "$D" merge-base --is-ancestor main origin/main 2>/dev/null || { echo "ÉCHEC : votre main locale a des commits que GitLab n'a pas : poussez-la (git push, dans $D)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&per_page=20") || exit 1
L=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/^([0-9]+),"iid".*"status":"([a-z_]+)","source":"(push|merge_request_event)".*/\1 \2 \3/p')
N=$(echo "$L" | grep -c . || true)
[ "$N" -ge 1 ] || { echo "ÉCHEC : le commit ${H%"${H#???????}"} de main n'a aucun pipeline lancé par un push : workflow:rules l'écarte-t-il ? Ouvrez Build > Pipelines."; exit 1; }
[ "$N" -eq 1 ] || { echo "ÉCHEC : le commit ${H%"${H#???????}"} de main a $N pipelines lancés par un push ou une merge request ; on en attend un seul :"; echo "$L"; exit 1; }
S=$(echo "$L" | cut -d' ' -f2)
case "$S" in
  success) echo "Contrôle 01 réussi : le commit ${H%"${H#???????}"} de main a un pipeline, et il est vert." ;;
  created|pending|running|preparing|waiting_for_resource) echo "ÉCHEC : le pipeline de main tourne encore ($S) : relancez le contrôle quand il a fini."; exit 1 ;;
  *) echo "ÉCHEC : le pipeline de main est à l'état $S ; on attend success. Ouvrez-le dans Build > Pipelines et lisez le job en échec."; exit 1 ;;
esac
```

````solution
Le début du pipeline de référence : le `workflow`, les stages, l'image par défaut et les trois jobs Node. Le `needs` et le cache viennent à la tâche 2.

`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH

stages:
  - build
  - test
  - image
  - review

default:
  image: node:24-bookworm-slim
  interruptible: true

.npm:
  before_script:
    - npm ci --ignore-scripts

build-app:
  extends: .npm
  stage: build
  script:
    - npm run build
  artifacts:
    paths:
      - dist/
    expire_in: 1 day

lint:
  extends: .npm
  stage: test
  script:
    - npm run lint

unit-tests:
  extends: .npm
  stage: test
  script:
    - npm test
```

Le pipeline entier est dans `kit/solutions/calculatrice/.gitlab-ci.yml`, du dossier du challenge : il contient aussi les réponses des tâches suivantes.
````

# Tâche 2 : des jobs qui partent dès que possible

## needs et un cache qui suit le lockfile

<!-- goal: configure -->

Dans `atelier/calculatrice/.gitlab-ci.yml`, faites partir les tests et la syntaxe sans attendre la construction, et donnez aux jobs Node un cache npm dont la clé suit `package-lock.json`. Poussez sur `main`.

**Critères :**

1. Les tests partent sans attendre la construction : dans le pipeline du dernier commit de `main`, leur job tourne en même temps que celui de la construction, ou il déclare `needs: []` (écrit dans le job lui-même).
2. Le cache npm des jobs Node a une clé `files:` qui cite `package-lock.json`.

```hint
Un stage attend la fin du précédent ; un job qui déclare `needs` n'attend que les jobs qu'il cite. `needs: []` le fait partir dès le début du pipeline.
```

```hint
`npm ci --cache .npm` range les paquets téléchargés dans `.npm/`, dans le dossier du projet : c'est ce dossier que le cache garde. Sa clé peut se calculer à partir d'un fichier : elle change alors seulement quand ce fichier change.
```

```verify
# Contrôle 02 : les tests partent sans attendre la construction (needs), et le cache npm suit package-lock.json
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
echo "$Y" | grep -A3 -E 'files:' | grep -q 'package-lock.json' || { echo "ÉCHEC : aucun cache: key: files: ne cite package-lock.json dans le .gitlab-ci.yml de main sur GitLab."; exit 1; }
# Les jobs qui lancent les tests ; vide si la commande est dans un modèle étendu : tout job compte alors
T=$(echo "$Y" | awk '/^[^[:space:]]/ { n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n) } /npm (run )?test/ && n !~ /^\./ { printf "|%s|", n }')
# Les jobs qui lancent la construction, lus de la même façon
B=$(echo "$Y" | awk '/^[^[:space:]]/ { n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n) } /npm run build/ && n !~ /^\./ { printf "|%s|", n }')
# Un job qui n'est ni un modèle caché, ni manuel, ni un arrêt d'environnement, hors du premier stage, avec needs: []
Z=$(echo "$Y" | awk -v T="$T" '
  function flush() { if (n!="" && n !~ /^(\.|(default|workflow|variables|stages|include)$)/ && z && !m && st!=first && (T=="" || index(T, "|" n "|"))) print n }
  sl && /^[[:space:]]+-/ { v=$0; sub(/^[[:space:]]+-[[:space:]]*/, "", v); gsub(/["'\'']/, "", v); if (first=="" && v!=".pre") first=v; next }
  /^stages:[[:space:]]*\[/ { v=$0; sub(/^[^[]*\[/, "", v); sub(/\].*/, "", v); split(v, a, ","); for (k=1;k in a;k++) { x=a[k]; gsub(/[ "'\'']/, "", x); if (first=="" && x!=".pre") first=x } }
  /^[^[:space:]]/ { flush(); n=$0; sub(/:[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); gsub(/["'\'']|[[:space:]]+$/, "", n); z=0; m=0; st="test"; sl=($0 ~ /^stages:[[:space:]]*$/); next }
  /^[[:space:]]+stage:/ { v=$0; sub(/^[[:space:]]+stage:[[:space:]]*/, "", v); gsub(/["'\'' ]/, "", v); st=v }
  /^[[:space:]]+needs:[[:space:]]*\[[[:space:]]*\]/ { z=1 }
  /when:[[:space:]]*manual|action:[[:space:]]*stop/ { m=1 }
  END { flush(); if (first=="") first="build" }' | head -1)
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&ref=main&per_page=1") || exit 1
P=$(echo "$J" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
[ -n "$P" ] || { echo "ÉCHEC : le dernier commit de main n'a pas de pipeline (voir le contrôle 01)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines/$P/jobs?per_page=100") || exit 1
R=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' \
  | sed -nE 's/^[0-9]+,"status":"[a-z_]+","stage":"([^"]+)","name":"([^"]+)".*"started_at":"([^"]+)","finished_at":"([^"]+)".*/\1|\2|\3|\4/p' \
  | awk -F'|' -v T="$T" -v B="$B" '{ s[NR]=$1; n[NR]=$2; a[NR]=$3; b[NR]=$4 }
    END { for (i=1;i<=NR;i++) for (j=1;j<=NR;j++) if (s[i]!=s[j] && (T=="" || index(T, "|" n[i] "|")) && (B=="" || index(B, "|" n[j] "|")) && a[j] < b[i] && a[i] < b[j]) { print n[i] " (" s[i] ") et " n[j] " (" s[j] ")"; exit } }')
if [ -n "$R" ]; then echo "Contrôle 02 réussi : $R ont tourné en même temps, et le cache npm suit package-lock.json."
elif [ -n "$Z" ]; then echo "Contrôle 02 réussi : $Z a needs: [] et part dès le début du pipeline, et le cache npm suit package-lock.json. (Dans le pipeline $P, la file des runners n'a pas fait se chevaucher deux stages.)"
else echo "ÉCHEC : dans le pipeline $P de main, les tests ne tournent pas en même temps que la construction, et leur job n'a pas needs: [] : ils l'attendent."; exit 1; fi
```

````solution
`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
.npm:
  cache:
    key:
      files:
        - package-lock.json
      prefix: npm
    paths:
      - .npm/
    policy: pull
  before_script:
    - npm ci --cache .npm --prefer-offline --ignore-scripts

build-app:
  extends: .npm
  stage: build
  cache:
    policy: pull-push
  script:
    - npm run build
  artifacts:
    paths:
      - dist/
    expire_in: 1 day

lint:
  extends: .npm
  stage: test
  needs: []
  script:
    - npm run lint

unit-tests:
  extends: .npm
  stage: test
  needs: []
  script:
    - npm test
```

`build-app` garde `policy: pull-push` : c'est lui qui remplit le cache ; les autres jobs le lisent seulement.
````

# Tâche 3 : l'image du commit au registre

## Construire et pousser sans démon

<!-- goal: configure, run -->

Dans `atelier/calculatrice/.gitlab-ci.yml`, ajoutez un job qui construit l'image de la calculatrice avec son `Dockerfile` et la pousse dans le Container Registry du projet, taguée par le SHA complet du commit. Poussez sur `main`.

**Critères :**

1. Deploy > Container Registry a une image taguée par le SHA du dernier commit de `main`.
2. Pas de `docker:dind` ; chaque image du pipeline est épinglée.

```hint
BuildKit rootless construit une image sans démon ni privilège. Le lab [Construire l'image Docker d'une app Node](https://byte-layers.com/fr/labs/gitlab-ci-build-image) le fait à son étape 02 : son image, sa commande et sa variable d'environnement.
```

```hint
Le registre attend un nom `$CI_REGISTRY_IMAGE:<tag>` et des identifiants : `$CI_REGISTRY_USER` et `$CI_JOB_TOKEN`, écrits dans `~/.docker/config.json`. Le tag est une variable prédéfinie de GitLab.
```

```verify
# Contrôle 03 : le registre du projet a l'image du dernier commit de main, et chaque image du pipeline est épinglée
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
echo "$Y" | grep -qE 'docker:[^[:space:]]*dind' && { echo "ÉCHEC : le .gitlab-ci.yml de main sur GitLab lance Docker in Docker (dind), qu'exclut le cahier des charges. Corrigez-le, puis poussez main."; exit 1; }
# Les images des jobs et des services ; une valeur $VARIABLE est résolue dans les variables du fichier
I=$(echo "$Y" | awk '
  function ind(l) { match(l, /^[[:space:]]*/); return RLENGTH }
  function out(v) { gsub(/["'\'']/, "", v); sub(/[[:space:]]+$/, "", v); if (v != "") print v }
  blk && ind($0) <= bi && $0 !~ /^[[:space:]]*$/ { blk=0 }
  blk && /^[[:space:]]*name:/ { v=$0; sub(/^[[:space:]]*name:[[:space:]]*/, "", v); out(v); blk=0; next }
  svc && /^[[:space:]]*-/ {
    if (li < 0) li=ind($0)
    if (ind($0) == li) { v=$0; sub(/^[[:space:]]*-[[:space:]]*/, "", v); if (v ~ /^name:/) sub(/^name:[[:space:]]*/, "", v); if (v !~ /^[a-z_]+:/ && v !~ /^\{/) out(v); else if (v ~ /^\{/) { sub(/.*name:[[:space:]]*/, "", v); sub(/[,}].*/, "", v); out(v) } }
    next }
  svc && $0 !~ /^[[:space:]]*$/ && ind($0) <= si { svc=0 }
  svc && /^[[:space:]]*name:/ && li >= 0 && ind($0) == li + 2 { v=$0; sub(/^[[:space:]]*name:[[:space:]]*/, "", v); out(v); next }
  svc { next }
  /^[[:space:]]*services:[[:space:]]*\[/ { v=$0; sub(/^[^[]*\[/, "", v); sub(/\].*/, "", v); n=split(v, a, ","); for (k=1;k<=n;k++) { x=a[k]; sub(/^[[:space:]]*/, "", x); sub(/.*name:[[:space:]]*/, "", x); sub(/[[:space:]]*}.*/, "", x); out(x) }; next }
  /^[[:space:]]*services:[[:space:]]*$/ { svc=1; si=ind($0); li=-1; next }
  /^[[:space:]]*image:[[:space:]]*\{/ { v=$0; sub(/.*name:[[:space:]]*/, "", v); sub(/[,}].*/, "", v); out(v); next }
  /^[[:space:]]*image:[[:space:]]*$/ { blk=1; bi=ind($0); next }
  /^[[:space:]]*image:[[:space:]]*[^[:space:]]/ { v=$0; sub(/^[[:space:]]*image:[[:space:]]*/, "", v); out(v) }')
for i in $I; do
  case "$i" in *:latest|*:latest@*) echo "ÉCHEC : l'image $i porte le tag latest : épinglez une version."; exit 1 ;; esac
  case "$i" in
    \$*) V=$(echo "$i" | sed -E 's/^\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?.*/\1/'); R=$(echo "$i" | sed -E 's/^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?//')
         X=$(echo "$Y" | sed -nE "s/^[[:space:]]+$V:[[:space:]]*[\"']?([^\"' ]+).*/\1/p" | head -1)
         [ -n "$X" ] || continue; i="$X$R" ;;
  esac
  case "$i" in
    *:latest|*:latest@*) echo "ÉCHEC : l'image $i porte le tag latest : épinglez une version."; exit 1 ;;
    *@sha256:*) ;;
    *) echo "${i##*/}" | grep -q ':' || { echo "ÉCHEC : l'image $i n'a pas de tag : épinglez une version."; exit 1; } ;;
  esac
done
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "registry/repositories?tags=true&per_page=100") || exit 1
echo "$J" | grep -q "\"name\":\"$H\"" || { echo "ÉCHEC : le registre du projet n'a pas d'image taguée $H, le commit de main. Deploy > Container Registry montre les tags présents."; exit 1; }
echo "Contrôle 03 réussi : l'image du commit ${H%"${H#???????}"} est au registre, et les images du pipeline sont épinglées."
```

````solution
`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
build-image:
  stage: image
  needs: [unit-tests]
  image:
    name: moby/buildkit:v0.35.1-rootless@sha256:7d02292556e66feea6d2d89b7ec143503b57e4f59a4efc6b7ece8547e4d3e5be
    entrypoint: [""]
  variables:
    BUILDKITD_FLAGS: --oci-worker-no-process-sandbox
    IMAGE: "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
  before_script:
    - mkdir -p ~/.docker
    - echo "{\"auths\":{\"$CI_REGISTRY\":{\"username\":\"$CI_REGISTRY_USER\",\"password\":\"$CI_JOB_TOKEN\"}}}" > ~/.docker/config.json
  script:
    - buildctl-daemonless.sh build
        --frontend dockerfile.v0
        --local context=.
        --local dockerfile=.
        --output type=image,name=$IMAGE,push=true
```
````

# Tâche 4 : des scans qui bloquent

## Trivy sur l'image et sur le Dockerfile

<!-- goal: secure -->

Dans `atelier/calculatrice/.gitlab-ci.yml`, ajoutez deux scans Trivy : l'image du commit, et la configuration du dépôt (le `Dockerfile`). Chacun fait échouer son job sur un problème critique. Poussez sur `main`.

**Critères :**

1. Un job lance `trivy image` sur l'image du commit, un autre `trivy config` sur le dépôt, chacun avec `--exit-code 1`, écrits en clair dans le `script` du job ou du modèle qu'il étend directement (`extends`, sans ancre YAML).
2. Aucun des deux ne laisse passer un échec (`allow_failure: true`, `|| true`).
3. Les deux sont verts dans le pipeline du dernier commit de `main`.

```hint
L'image `aquasec/trivy` a pour point d'entrée `trivy` : vide-le (`entrypoint: [""]`) pour que GitLab lance votre script. Pour lire l'image dans le registre, Trivy prend ses identifiants dans `TRIVY_USERNAME` et `TRIVY_PASSWORD`.
```

```hint
`--severity CRITICAL --ignore-unfixed` ne retient que les vulnérabilités critiques qu'une version corrige : celles qu'on peut traiter tout de suite. Si le scan en trouve une dans l'image de base, mettez à jour la ligne `FROM` du `Dockerfile` : elle fige une version exacte, qui vieillit.
```

> ⚖️ **Deux seuils différents.** Sur l'image, `--ignore-unfixed` écarte les vulnérabilités qu'aucune version ne corrige encore : bloquer le pipeline sur elles le bloquerait sans rien qu'on puisse y faire. Sur le `Dockerfile`, chaque problème se corrige d'une ligne (un utilisateur non root, une image épinglée) : le seuil peut descendre à `HIGH`.

```verify
# Contrôle 04 : Trivy scanne l'image du commit et la configuration, ses jobs bloquent le pipeline, et ils sont verts sur main
# Poids : 2
D=atelier/calculatrice
F="$D/.gitlab-ci.yml"
[ -f "$F" ] || { echo "ÉCHEC : il n'y a pas de $F."; exit 1; }
# Le fichier lu est celui de main sur GitLab, celui que le pipeline a joué
git -C "$D" fetch -q origin 2>/dev/null
Y=$(git -C "$D" show origin/main:.gitlab-ci.yml 2>/dev/null | sed -E '/^[[:space:]]*#/d; s/[[:space:]]+#.*$//')
[ -n "$Y" ] || { echo "ÉCHEC : main, sur GitLab, n'a pas de .gitlab-ci.yml : commitez-le et poussez main."; exit 1; }
U=$(printf '\037')
# Chaque bloc de premier niveau sur une ligne : nom, extends et texte, séparés par le caractère 0x1f.
# Un nom entre guillemets ou suivi d'une ancre (&nom) est reconnu ; extends en ligne ou en liste.
B=$(echo "$Y" | awk -v U="$U" '
  function flush() { if (n!="") print n U e U t }
  /^[^[:space:]]/ { flush(); n=$0; sub(/[[:space:]]*(&[^[:space:]]+)?[[:space:]]*$/, "", n); sub(/:$/, "", n); gsub(/^["'\'']|["'\'']$/, "", n); e=""; t=""; x=0; next }
  x && /^[[:space:]]+-[[:space:]]*/ { v=$0; sub(/^[[:space:]]+-[[:space:]]*/, "", v); e=e "," v; next }
  { x=0 }
  /^[[:space:]]+extends:/ { v=$0; sub(/^[[:space:]]+extends:[[:space:]]*/, "", v); gsub(/[][ "'\'']/, "", v); e=v; x=(v=="") }
  { t=t " " $0 }
  END { flush() }')
G=$(echo "$B" | awk -F"$U" '$1=="variables" || $1=="default" {print $3}')
JOBS=""
for k in image config; do
  case $k in image) R='trivy([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+(image|i)([[:space:]]|$)' ;; config) R='trivy([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+(config|conf)([[:space:]]|$)' ;; esac
  M=$(echo "$B" | awk -F"$U" -v U="$U" -v R="$R" '
    { name[NR]=$1; ext[NR]=$2; txt[NR]=$3; by[$1]=$3 }
    END { for (i=1;i<=NR;i++) { if (name[i] ~ /^\./ || name[i] ~ /^(variables|default|stages|workflow|include)$/) continue
          full=txt[i]; n=split(ext[i], es, ","); for (x=1;x<=n;x++) if (es[x]!="") full=full " " by[es[x]]
          if (full ~ R) print name[i] U full } }')
  [ -n "$M" ] || { echo "ÉCHEC : aucun job ne lance trivy $k dans le .gitlab-ci.yml de main sur GitLab (écrit en clair dans le job ou dans le modèle qu'il étend directement). Corrigez-le, puis poussez main."; exit 1; }
  echo "$M" | while IFS="$U" read -r n t; do
    echo "$t" | grep -qE -- '--exit-code[ =]1|TRIVY_EXIT_CODE:[[:space:]]*"?1' || { echo "ÉCHEC : le job $n lance trivy $k sans --exit-code 1 : il signale sans jamais faire échouer le job."; exit 1; }
    echo "$t" | grep -qE '\|\|[[:space:]]*(true|:|exit 0)([[:space:]]|$)|;[[:space:]]*(true|:)([[:space:]]|$)|exit_codes:' && { echo "ÉCHEC : le job $n peut laisser passer un échec (|| true, ; true ou allow_failure: exit_codes) : un scan doit bloquer."; exit 1; }
    if [ "$k" = image ]; then
      W="$t"; for v in $(echo "$t" | grep -oE '\$\{?[A-Za-z_][A-Za-z0-9_]*' | tr -d '${' | sort -u); do W="$W $(echo "$t $G" | grep -oE "$v:[[:space:]]*[^ ]+" | head -1)"; done
      echo "$W" | grep -q 'CI_COMMIT_SHA' || { echo "ÉCHEC : le job $n ne scanne pas l'image du commit (\$CI_REGISTRY_IMAGE:\$CI_COMMIT_SHA, directement ou par une variable)."; exit 1; }
    fi
  done || exit 1
  JOBS="$JOBS$(echo "$M" | cut -d"$U" -f1)
"
done
H=$(git -C "$D" rev-parse -q --verify origin/main) || { echo "ÉCHEC : main n'est pas sur GitLab."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines?sha=$H&ref=main&per_page=1") || exit 1
P=$(echo "$J" | sed -nE 's/^\[\{"id":([0-9]+).*/\1/p')
[ -n "$P" ] || { echo "ÉCHEC : le dernier commit de main n'a pas de pipeline (voir le contrôle 01)."; exit 1; }
J=$(sh atelier/tools/api.sh "pipelines/$P/jobs?per_page=100") || exit 1
L=$(echo "$J" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE "s/^[0-9]+,\"status\":\"([a-z_]+)\",\"stage\":\"[^\"]+\",\"name\":\"([^\"]+)\".*\"allow_failure\":(true|false).*/\2$U\1$U\3/p")
echo "$JOBS" | sort -u | while IFS= read -r j; do
  [ -n "$j" ] || continue
  S=$(echo "$L" | awk -F"$U" -v j="$j" '$1==j {print $2 " " $3; exit}')
  [ -n "$S" ] || { echo "ÉCHEC : le job $j n'a pas tourné dans le pipeline $P de main."; exit 1; }
  [ "${S#* }" = false ] || { echo "ÉCHEC : le job $j a allow_failure : son échec ne bloquerait pas le pipeline."; exit 1; }
  [ "${S% *}" = success ] || { echo "ÉCHEC : le job $j du pipeline $P de main est à l'état ${S% *} ; on attend success."; exit 1; }
done || exit 1
echo "Contrôle 04 réussi : $(echo "$JOBS" | sort -u | grep . | tr '\n' ',' | sed 's/,$//; s/,/, /g') scannent et bloquent, et sont verts sur main."
```

````solution
`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
trivy-image:
  stage: image
  needs: [build-image]
  image:
    name: aquasec/trivy:0.76.1@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
    entrypoint: [""]
  variables:
    TRIVY_USERNAME: $CI_REGISTRY_USER
    TRIVY_PASSWORD: $CI_JOB_TOKEN
  script:
    - trivy image --severity CRITICAL --ignore-unfixed --exit-code 1 "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"

trivy-config:
  stage: test
  needs: []
  image:
    name: aquasec/trivy:0.76.1@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
    entrypoint: [""]
  script:
    - trivy config --severity HIGH,CRITICAL --exit-code 1 .
```
````

# Tâche 5 : une review app par merge request

## La review app d'une merge request ouverte

<!-- goal: deploy, run -->

Dans `atelier/calculatrice/.gitlab-ci.yml`, ajoutez un job qui déploie une review app pour chaque merge request, dans un environnement `review/…` propre à la branche, et le job qui l'arrête. La review app est la page `review/index.html` : publiez-la en artefact, dans `public/`, avec `operations.js` et `node_modules/lodash/lodash.min.js` à côté d'elle, et remplacez `__REF__` et `__SHA__` par la branche et le commit. gitlab.io sert l'artefact d'un projet public à l'adresse `https://<groupe>.gitlab.io/-/<projet>/-/jobs/<id du job>/artifacts/public/index.html`.

Puis, sur une branche nouvelle, changez quelque chose de visible (le titre de la page, une opération), ouvrez une merge request vers `main`, et poussez **un second commit** une fois la merge request ouverte.

**Critères :**

1. La merge request ouverte affiche sa review app, dans un environnement nommé `review/` suivi de la branche réduite pour une URL, à l'état *available*, avec une adresse.
2. Le dernier commit de la branche n'a qu'un pipeline, celui de la merge request : l'objectif 1 tient.
3. L'environnement a un `on_stop` et un `auto_stop_in`.

```hint
Le nom de l'environnement se construit avec la variable prédéfinie qui donne la branche réduite pour une URL. Le job de déploiement et le job d'arrêt portent le même `environment: name` ; le second a `action: stop`, et le premier le désigne par `on_stop`.
```

```hint
Le job d'arrêt ne doit pas tourner seul à chaque pipeline, ni bloquer le pipeline en attendant qu'on le lance : ses `rules` le disent. Et il n'a besoin d'aucun fichier du dépôt, dont la branche est peut-être déjà supprimée : une variable de GitLab règle la façon dont le job récupère le dépôt.
```

```verify
# Contrôle 05 : une merge request ouverte a sa review app, et son dernier commit n'a qu'un pipeline, de merge request
# Poids : 1
J=$(sh atelier/tools/api.sh "merge_requests?state=opened&per_page=1") || exit 1
B=$(echo "$J" | grep -oE '"source_branch":"[^"]+"' | head -1 | cut -d'"' -f4)
H=$(echo "$J" | grep -oE '"sha":"[0-9a-f]{40}"' | head -1 | cut -d'"' -f4)
[ -n "$B" ] || { echo "ÉCHEC : le projet n'a aucune merge request ouverte."; exit 1; }
G=$(printf '%s' "$B" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]/-/g' | cut -c1-63 | sed -E 's/^-+//; s/-+$//')
E=$(sh atelier/tools/api.sh "environments?name=review/$G") || exit 1
echo "$E" | grep -q '"state":"available"' || { echo "ÉCHEC : l'environnement review/$G de la branche $B n'est pas available (le nom attendu est review/ suivi de la branche réduite pour une URL, \$CI_COMMIT_REF_SLUG) : $(echo "$E" | grep -oE '"state":"[a-z]+"' | head -1 || echo absent)."; exit 1; }
echo "$E" | grep -qE '"external_url":"https?://' || { echo "ÉCHEC : l'environnement review/$G n'a pas d'url : la merge request ne pourra pas l'ouvrir."; exit 1; }
P=$(sh atelier/tools/api.sh "pipelines?sha=$H&per_page=20") || exit 1
L=$(echo "$P" | sed -E 's/(^\[|,)\{"id":/\n/g' | sed -nE 's/^([0-9]+),"iid".*"source":"(push|merge_request_event)".*/\1 \2/p')
[ "$(echo "$L" | grep -c .)" -eq 1 ] && echo "$L" | grep -q ' merge_request_event$' || { echo "ÉCHEC : le dernier commit de $B a ces pipelines ; on en attend un seul, de merge request :"; echo "$L"; exit 1; }
echo "Contrôle 05 réussi : la merge request de $B a sa review app review/$G, et un seul pipeline par commit."
```

````solution
`atelier/calculatrice/.gitlab-ci.yml` :

```yaml
deploy:review:
  extends: .npm
  stage: review
  needs: [unit-tests]
  interruptible: false
  script:
    - mkdir -p public
    - cp operations.js node_modules/lodash/lodash.min.js public/
    - sed -e "s/__REF__/$CI_COMMIT_REF_NAME/g" -e "s/__SHA__/$CI_COMMIT_SHORT_SHA/g" review/index.html > public/index.html
  artifacts:
    paths:
      - public/
    expire_in: 1 week
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    url: https://$CI_PROJECT_ROOT_NAMESPACE.gitlab.io/-/$CI_PROJECT_NAME/-/jobs/$CI_JOB_ID/artifacts/public/index.html
    on_stop: stop:review
    auto_stop_in: 1 day
  resource_group: review/$CI_COMMIT_REF_SLUG
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"

stop:review:
  stage: review
  needs: []
  variables:
    GIT_STRATEGY: none
  script:
    - echo "Arrêt de review/$CI_COMMIT_REF_SLUG"
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    action: stop
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      when: manual
      allow_failure: true
```
````

## Une review app qui s'arrête à la fusion

<!-- goal: deploy -->

Une merge request fusionnée n'a plus besoin de sa review app : fusionnez la vôtre, et son environnement doit s'arrêter seul. Puis ouvrez-en une **seconde**, depuis une autre branche, poussez-y un second commit une fois la merge request ouverte, et laissez-la ouverte avec sa review app : c'est le rendu attendu.

**Critères :**

1. La review app de la merge request fusionnée est à l'état *stopped*.
2. La seconde merge request est ouverte, avec sa review app *available* : relancez le contrôle 05, il regarde la merge request ouverte.

```hint
Avec des pipelines de merge request, GitLab arrête l'environnement quand la merge request est fusionnée ou fermée : il lance le job désigné par `on_stop`.
```

```verify
# Contrôle 06 : la review app de la merge request fusionnée est arrêtée, et le pipeline sait l'arrêter seul
# Poids : 1
F=atelier/calculatrice/.gitlab-ci.yml
grep -qE '^[[:space:]]*on_stop:' "$F" || { echo "ÉCHEC : aucun environment n'a de on_stop dans $F."; exit 1; }
grep -qE '^[[:space:]]*auto_stop_in:' "$F" || { echo "ÉCHEC : aucun environment n'a d'auto_stop_in dans $F."; exit 1; }
J=$(sh atelier/tools/api.sh "merge_requests?state=merged&per_page=1") || exit 1
B=$(echo "$J" | grep -oE '"source_branch":"[^"]+"' | head -1 | cut -d'"' -f4)
[ -n "$B" ] || { echo "ÉCHEC : le projet n'a aucune merge request fusionnée."; exit 1; }
G=$(printf '%s' "$B" | tr 'A-Z' 'a-z' | sed -E 's/[^a-z0-9]/-/g' | cut -c1-63 | sed -E 's/^-+//; s/-+$//')
E=$(sh atelier/tools/api.sh "environments?name=review/$G") || exit 1
S=$(echo "$E" | grep -oE '"state":"[a-z]+"' | head -1 | cut -d'"' -f4)
case "$S" in
  stopped) echo "Contrôle 06 réussi : review/$G, de la branche fusionnée $B, est arrêté." ;;
  stopping) echo "ÉCHEC : review/$G s'arrête encore (stopping) : relancez le contrôle dans une minute."; exit 1 ;;
  *) echo "ÉCHEC : review/$G, de la branche fusionnée $B, est à l'état ${S:-absent} ; on attend stopped."; exit 1 ;;
esac
```

# Pour finir

Votre pipeline livre la calculatrice : un pipeline par changement, des jobs qui partent dès qu'ils peuvent, des scans qui bloquent, une image par commit et une review app par merge request. Pour aller plus loin, sans contrôle : mettez le déploiement de la review app dans un vrai conteneur, comme l'étape 05 du lab [Une review app par merge request](https://byte-layers.com/fr/labs/gitlab-review-environments), ou ajoutez un job qui retague l'image `:<sha>` du commit de `main` en `:main` sans la reconstruire.

Pour ranger, supprimez le jeton de votre disque, puis révoquez-le sur gitlab.com (**Edit profile**, **Personal access tokens**, le menu ⋮ de sa ligne, **Revoke**) :

```exec
label: "Supprimer le jeton"
---
rm -f atelier/.jeton-gitlab
```

Le projet `calculatrice-livraison` est votre rendu : gardez-le tant qu'on peut le regarder, puis supprimez-le (**Settings**, **General**, **Advanced**, **Delete project**).
