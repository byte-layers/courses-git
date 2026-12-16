---
title: "05 - Un modèle pour les jobs Node, dans son propre fichier"
description: "Réserver npm ci et le cache aux jobs Node avec un job caché et extends, voir un before_script remplacé faire échouer un job puis le réparer avec !reference, ranger le modèle dans un fichier inclus, puis ranger le projet."
---

Le réglage de l'étape 04 vit sous `default` : il s'applique à tous les jobs, même à ceux qui n'installent rien. Cette étape le range dans un **modèle** que seuls les jobs Node reprennent, puis sort ce modèle du fichier principal.

## 05.1 - Partager un modèle avec un job caché et extends

<!-- goal: run, observe -->

Un job dont le nom commence par un point, comme `.npm`, est un **job caché** : GitLab ne le lance jamais. Il sert de modèle. Un job qui écrit `extends: .npm` reprend son contenu, puis y ajoute ou y remplace ses propres clés. `atelier/pipelines/05-extends.yml` déplace le cache et `npm ci` de `default` vers `.npm` :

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
  # … script et artifacts inchangés

integration-tests:
  extends: .npm
  stage: test
  needs: [build-app]
  before_script:
    - echo "Démarrage du service simulé"
  # … script inchangé
```

| Élément | Rôle |
|---|---|
| `.npm` | le modèle : le cache et `npm ci` ; `default` ne garde que l'image et `interruptible` |
| `policy: pull` | les jobs qui étendent `.npm` restaurent le cache, sans le sauver à la fin |
| `extends: .npm` | sur les quatre jobs Node seulement : `package` et `livrer` ne restaurent plus rien |
| `cache: policy: pull-push` dans `build-app` | `build-app` est le seul à sauver le cache : sa clé `policy` remplace celle du modèle, et le reste du `cache` du modèle est gardé |
| `before_script` dans `integration-tests` | une ligne propre à ce job, qui annonce le démarrage d'un service |

Copiez ce pipeline à la place de celui de la calculatrice :

```exec
label: "Prendre le pipeline extends de l'étape 05"
---
cp atelier/pipelines/05-extends.yml atelier/calculatrice/.gitlab-ci.yml
```

Regardez `integration-tests` dans le fichier copié avant de le pousser.

```quiz
prompt: "Avant de pousser : que devient integration-tests, qui étend .npm mais a son propre before_script ?"
answers:
  - "Il lance npm ci, puis l'echo : extends ajoute ses lignes à celles du modèle"
  - "Le pipeline est refusé : un job ne peut pas redéfinir une clé de son modèle"
  - "Il ne lance que l'echo : son before_script remplace celui du modèle, et le job échoue faute de lodash"
correct: 3
explanation: "extends fusionne les dictionnaires clé par clé, mais une liste n'est pas fusionnée : celle du job remplace celle du modèle. Le before_script du job n'a plus npm ci, et la calculatrice a besoin de lodash."
```

Publiez-le sur `main` :

```exec
label: "Publier le modèle .npm"
---
(cd atelier/calculatrice && git commit -am "Un modèle .npm pour les jobs Node" && git push)
```

Quand le pipeline est fini, regardez l'état de `integration-tests` :

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

`integration-tests` est en échec. Son log, dans **Build**, **Jobs**, n'a pas de `npm ci` et finit sur `Error: Cannot find module 'lodash'`.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
grep -q 'Démarrage du service simulé' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'est pas celui de 05.1 : copiez atelier/pipelines/05-extends.yml."; exit 1; }
echo "$OUT" | grep -q '^integration-tests failed ' || { echo "integration-tests n'est pas en échec dans le dernier pipeline de main : $(echo "$OUT" | grep '^integration-tests'). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "integration-tests échoue : son before_script a remplacé celui du modèle."
```

## 05.2 - Reprendre les lignes du modèle avec !reference

<!-- goal: run, observe -->

`!reference [.npm, before_script]` insère, à cet endroit, les lignes de `before_script` du modèle `.npm`. `atelier/pipelines/05-reference.yml` répare `integration-tests` ainsi :

```yaml
integration-tests:
  extends: .npm
  stage: test
  needs: [build-app]
  before_script:
    - !reference [.npm, before_script]
    - echo "Démarrage du service simulé"
```

Copiez-le à la place du pipeline de la calculatrice :

```exec
label: "Prendre le pipeline !reference de l'étape 05"
---
cp atelier/pipelines/05-reference.yml atelier/calculatrice/.gitlab-ci.yml
```

Puis publiez-le sur `main` : le pipeline doit repasser au vert.

```exec
label: "Publier la réparation"
---
(cd atelier/calculatrice && git commit -am "Reprendre npm ci avec !reference" && git push)
```

🧪 **Expérience.** Le pipeline que GitLab exécute est celui du fichier, une fois `extends` et `!reference` résolus. Ouvrez **Build**, **Pipeline editor**, onglet **Full configuration** : il montre cette configuration complète. Cherchez `integration-tests` : son `before_script` a deux lignes, `npm ci` puis l'`echo`, et son `cache` est celui du modèle. Cherchez `build-app` : sa `policy` est `pull-push`, avec la clé et le chemin du modèle.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
grep -q '!reference \[.npm, before_script\]' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas !reference : copiez atelier/pipelines/05-reference.yml."; exit 1; }
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "integration-tests reprend npm ci du modèle, le pipeline est vert."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Dans la configuration complète, quelle est la policy du cache de lint ?"
    answers:
      - "pull-push, la politique par défaut de GitLab"
      - "pull, celle du modèle .npm, que lint ne redéfinit pas"
      - "lint n'a pas de cache : extends ne recopie pas le cache"
    correct: 2
    explanation: "lint reprend tout le modèle, cache compris, et ne redéfinit rien du cache : sa policy est pull. Seul build-app, qui redéfinit policy, sauve le cache."
  - prompt: "Vous ajoutez une option à la commande npm ci du modèle .npm. Combien de lignes changez-vous ?"
    answers:
      - "Une : les quatre jobs Node la reprennent du modèle, integration-tests par !reference"
      - "Quatre : une par job Node"
      - "Deux : le modèle et integration-tests, qui a son propre before_script"
    correct: 1
    explanation: "C'est le but du modèle : la commande n'est écrite qu'une fois. !reference ne recopie pas les lignes, il les reprend du modèle à chaque lecture du fichier."
