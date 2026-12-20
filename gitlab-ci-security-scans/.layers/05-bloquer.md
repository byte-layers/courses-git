---
title: "05 - Bloquer à un seuil, puis corriger"
description: "Retirer allow_failure des quatre scans, trouver le seuil de sévérité et l'option qui font échouer Trivy, voir le pipeline de main passer au rouge à cause de lodash, puis corriger la dépendance jusqu'au vert."
---

Un scan qui signale en orange se lit une fois, puis s'oublie. Pour qu'une faille connue ne parte pas en production, le scan doit **bloquer** : faire échouer le pipeline. Mais un scan qui bloque à la moindre alerte bloque tout le temps, et l'équipe finit par le contourner. Le **seuil** dit à partir de quelle gravité il bloque.

## 05.1 - Rendre les scans bloquants

<!-- goal: secure -->

`atelier/pipelines/05-bloquer.yml` reprend le pipeline de l'étape 04, sans `allow_failure` sur les quatre scans. Deux jobs changent aussi de commande :

```yaml
npm-audit:
  extends: .npm
  stage: scan
  needs: []
  script:
    - npm audit --omit=dev --audit-level=critical

trivy-fs:
  # … image, variables et cache inchangés
  script:
    - trivy fs --scanners vuln --severity ____ --ignore-unfixed ____ .  # le seuil, puis l'option qui fait échouer le job
```

| Élément | Rôle |
|---|---|
| sans `allow_failure` | l'échec d'un scan fait échouer le pipeline |
| `--audit-level=critical` | npm audit ne sort en erreur qu'à partir d'une vulnérabilité critique ; il affiche toujours les autres |
| `--ignore-unfixed` | Trivy écarte les vulnérabilités qu'aucune version ne corrige encore : l'équipe ne pourrait rien y faire, sinon attendre |
| gitleaks, semgrep | inchangés : ils sortent déjà en erreur quand ils trouvent quelque chose |

Copiez ce pipeline :

```exec
label: "Prendre le pipeline de l'étape 05"
---
cp atelier/pipelines/05-bloquer.yml atelier/calculatrice/.gitlab-ci.yml
```

Il reste deux blancs dans la commande de Trivy. Le premier fixe le **seuil**, le même que celui de npm audit ; Trivy l'écrit comme la liste des sévérités qu'il retient : pour bloquer à partir de HIGH, on écrirait `HIGH,CRITICAL`. Le second est l'**option qui fait échouer le job** : à l'étape 02, Trivy trouvait lodash et sortait quand même avec le code 0. Ouvrez `atelier/calculatrice/.gitlab-ci.yml` et remplacez les deux `____`.

