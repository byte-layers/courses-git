---
title: "04 - Scanner l'image et le Dockerfile"
description: "Ajouter deux jobs Trivy, l'un sur l'image poussée, l'autre sur le Dockerfile ; remettre une vieille image de base et voir trivy-image échouer alors que l'image est déjà dans le registre ; retirer USER et voir trivy-config échouer."
---

L'image contient bien plus que la calculatrice : un système Debian, Node.js, npm et leurs bibliothèques. Une faille dans l'une d'elles est une faille de l'image. **Trivy** compare chaque paquet de l'image à des bases de vulnérabilités connues (CVE), et vérifie aussi les erreurs de configuration d'un `Dockerfile`. Deux expériences le montrent : une vieille image de base, puis un `Dockerfile` sans `USER`.

## 04.1 - Scanner l'image poussée

<!-- goal: run, observe -->

🧪 **Expérience.** `atelier/pipelines/04-scans.yml` reprend le pipeline qui pousse, tag compris, et ajoute deux jobs au stage `image` :

```yaml
trivy-image:
  stage: image
  needs: [build-image]       # scanne l'image que build-image vient de pousser
  image:
    name: aquasec/trivy:0.76.1@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
    entrypoint: [""]
  variables:
    TRIVY_USERNAME: $CI_REGISTRY_USER    # Trivy lit l'image dans le registre,
    TRIVY_PASSWORD: $CI_JOB_TOKEN        # avec le jeton du job
    TRIVY_CACHE_DIR: .trivycache/
  cache:                     # la base de vulnérabilités, gardée d'un pipeline à l'autre
    key: trivy-db
    paths:
      - .trivycache/
    when: always
  script:
    - trivy image --severity CRITICAL --ignore-unfixed --exit-code 1 "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"

trivy-config:
  stage: image
  needs: []                  # lit le Dockerfile, sans attendre l'image
  image:
    name: aquasec/trivy:0.76.1@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
    entrypoint: [""]
  script:
    - trivy config --severity HIGH,CRITICAL --exit-code 1 .
```

| Option | Rôle |
|---|---|
| `trivy image` | télécharge l'image du registre et liste ses paquets, système et Node |
| `--severity CRITICAL` | ne retient que les vulnérabilités critiques |
| `--ignore-unfixed` | ignore celles qui n'ont pas encore de correctif : on ne peut rien y faire aujourd'hui |
| `--exit-code 1` | sort en erreur s'il en reste une : le job passe au rouge |
| `trivy config` | relit les fichiers de configuration du dossier, ici le `Dockerfile`, selon des règles de bonnes pratiques |
| `--severity HIGH,CRITICAL` | n'échoue que sur les écarts graves |

Copiez le pipeline et publiez-le :

```exec
label: "Copier et publier le pipeline avec scans"
---
cp atelier/pipelines/04-scans.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Scanne l'image et le Dockerfile" && git push)
```

Les deux jobs passent au vert. Le log de `trivy-image` se termine par un tableau, une ligne par partie de l'image, avec `0` vulnérabilité critique corrigeable ; celui de `trivy-config` affiche `0` écart grave pour le `Dockerfile`.

