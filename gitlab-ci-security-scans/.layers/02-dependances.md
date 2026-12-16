---
title: "02 - Scanner les dépendances"
description: "Lancer deux jobs donnés qui scannent les dépendances, npm audit et Trivy fs, lire leurs rapports sur la vieille lodash, et voir pourquoi l'un signale en orange et l'autre reste vert."
---

Une application n'est pas faite que de son propre code : la calculatrice embarque lodash, et chaque paquet en embarque d'autres. Un scan de **composition logicielle** (SCA) compare les versions installées à une base de vulnérabilités connues. Cette étape en lance deux, qui ne lisent pas la même base.

## 02.1 - Lancer npm audit et Trivy

<!-- goal: run -->

`atelier/pipelines/02-dependances.yml` reprend le pipeline de départ, ajoute un stage `scan` et deux jobs :

```yaml
npm-audit:
  extends: .npm
  stage: scan
  needs: []
  allow_failure: true
  script:
    - npm audit --omit=dev

trivy-fs:
  stage: scan
  needs: []
  image:
    name: aquasec/trivy:0.76.1
    entrypoint: [""]
  allow_failure: true
  variables:
    TRIVY_CACHE_DIR: .trivycache/
  cache:
    key: trivy-db
    paths:
      - .trivycache/
    when: always
  script:
    - trivy fs --scanners vuln --severity HIGH,CRITICAL .
```

| Élément | Rôle |
|---|---|
| `npm audit --omit=dev` | demande au registre npm les vulnérabilités connues des paquets de `package-lock.json`, sans les dépendances de développement, comme mocha, qui ne partent pas en production |
| `trivy fs … .` | Trivy, scanner d'Aqua Security, lit les fichiers de dépendances du dossier (ici `package-lock.json`) et les compare à sa propre base |
| `--scanners vuln` | ne cherche que les vulnérabilités ; Trivy sait aussi chercher des secrets ou des erreurs de configuration |
| `--severity HIGH,CRITICAL` | n'affiche que les deux niveaux les plus graves |
| `entrypoint: [""]` | l'image de Trivy lance `trivy` d'elle-même ; GitLab a besoin d'un shell pour lancer le `script` |
| cache `trivy-db` | Trivy télécharge sa base à chaque lancement ; le cache la garde d'un pipeline à l'autre ; `when: always` la sauve même si le job échoue |
| `allow_failure: true` | un échec du job est signalé en orange, sans faire échouer le pipeline : pour l'instant, les scans informent |

Copiez ce pipeline à la place de celui de la calculatrice, puis publiez-le :

```exec
label: "Prendre le pipeline de l'étape 02"
---
cp atelier/pipelines/02-dependances.yml atelier/calculatrice/.gitlab-ci.yml
```

Le stage `scan` part dès le début du pipeline, avec `needs: []` sur chaque scan.

```exec
label: "Publier les scans de dépendances"
---
(cd atelier/calculatrice && git commit -am "Scanner les dépendances" && git push)
```

```quiz
prompt: "Avant de regarder : la calculatrice installe lodash 4.17.4. Dans quel état finissent npm-audit et trivy-fs ?"
answers:
  - "Les deux en échec : chacun trouve des vulnérabilités dans lodash"
  - "Les deux réussis : allow_failure les empêche d'échouer"
  - "npm-audit en échec, trivy-fs réussi : les deux trouvent lodash, mais seul npm audit le dit par son code de sortie"
correct: 3
explanation: "npm audit sort avec le code 1 dès qu'il trouve une vulnérabilité. trivy fs, lui, sort avec 0 quoi qu'il trouve, tant qu'on ne lui demande pas autre chose. allow_failure ne change pas l'état du job : il empêche seulement son échec de faire échouer le pipeline."
```

Quand le pipeline est fini, regardez l'état des deux scans :

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

