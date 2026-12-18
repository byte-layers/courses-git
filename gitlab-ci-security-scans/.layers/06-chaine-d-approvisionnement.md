---
title: "06 - Vérifier les paquets et épingler les images"
description: "Ajouter un job donné qui vérifie la signature des paquets npm, épingler chaque image du pipeline par son empreinte, voir une empreinte altérée faire échouer un job, et lire ce que garantit --ignore-scripts."
---

Les scans des étapes 02 à 05 cherchent des failles **connues** dans ce que le pipeline installe. Ils ne disent pas si ce qui est installé est bien ce qui a été publié. La **chaîne d'approvisionnement** est tout ce qui arrive dans le pipeline sans être écrit par l'équipe : les paquets npm, les images Docker des jobs. Cette étape vérifie les uns et fige les autres.

## 06.1 - Vérifier les signatures, épingler les images

<!-- goal: run, secure -->

`atelier/pipelines/06-chaine.yml` reprend le pipeline de l'étape 05, blancs remplis, avec deux changements :

```yaml
default:
  image: node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8
  interruptible: true

npm-signatures:
  extends: .npm
  stage: scan
  needs: []
  script:
    - npm audit signatures

trivy-fs:
  image:
    name: aquasec/trivy:0.76.1@sha256:790fd66d1697395d8693d1acaa1ea702406a20f109b6fc7bac8db623eca6c06c
  # … et de même pour gitleaks et semgrep
```

| Élément | Rôle |
|---|---|
| `npm audit signatures` | vérifie, pour chaque paquet installé, la signature que le registre npm a apposée à la publication, et l'attestation de provenance quand le paquet en a une ; un paquet modifié en route échoue |
| `image@sha256:…` | l'**empreinte** d'une image : le résumé de son contenu exact. Un tag comme `0.76.1` peut être republié sur une autre image ; une empreinte désigne toujours la même |
| le tag gardé devant l'empreinte | il ne sert plus à choisir l'image, seulement au lecteur : quand les deux sont donnés, l'empreinte décide |

Copiez ce pipeline :

```exec
label: "Prendre le pipeline de l'étape 06"
---
cp atelier/pipelines/06-chaine.yml atelier/calculatrice/.gitlab-ci.yml
```

Puis publiez-le sur `main` : les jobs tirent désormais les images par leur empreinte.

```exec
label: "Publier la vérification des paquets"
---
(cd atelier/calculatrice && git commit -am "Vérifier les paquets, épingler les images" && git push)
```

Quand le pipeline est fini, lisez le log du nouveau job :

```exec
label: "Lire le log de npm-signatures"
---
sh atelier/tools/pipeline.sh --log npm-signatures
```

La fin du log compte les paquets vérifiés :

```text
$ npm audit signatures
audited 25 packages in 0s
25 packages have verified registry signatures
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q '^npm-signatures:' "$F" || { echo "Le pipeline local n'a pas npm-signatures : copiez atelier/pipelines/06-chaine.yml."; exit 1; }
[ "$(grep -c '@sha256:' "$F")" -eq 4 ] || { echo "Les quatre images du pipeline ne sont pas épinglées par leur empreinte : copiez atelier/pipelines/06-chaine.yml."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^npm-signatures success ' || { echo "npm-signatures n'a pas réussi : $(echo "$OUT" | grep '^npm-signatures')."; exit 1; }
echo "Les signatures des paquets sont vérifiées, les images épinglées."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Le modèle .npm lance npm ci --ignore-scripts depuis le début du lab. Contre quoi protège --ignore-scripts ?"
    answers:
      - "Contre les vulnérabilités connues des paquets"
      - "Contre un paquet qui exécute son propre code dès son installation, par un script postinstall"
      - "Contre un paquet dont la signature est fausse"
    correct: 2
    explanation: "Un paquet npm peut déclarer des scripts lancés à l'installation : c'est la voie la plus courante des paquets piégés, qui volent les variables du job. --ignore-scripts ne les lance pas. Les vulnérabilités connues, c'est npm audit ; les signatures, npm audit signatures."
  - prompt: "aquasec/trivy:0.76.1 est republié demain sur une image modifiée. Que lance votre pipeline ?"
    answers:
      - "L'ancienne image, celle de l'empreinte : le tag écrit devant ne compte plus"
      - "La nouvelle image : un tag désigne toujours la dernière publication"
      - "Un échec : GitLab refuse une image dont le tag a changé"
    correct: 1
    explanation: "Avec une empreinte, le runner tire exactement l'image qu'elle désigne. L'envers : une nouvelle version corrigée de Trivy ne sera pas prise d'elle-même. Mettre à jour une empreinte est un geste volontaire, qu'un outil comme Renovate propose par merge request."
```

## 06.2 - Altérer une empreinte

<!-- goal: run, observe, secure -->

🧪 **Expérience.** Une empreinte désigne un contenu exact. Changez un seul caractère de celle de Semgrep : le pipeline demandera une image que le registre n'a pas.

| Morceau | Rôle |
|---|---|
| `sed -i.bak 's/cc1b68266f/cc1b68266e/' …` | remplace le `f` du début de l'empreinte de Semgrep par un `e` ; `-i.bak` modifie le fichier en gardant une copie `.bak`, sous macOS comme sous Linux |
| `rm -f ….bak` | supprime la copie |