![Le tableau Report Summary du log de trivy-image : 0 vulnérabilité critique corrigeable pour l'image Debian 12 et pour chaque paquet Node (projet de test calculatrice-image-r7, décembre 2026)](assets/04-1-trivy-image-summary.webp)

Remettez maintenant une **vieille image de base**. `atelier/experiences/Dockerfile.ancienne-base` est le même `Dockerfile`, sur `node:16-bullseye-slim`, une version de Node en fin de vie depuis 2023 :

```quiz
prompt: "Avant de lancer : avec Node 16 sur Debian 11, que va faire le pipeline ?"
answers:
  - "build-image échoue : Trivy refuse de construire une image vulnérable"
  - "build-image pousse l'image, puis trivy-image échoue"
  - "Tout reste vert : la calculatrice n'a pas changé"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans la vue du pipeline et dans le registre."
```

Copiez ce `Dockerfile` à la place de celui de la calculatrice, puis publiez :

```exec
label: "Remettre une vieille image de base et publier"
---
cp atelier/experiences/Dockerfile.ancienne-base atelier/calculatrice/Dockerfile && (cd atelier/calculatrice && git commit -am "Image de base : Node 16" && git push)
```

`build-image` passe au vert, puis `trivy-image` échoue. Son log liste les vulnérabilités critiques, par exemple :

```text
calculatrice-image:… (debian 11.7)
Total: 6 (CRITICAL: 6)
│ libgnutls30 │ CVE-2026-33845 │ CRITICAL │ …
Node.js (node-pkg)
Total: 1 (CRITICAL: 1)
│ tar (package.json) │ CVE-2026-59873 │ CRITICAL │ …
```

![La vue du pipeline après le passage à Node 16 : dans le stage image, build-image et trivy-config sont verts, trivy-image est rouge (projet de test calculatrice-image-r7, décembre 2026)](assets/04-1-pipeline-trivy-rouge.webp)

Les noms et numéros changent avec la base de vulnérabilités, mise à jour chaque jour : ce qui compte, c'est le rouge. La même raison peut faire rougir un jour l'image de base récente du lab, quand une faille critique y sera découverte puis corrigée : il faudra alors reconstruire sur une base à jour, et la vérification de cette partie n'exige pas que `trivy-image` soit vert.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "D'où viennent les vulnérabilités trouvées ?"
    answers:
      - "De l'image de base : le système Debian 11 et le npm livrés avec Node 16"
      - "Du code de la calculatrice"
      - "De BuildKit"
    correct: 1
    explanation: "La calculatrice n'a pas changé : seule la ligne FROM a changé. Une image hérite de toutes les failles de sa base, d'où l'intérêt d'une base récente, épinglée par digest et mise à jour."
  - prompt: "trivy-image est rouge. L'image vulnérable est-elle dans le registre ?"
    answers:
      - "Oui : build-image l'a poussée avant le scan, sous le SHA du commit"
      - "Non : le scan rouge l'a retirée"
      - "Non : un job rouge annule les jobs précédents"
    correct: 1
    explanation: "Un job rouge n'efface rien de ce que les jobs précédents ont fait. Le tag de ce commit pointe vers une image vulnérable, et rien n'empêche de la lancer : le pipeline signale, il ne retient pas."
```

Revenez à l'image de base récente : `git revert` crée un commit qui annule le précédent.

```exec
label: "Annuler le changement d'image de base"
---
(cd atelier/calculatrice && git revert --no-edit HEAD && git push)
```

Quand le pipeline du revert est vert, listez les tags du registre :

```exec
label: "Lister les tags du registre"
---
sh atelier/tools/pipeline.sh --tags | grep '^tag '
```

Le tag du commit Node 16 est toujours là : le revert a ajouté une image saine sous un nouveau tag, il n'a pas retiré l'ancienne. Quiconque tire ce tag-là lance l'image vulnérable.

> ⚖️ Pour qu'une image vulnérable ne soit jamais tirée, on la pousse d'abord sous un tag provisoire (`$CI_REGISTRY_IMAGE/tmp:$CI_COMMIT_SHA`), on la scanne, et un dernier job la recopie sous son vrai nom seulement si le scan est vert. Les déploiements ne lisent que les vrais noms. L'outil `crane copy` fait cette copie sans télécharger l'image. 📖 [crane copy](https://github.com/google/go-containerregistry/blob/main/cmd/crane/doc/crane_copy.md)

```verify
grep -q '^FROM node:24' atelier/calculatrice/Dockerfile || { echo "Le Dockerfile n'est pas revenu sur node:24 : relancez le bloc « Annuler le changement d'image de base »."; exit 1; }
git -C atelier/calculatrice log --format=%s | grep -qF 'Revert "Image de base : Node 16"' || { echo "L'expérience n'a pas été jouée, ou pas annulée : publiez l'image de base ancienne, puis annulez ce commit (blocs ci-dessus)."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -qE ' (success|failed)$' || { echo "Le dernier pipeline de main est encore en cours : relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^build-image success$' || { echo "build-image n'est pas vert sur le dernier pipeline : lisez la fin de son log."; exit 1; }
echo "$OUT" | grep -qE '^trivy-image (success|failed)$' || { echo "Le dernier pipeline de main n'a pas lancé trivy-image : avez-vous copié et publié 04-scans.yml, puis le revert ?"; exit 1; }
echo "Le Dockerfile est revenu sur l'image de base récente, et trivy-image l'a scannée."
```

## 04.2 - Faire échouer le scan du Dockerfile

<!-- goal: run, observe -->

🧪 **Expérience.** Le `Dockerfile` de la calculatrice contient `USER node` : le serveur tourne sous un utilisateur ordinaire, pas sous `root`. `atelier/experiences/Dockerfile.sans-user` est le même fichier, sans cette ligne.

```quiz
prompt: "Avant de lancer : sans USER node, qui échouera ?"
answers:
  - "trivy-config : un conteneur qui tourne en root est un écart grave"
  - "build-image : sans USER, l'image ne se construit pas"
  - "trivy-image : root ajoute des vulnérabilités aux paquets"
correct: 1
explanation: "Gardez votre réponse en tête, et vérifiez-la dans la vue du pipeline."
```

Copiez ce `Dockerfile` à la place du vôtre, puis publiez :

```exec
label: "Retirer USER node et publier"
---
cp atelier/experiences/Dockerfile.sans-user atelier/calculatrice/Dockerfile && (cd atelier/calculatrice && git commit -am "Dockerfile sans USER" && git push)
```

`trivy-config` échoue en quelques secondes, avant même la fin de `build-image`. Son log :

```text
Dockerfile (dockerfile)
Tests: 20 (SUCCESSES: 19, FAILURES: 1)
Failures: 1 (HIGH: 1, CRITICAL: 0)

DS-0002 (HIGH): Specify at least 1 USER command in Dockerfile with non-root user as argument
```

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Que reproche DS-0002 au Dockerfile ?"
    answers:
      - "Aucun USER : le serveur tournerait en root dans le conteneur"
      - "L'image de base n'est pas épinglée"
      - "Il manque un HEALTHCHECK"
    correct: 1
    explanation: "Un processus root dans un conteneur qui s'échappe devient root sur la machine. Trivy relève aussi l'absence de HEALTHCHECK, mais en LOW : sous le seuil HIGH, il ne l'affiche pas et n'échoue pas."
  - prompt: "Pourquoi trivy-config a-t-il pu échouer avant même que l'image soit construite ?"
    answers:
      - "Il lit le Dockerfile, pas l'image : needs: [] le lance dès le début du pipeline"
      - "Il a attendu trivy-image"
      - "Il scanne l'image de l'étape 03"
    correct: 1
    explanation: "trivy-config relit la recette, trivy-image le résultat. Le premier répond en quelques secondes ; le second ne voit que ce qui a été construit."
```

Remettez `USER node` en annulant ce dernier commit, comme en 04.1 :

```exec
label: "Annuler le retrait de USER"
---
(cd atelier/calculatrice && git revert --no-edit HEAD && git push)
```

```verify
grep -q '^USER node' atelier/calculatrice/Dockerfile || { echo "Le Dockerfile n'a plus USER node : relancez le bloc « Annuler le retrait de USER »."; exit 1; }
git -C atelier/calculatrice log --format=%s | grep -qF 'Revert "Dockerfile sans USER"' || { echo "L'expérience n'a pas été jouée, ou pas annulée : publiez le Dockerfile sans USER, puis annulez ce commit (blocs ci-dessus)."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -qE ' (success|failed)$' || { echo "Le dernier pipeline de main est encore en cours : relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^trivy-config success$' || { echo "trivy-config n'est pas vert sur le dernier pipeline : le revert a-t-il été publié ?"; exit 1; }
echo "Le Dockerfile repasse le scan : l'image tourne sous un utilisateur ordinaire."
```

📖 [Trivy : Container Image](https://trivy.dev/docs/latest/target/container_image/) · [Trivy : Misconfiguration Scanning](https://trivy.dev/docs/latest/scanner/misconfiguration/) · [DS-0002](https://avd.aquasec.com/misconfig/ds-0002)