```

## 05.3 - Ranger le modèle dans un fichier inclus

<!-- goal: run -->

Le modèle `.npm` peut servir à d'autres fichiers de pipeline, ou à d'autres projets. `include` assemble plusieurs fichiers en un seul pipeline. `atelier/pipelines/ci/npm.yml` contient le modèle seul, et `atelier/pipelines/05-include.yml` le pipeline sans le modèle, avec ces lignes en tête :

```yaml
include:
  - local: ci/npm.yml
```

`local:` désigne un fichier du même dépôt, depuis sa racine. Copiez les deux fichiers dans la calculatrice :

```exec
label: "Prendre le pipeline include et le modèle"
---
mkdir -p atelier/calculatrice/ci && cp atelier/pipelines/ci/npm.yml atelier/calculatrice/ci/npm.yml && cp atelier/pipelines/05-include.yml atelier/calculatrice/.gitlab-ci.yml
```

Le fichier principal n'a plus de `.npm`, mais ses jobs l'étendent toujours : GitLab lit `ci/npm.yml` avant de résoudre `extends` et `!reference`.

```exec
label: "Publier le modèle dans son fichier"
---
(cd atelier/calculatrice && git add ci/npm.yml && git commit -am "Le modèle .npm dans ci/npm.yml" && git push)
```

```verify
D=atelier/calculatrice
[ -f "$D/ci/npm.yml" ] && grep -q '^\.npm:' "$D/ci/npm.yml" || { echo "$D/ci/npm.yml est absent ou n'a pas le modèle .npm : copiez-le (bloc ci-dessus)."; exit 1; }
grep -q 'local: ci/npm.yml' "$D/.gitlab-ci.yml" || { echo "$D/.gitlab-ci.yml n'inclut pas ci/npm.yml : copiez atelier/pipelines/05-include.yml."; exit 1; }
git -C "$D" ls-files --error-unmatch ci/npm.yml >/dev/null 2>&1 || { echo "ci/npm.yml n'est pas commité : git add ci/npm.yml, puis commit et push, dans $D."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "Le modèle vit dans ci/npm.yml, et le pipeline est vert."
```

Rouvrez l'onglet **Full configuration** : la configuration complète est la même qu'en 05.2. `include` ne change rien à ce qui s'exécute, seulement à la façon de ranger les fichiers.

⚖️ **Remarque.** `include` prend aussi un fichier d'un autre projet (`project:`), une adresse (`remote:`) ou un modèle fourni par GitLab (`template:`). Pour partager un morceau de pipeline entre beaucoup de projets, GitLab propose les **CI/CD Components** : un composant est publié depuis un projet, avec un numéro de version, et des paramètres (`inputs`) vérifiés à la création du pipeline. Un projet l'importe avec `include: - component:`, et le **CI/CD Catalog** de gitlab.com les recense. Ici, un fichier local suffit : le modèle ne sert qu'à ce projet.

⚖️ **Remarque.** Avant `extends`, on factorisait avec les **ancres YAML** (`&npm`, `<<: *npm`). Elles marchent encore, mais seulement dans un même fichier : une ancre ne traverse pas un `include`. `extends` et `!reference`, eux, sont résolus par GitLab après l'assemblage des fichiers.

## 05.4 - Ranger

Le projet `calculatrice-rapide` ne sert plus. Supprimez-le sur gitlab.com : **Settings**, **General**, **Advanced**, **Delete project**. gitlab.com le garde quelques jours avant de l'effacer pour de bon.

Si vous avez créé un jeton en 01.2, supprimez son fichier, puis révoquez-le sur gitlab.com : **Edit profile**, **Personal access tokens**, **Revoke** sur sa ligne.

```bash
rm -f atelier/.jeton-gitlab
```

Votre dossier `atelier/` reste sur votre poste, avec l'historique Git de la calculatrice. Supprimez-le si vous voulez repartir du kit :

```bash
rm -rf atelier
```

## Récap

| Retouche | Ce qu'elle change |
|---|---|
| `workflow:rules` avec `$CI_OPEN_MERGE_REQUESTS` | un seul pipeline par commit : celui de merge request quand une merge request est ouverte, celui de branche sinon |
| `needs: []`, `needs: [build-app]` | un job part dès que les jobs dont il a besoin sont finis ; la durée devient celle du plus long chemin |
| `interruptible: true` | un pipeline rendu inutile par un commit plus récent est annulé |
| `cache:key:files: [package-lock.json]` et `npm ci --cache .npm` | les paquets npm se gardent d'un pipeline à l'autre, tant que le lockfile ne change pas |
| `.npm` et `extends` | le réglage des jobs Node n'est écrit qu'une fois, et ne s'applique qu'à eux ; un seul job sauve le cache |
| `!reference` | reprend des lignes du modèle là où une liste du job remplacerait la sienne |
| `include: local:` | range le modèle dans son propre fichier, sans changer ce qui s'exécute |