📖 [Trivy : Filtering, By Severity](https://trivy.dev/latest/docs/configuration/filtering/#by-severity) et [Trivy : Others, Exit Code](https://trivy.dev/latest/docs/configuration/others/#exit-code)

```hint
Le seuil s'écrit en majuscules, comme dans le tableau de Trivy : `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. L'option qui fait échouer prend le code de sortie à renvoyer quand Trivy trouve quelque chose ; tout code autre que 0 fait échouer le job.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
trivy-fs:
  script:
    - trivy fs --scanners vuln --severity CRITICAL --ignore-unfixed --exit-code 1 .
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q 'audit-level=critical' "$F" || { echo "$F n'est pas le pipeline de l'étape 05 : copiez atelier/pipelines/05-bloquer.yml (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F."; exit 1; }
L=$(grep -E '^ *- trivy fs ' "$F")
echo "$L" | grep -qE -- '--severity[ =]CRITICAL( |$)' || { echo "Le seuil de Trivy n'est pas celui de npm audit (son --audit-level, dans le même fichier), ou --severity cite plusieurs niveaux. Trouvé : $L"; exit 1; }
echo "$L" | grep -qE -- '--exit-code[ =][1-9]' || { echo "La commande de Trivy n'a pas d'option qui la fait échouer : sans elle, Trivy sort avec 0 quoi qu'il trouve. $L"; exit 1; }
[ "$(grep -c 'allow_failure: true' "$F")" -eq 1 ] || { echo "Un scan garde allow_failure: true : seul livrer, le job manuel, doit l'avoir."; exit 1; }
echo "Les quatre scans bloquent, Trivy compris."
```

Publiez ce pipeline sur `main`, qui a toujours lodash 4.17.4 :

```exec
label: "Publier les scans bloquants"
---
(cd atelier/calculatrice && git commit -am "Bloquer à un seuil" && git push)
```

```quiz
prompt: "Avant de regarder : main a toujours lodash 4.17.4, mais ni secret ni eval. Dans quel état finit le pipeline ?"
answers:
  - "En succès : les vulnérabilités de lodash ne sont pas exploitables dans une calculatrice"
  - "En échec : les quatre scans échouent"
  - "En échec : npm-audit et trivy-fs trouvent une vulnérabilité critique corrigée dans une version plus récente"
correct: 3
explanation: "lodash 4.17.4 a une vulnérabilité CRITICAL, corrigée : elle passe les deux seuils. gitleaks et semgrep n'ont rien à trouver sur main. Un scanner de dépendances ne sait pas si le code appelle la fonction vulnérable : il juge la version."
```

Quand le pipeline est fini, regardez l'état des scans :

```exec
label: "Afficher le dernier pipeline de main"
---
sh atelier/tools/pipeline.sh
```

Dans **Build**, **Pipelines**, le pipeline de `main` est rouge, pour la première fois. Ouvrez-le et choisissez **Job dependencies** dans **Group jobs by** ; les jobs en échec sont regroupés en tête.

![Le pipeline de main en échec, groupé par Job dependencies : npm-audit et trivy-fs en rouge sous Failed jobs, gitleaks, semgrep et les autres jobs verts, livrer sauté (projet de test calculatrice-securite-r6, décembre 2026)](assets/05-1-pipeline-rouge.webp)

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -qE ' (failed|success)$' || { echo "Le pipeline de main tourne encore : $(echo "$OUT" | head -1). Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^trivy-fs failed ' || { echo "trivy-fs n'est pas en échec : $(echo "$OUT" | grep '^trivy-fs'). La commande a-t-elle --exit-code 1 ?"; exit 1; }
echo "$OUT" | grep -q '^npm-audit failed ' || { echo "npm-audit n'est pas en échec : $(echo "$OUT" | grep '^npm-audit')."; exit 1; }
echo "$OUT" | head -1 | grep -q ' failed$' || { echo "Le pipeline n'est pas en échec : un scan a-t-il encore allow_failure ?"; exit 1; }
echo "Le pipeline de main est rouge : lodash bloque."
```

## 05.2 - Corriger lodash, retrouver le vert

<!-- goal: run, secure -->

Pour retrouver le vert, la calculatrice passe à une version de lodash qui corrige les vulnérabilités de 4.17.4 : npm audit propose 4.18.1. Sur un poste avec Node, `npm install lodash@4.18.1` mettrait à jour `package.json` et `package-lock.json`. Le kit les donne tous deux déjà mis à jour, dans `atelier/correctif/` : copiez-les dans la calculatrice.

```exec
label: "Copier package.json et package-lock.json corrigés"
---
cp atelier/correctif/package.json atelier/correctif/package-lock.json atelier/calculatrice/ && (cd atelier/calculatrice && git diff --stat)
```

`git diff --stat` montre les deux fichiers changés. Publiez la correction :

```exec
label: "Publier la correction"
---
(cd atelier/calculatrice && git commit -am "lodash 4.18.1" && git push)
```

```verify
grep -q '"lodash": "4.18.1"' atelier/calculatrice/package.json || { echo "package.json n'a pas lodash 4.18.1 : copiez les fichiers de atelier/correctif/ (bloc ci-dessus)."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute. En échec ? Lisez le log du scan en rouge."; exit 1; }
for j in npm-audit trivy-fs gitleaks semgrep; do echo "$OUT" | grep -q "^$j success " || { echo "$j n'a pas réussi : $(echo "$OUT" | grep "^$j")."; exit 1; }; done
echo "lodash 4.18.1 : les quatre scans passent, le pipeline est vert."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Demain, une vulnérabilité HIGH est publiée pour lodash 4.18.1. Que fait le pipeline de main au prochain push ?"
    answers:
      - "Il reste vert : les deux seuils sont à critical ; npm audit affiche la HIGH sans échouer, Trivy ne la montre même pas"
      - "Il échoue : un scan bloque à toute nouvelle vulnérabilité"
      - "Il reste vert : un scan ne relit pas une dépendance déjà acceptée"
    correct: 1
    explanation: "Le seuil fait le tri : sous critical, npm audit affiche la vulnérabilité sans échouer, et Trivy, qui ne retient que CRITICAL, ne l'affiche pas. Une vulnérabilité CRITICAL, elle, ferait échouer le pipeline suivant, sans que le code ait changé : la base des scanners évolue chaque jour."
  - prompt: "Une vulnérabilité CRITICAL est publiée, sans aucune version corrigée. Que fait trivy-fs ?"
    answers:
      - "Il échoue : CRITICAL dépasse le seuil"
      - "Il échoue, et npm-audit aussi"
      - "Il réussit sans la montrer : --ignore-unfixed l'écarte ; npm-audit, lui, échoue"
    correct: 3
    explanation: "--ignore-unfixed écarte ce qu'aucune version ne corrige : l'équipe ne peut rien faire de plus que surveiller. npm audit n'a pas cette option : il échoue dès qu'une vulnérabilité critique touche le paquet installé. Deux scanners, deux politiques : c'est un choix à faire en connaissance de cause."
```

⚖️ **Remarque.** Le seuil se choisit avec l'équipe, selon ce que le projet expose et le temps qu'elle peut consacrer aux mises à jour. Commencer haut (CRITICAL), corriger, puis descendre (HIGH) évite de bloquer l'équipe le premier jour. Une vulnérabilité acceptée en connaissance de cause s'écarte nommément : `.trivyignore` pour Trivy, avec la raison et une date de revue.