```exec
label: "Altérer l'empreinte de Semgrep"
---
sed -i.bak 's/cc1b68266f/cc1b68266e/' atelier/calculatrice/.gitlab-ci.yml && rm -f atelier/calculatrice/.gitlab-ci.yml.bak && grep -n 'semgrep/semgrep' atelier/calculatrice/.gitlab-ci.yml
```

```quiz
prompt: "Avant de pousser : que fait le job semgrep avec cette empreinte ?"
answers:
  - "Il tourne avec semgrep 1.184.0 : le tag devant l'empreinte suffit"
  - "Il échoue avant de lancer son script : aucune image n'a cette empreinte, le runner ne peut pas la tirer"
  - "Il tourne avec la dernière version de semgrep"
correct: 2
explanation: "Quand une empreinte est donnée, le runner tire l'image qu'elle désigne, et rien d'autre : le tag ne sert plus de repli. Aucune image n'a cette empreinte, le job échoue au moment de tirer l'image. C'est la garantie de l'épinglage : le runner reçoit exactement cette image, ou rien ; il ne retombe jamais sur le tag."
```

Publiez l'empreinte altérée sur `main` :

```exec
label: "Publier l'empreinte altérée"
---
(cd atelier/calculatrice && git commit -am "Empreinte de Semgrep altérée" && git push)
```

Quand le pipeline est fini, lisez le log de `semgrep` : il s'arrête dès la préparation du job, avant le script.

```exec
label: "Lire le log de semgrep"
---
sh atelier/tools/pipeline.sh --log semgrep
```

Le runner demande l'image au registre par son empreinte, et le registre ne la connaît pas :

```text
ERROR: Job failed: failed to pull image "semgrep/semgrep:1.184.0@sha256:cc1b68266e…" with specified policies [always]: … manifest unknown
```

```verify
grep -q 'cc1b68266e' atelier/calculatrice/.gitlab-ci.yml || { echo "L'empreinte de Semgrep n'est pas altérée : lancez le bloc sed ci-dessus."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -qE ' (failed|success)$' || { echo "Le pipeline de main tourne encore : relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^semgrep failed ' || { echo "semgrep n'est pas en échec : $(echo "$OUT" | grep '^semgrep'). Le dernier pipeline est-il celui de « Empreinte de Semgrep altérée » ?"; exit 1; }
echo "Le runner a refusé l'image : aucune ne porte cette empreinte."
```

Remettez la bonne empreinte, en reprenant le pipeline du kit, et publiez :

```exec
label: "Remettre la bonne empreinte"
---
cp atelier/pipelines/06-chaine.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Empreinte de Semgrep rétablie" && git push)
```

```verify
grep -q 'cc1b68266f' atelier/calculatrice/.gitlab-ci.yml || { echo "L'empreinte de Semgrep n'est pas rétablie : lancez le bloc ci-dessus."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "La bonne empreinte est rétablie, le pipeline est vert."
```

⚖️ **Remarque.** L'empreinte fige l'outil, pas ce qu'il sait. La base de vulnérabilités de Trivy et les règles que `semgrep --config auto` tire du registre changent chaque jour : main peut passer au rouge sans changement de code. C'est voulu pour la base de vulnérabilités ; pour les règles, un projet qui veut des résultats stables écrit ses propres règles ou fixe un jeu de règles (`--config p/javascript`, ou un fichier de règles dans le dépôt).

## 06.3 - Ranger

Le projet `calculatrice-securite` ne sert plus. Supprimez-le sur gitlab.com : **Settings**, **General**, **Advanced**, **Delete project**. gitlab.com le garde 30 jours avant de l'effacer pour de bon.

Si vous avez créé un jeton en 01.2, supprimez son fichier, puis révoquez-le sur gitlab.com : **Edit profile**, **Personal access tokens**, **Revoke** sur sa ligne.

```bash
rm -f atelier/.jeton-gitlab
```

Votre dossier `atelier/` reste sur votre poste, avec l'historique Git de la calculatrice. Supprimez-le si vous voulez repartir du kit :

```bash
rm -rf atelier
```

## Récap

| Scan | Ce qu'il voit | Ce qu'il ne voit pas |
|---|---|---|
| `npm audit` | les vulnérabilités connues des paquets npm, d'après les avis du registre | le code de l'équipe, les secrets |
| `trivy fs` | les vulnérabilités connues des dépendances, d'après sa propre base | le code de l'équipe ; les dépendances de développement, par défaut |
| `gitleaks git` | les secrets, dans tout l'historique Git, y compris ceux supprimés depuis | les failles de code et de dépendances |
| `semgrep` | les constructions dangereuses du code, comme `eval` | les dépendances ; si le code dangereux est vraiment atteignable |
| `npm audit signatures` | un paquet qui n'est pas celui que le registre a signé | un paquet signé, mais piégé dès sa publication |

Un scan **signale** tant qu'il a `allow_failure: true` ou qu'il sort avec 0 ; il **bloque** quand son échec fait échouer le pipeline, à partir d'un **seuil** choisi par l'équipe. Une image épinglée par son **empreinte** ne change pas sans qu'on le décide.