Dans **Build**, **Pipelines**, le pipeline est vert avec un point d'exclamation : *passed with warnings*. `npm-audit` est orange.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
grep -q '^trivy-fs:' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas trivy-fs : copiez atelier/pipelines/02-dependances.yml."; exit 1; }
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas fini ou pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^npm-audit failed ' || { echo "npm-audit n'est pas en échec : $(echo "$OUT" | grep '^npm-audit'). Le package-lock.json est-il celui du kit, avec lodash 4.17.4 ?"; exit 1; }
echo "$OUT" | grep -q '^trivy-fs success ' || { echo "trivy-fs n'a pas réussi : $(echo "$OUT" | grep '^trivy-fs'). Lisez son log dans Build > Jobs."; exit 1; }
echo "npm-audit signale en orange, trivy-fs reste vert, le pipeline passe."
```

## 02.2 - Comparer les deux rapports

<!-- goal: observe -->

🧪 **Expérience.** Lisez la fin du log de `npm-audit` et de `trivy-fs`. Celui de npm audit d'abord :

```exec
label: "Lire le log de npm-audit"
---
sh atelier/tools/pipeline.sh --log npm-audit
```

npm audit regroupe ses avis par paquet : `lodash <=4.17.23`, `Severity: critical`, puis une ligne par avis (*Prototype Pollution*, *Command Injection*, *ReDoS*…) et la version qui les corrige toutes, `lodash@4.18.1`. Puis celui de Trivy :

```exec
label: "Lire le log de trivy-fs"
---
sh atelier/tools/pipeline.sh --log trivy-fs
```

Trivy donne un tableau, une ligne par vulnérabilité, chacune avec son identifiant CVE, sa sévérité et la version qui la corrige :

```text
package-lock.json (npm)
=======================
Total: 5 (HIGH: 4, CRITICAL: 1)

│ lodash  │ CVE-2019-10744 │ CRITICAL │ fixed  │ 4.17.4  │ 4.17.12   │ nodejs-lodash: prototype pollution in defaultsDeep …
│         │ CVE-2018-16487 │ HIGH     │        │         │ >=4.17.11 │ lodash: Prototype pollution …
│         │ CVE-2020-8203  │          │        │         │ 4.17.19   │ nodejs-lodash: prototype pollution …
│         │ CVE-2021-23337 │          │        │         │ 4.17.21   │ nodejs-lodash: command injection …
│         │ CVE-2026-4800  │          │        │         │ 4.18.0    │ lodash: Arbitrary …
```

```verify
OUT=$(sh atelier/tools/pipeline.sh --log trivy-fs) || exit 1
echo "$OUT" | grep -q 'CVE-2019-10744' || { echo "Le log de trivy-fs ne cite pas CVE-2019-10744 : le dernier pipeline de main est-il celui de 02.1 ?"; exit 1; }
echo "Trivy a trouvé les vulnérabilités de lodash 4.17.4."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Trivy indique que la vulnérabilité CRITICAL est corrigée en 4.17.12. Suffit-il de passer à lodash 4.17.12 ?"
    answers:
      - "Non : d'autres vulnérabilités, HIGH, ne sont corrigées que plus tard, la dernière en 4.18.0 ; npm audit propose 4.18.1, qui les corrige toutes"
      - "Oui : seule la vulnérabilité CRITICAL compte"
      - "Oui : Trivy et npm audit disent la même chose"
    correct: 1
    explanation: "Chaque vulnérabilité a sa version corrigée. Pour toutes les corriger, il faut une version au moins égale à la plus haute de la colonne : 4.18.0 pour Trivy. npm audit, qui lit les avis du registre npm, va jusqu'à 4.18.1."
  - prompt: "mocha 5.2.0, la dépendance de développement, n'apparaît dans aucun des deux rapports. Pourquoi ?"
    answers:
      - "mocha et ses propres dépendances n'ont aucune vulnérabilité connue"
      - "Les scanners ne lisent que les paquets utilisés par operations.js"
      - "npm audit l'écarte à cause de --omit=dev, et Trivy ignore par défaut les dépendances de développement d'un projet npm"
    correct: 3
    explanation: "Les dépendances de développement ne partent pas en production : les deux scanners les écartent ici, l'un par option, l'autre par défaut. Elles tournent pourtant dans le pipeline : avec --include-dev-deps, Trivy trouve chez les dépendances de mocha une CRITICAL de plus (minimist 0.0.8) et des HIGH (minimatch 3.0.4). Les scanner aussi se défend, avec un seuil à part."
```

⚖️ **Remarque.** Deux scanners de dépendances donnent rarement exactement la même liste : chacun lit sa propre base (les avis de GitHub pour npm audit, plusieurs bases dont la NVD pour Trivy), et les fusionne à sa façon. Un projet en garde souvent un seul comme référence pour bloquer, et lit l'autre pour s'informer.
