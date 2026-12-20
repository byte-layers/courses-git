---
title: "04 - Un cache npm qui se réutilise"
description: "Donner aux jobs un cache npm dont la clé suit package-lock.json, le voir restauré dans le log d'un job, puis changer le fichier et voir la clé changer."
---

Chaque job Node télécharge les mêmes paquets depuis le registre npm, à chaque pipeline. Un **cache** garde des fichiers d'un job à l'autre, et d'un pipeline à l'autre : le job le restaure au début, et peut le sauver à la fin. Cette étape met en cache le dossier où npm range les paquets qu'il télécharge.

## 04.1 - Choisir quoi mettre en cache, et sous quelle clé

<!-- goal: configure -->

`atelier/pipelines/04-cache.yml` reprend le pipeline de l'étape 03, `needs` rempli, et ajoute sous `default` :

```yaml
default:
  image: node:24-bookworm-slim
  interruptible: true
  cache:
    key:
      files:
        - ____  # le fichier qui décrit exactement les paquets installés
      prefix: npm
    paths:
      - .npm/
  before_script:
    - npm ci --cache .npm --prefer-offline --ignore-scripts
```

Les `npm ci` des scripts ont disparu : le `before_script` de `default` les remplace, et tourne avant le script de chaque job.

| Élément | Rôle |
|---|---|
| `paths: [.npm/]` | le dossier gardé : le cache des téléchargements de npm, rangé dans le projet, parce qu'un cache GitLab ne garde que des chemins du dossier du projet |
| `npm ci --cache .npm` | dit à npm de ranger ses téléchargements dans `.npm/`, le dossier mis en cache |
| `--prefer-offline` | npm prend un paquet dans son cache quand il l'a, sans demander au registre s'il a changé |
| `key: files:` | la clé du cache est calculée à partir du contenu des fichiers listés : même contenu, même clé, même cache |
| `prefix: npm` | ajouté devant la clé, pour reconnaître ce cache parmi d'autres |

`node_modules/` n'est pas mis en cache : `npm ci` le supprime avant chaque installation. Le cache de npm, lui, lui évite de retélécharger.

La clé doit changer quand les paquets à installer changent, et seulement à ce moment-là. Un seul fichier du projet décrit exactement les paquets installés, versions comprises : c'est lui que lit `npm ci`. Copiez ce pipeline, puis, dans `atelier/calculatrice/.gitlab-ci.yml`, remplacez `____` par le nom de ce fichier.

```exec
label: "Prendre le pipeline de l'étape 04"
---
cp atelier/pipelines/04-cache.yml atelier/calculatrice/.gitlab-ci.yml
```

📖 [GitLab : CI/CD YAML syntax reference, cache:key:files](https://docs.gitlab.com/ci/yaml/#cachekeyfiles)

```hint
Ici, `package.json` fige lodash et mocha, mais pas leurs propres dépendances, dont il ne parle pas. Le fichier que lit `npm ci` fige chaque paquet à une version exacte, dépendances des dépendances comprises.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
  cache:
    key:
      files:
        - package-lock.json
      prefix: npm
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q 'prefix: npm' "$F" || { echo "$F n'est pas le pipeline de l'étape 04 : copiez atelier/pipelines/04-cache.yml (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F."; exit 1; }
grep -qE '^        - ["'\'']?package-lock\.json["'\'']? *(#.*)?$' "$F" || { echo "La clé du cache ne suit pas le bon fichier. package.json ne dit rien des dépendances de lodash et de mocha : il faut le fichier que lit npm ci, qui fixe la version exacte de chaque paquet."; exit 1; }
echo "La clé du cache suit package-lock.json."
```

Publiez-le : ce premier pipeline ne trouve aucun cache sous cette clé, il le remplit.

```exec
label: "Publier le cache"
---
(cd atelier/calculatrice && git commit -am "Un cache npm" && git push)
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
grep -q 'prefix: npm' atelier/calculatrice/.gitlab-ci.yml || { echo "Le pipeline local n'a pas de cache : refaites 04.1."; exit 1; }
echo "Le premier pipeline avec cache est vert : il a rempli le cache."
```

Une fois ce pipeline vert, poussez un commit vide : le second pipeline trouve le cache. Attendre la fin du premier compte : un envoi plus tôt l'aurait annulé, comme en 03.2, avant qu'il sauve le cache.

```exec
label: "Relancer un pipeline, cache rempli"
---
(cd atelier/calculatrice && git commit --allow-empty -m "Second pipeline, cache rempli" && git push)
```

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
git -C atelier/calculatrice log -1 --format=%s | grep -q 'cache rempli' || { echo "Le dernier commit n'est pas « Second pipeline, cache rempli » : lancez le bloc ci-dessus."; exit 1; }
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "Le second pipeline est vert."
```

## 04.2 - Lire le cache dans le log d'un job

<!-- goal: observe -->

🧪 **Expérience.** Le log d'un job dit quel cache il cherche, s'il le trouve, et s'il le sauve à la fin. Affichez les lignes qui en parlent, pour `unit-tests` du dernier pipeline :

```exec
label: "Lire le cache dans le log de unit-tests"
---
sh atelier/tools/pipeline.sh --log unit-tests
```

Le job cherche un cache dont la clé commence par `npm-`, suivie d'une empreinte de `package-lock.json`. Dans ce second pipeline, il le trouve et l'extrait, puis `npm ci` installe sans rien télécharger. Ouvrez aussi le log complet du job dans **Build**, **Jobs** : les sections *Restoring cache* et *Saving cache* l'encadrent.

```verify
OUT=$(sh atelier/tools/pipeline.sh --log unit-tests) || exit 1
echo "$OUT" | grep -q 'npm-' || { echo "Le log de unit-tests ne cite pas de cache npm- : le pipeline est-il celui de l'étape 04 ?"; exit 1; }
echo "$OUT" | grep -qi 'Successfully extracted cache' || { echo "unit-tests n'a pas extrait de cache dans le dernier pipeline. Le pipeline précédent a-t-il fini avant le second envoi ? Poussez un nouveau commit vide, attendez la fin, et relancez."; exit 1; }
echo "unit-tests a restauré le cache npm."
```

Comparez avec le log de `package`, le job qui emballe `dist/` :

```exec
label: "Lire le cache dans le log de package"
---
sh atelier/tools/pipeline.sh --log package
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Regardez aussi le log de package. Que fait ce job qu'il ne faisait pas avant l'étape 04 ?"
    answers:
      - "Il lance npm ci et restaure le cache npm, alors qu'il ne fait qu'emballer dist/"
      - "Rien de plus : before_script ne s'applique qu'aux jobs Node"
      - "Il reconstruit dist/ avant de l'emballer"
    correct: 1
    explanation: "default s'applique à tous les jobs, package et livrer compris : ils restaurent le cache et installent des paquets dont ils n'ont pas besoin. L'étape 05 réserve ce réglage aux jobs Node."
```

## 04.3 - Changer le lockfile, voir la clé changer

<!-- goal: run, observe -->

🧪 **Expérience.** La clé du cache est une empreinte de `package-lock.json`. Changez ce fichier sans toucher aux paquets : passez la version de la calculatrice de 1.0.0 à 1.0.1, dans `package.json` et dans `package-lock.json`.

| Morceau | Rôle |
|---|---|
| `sed -i.bak '1,10s/…/…/' package-lock.json` | remplace `"version": "1.0.0"` par `"version": "1.0.1"` dans les dix premières lignes, celles qui décrivent la calculatrice elle-même ; `-i.bak` modifie le fichier en gardant une copie `.bak`, sous macOS comme sous Linux |
| `sed -i.bak '3s/…/…/' package.json` | la même chose, à la ligne 3 de `package.json` |
| `rm -f *.bak` | supprime les copies |

```exec
label: "Passer la calculatrice en 1.0.1"
---
(cd atelier/calculatrice && sed -i.bak '1,10s/"version": "1.0.0"/"version": "1.0.1"/' package-lock.json && sed -i.bak '3s/"version": "1.0.0"/"version": "1.0.1"/' package.json && rm -f *.bak && git diff --stat)
```

```quiz
prompt: "Avant de pousser : que fait unit-tests dans le pipeline suivant ?"
answers:
  - "Il reprend le cache d'avant : les paquets n'ont pas changé"
  - "Il échoue : la clé du cache ne correspond plus"
  - "Il cherche un cache sous une nouvelle clé, ne le trouve pas, et npm ci télécharge les paquets"
correct: 3
explanation: "La clé est une empreinte du contenu de package-lock.json, pas des paquets qu'il décrit : un fichier changé donne une autre clé, même si les paquets sont les mêmes. Faute de cache, rien n'échoue : npm ci retélécharge, et un job sauve le nouveau cache à la fin."
```

Publiez le changement :

```exec
label: "Publier la version 1.0.1"
---
(cd atelier/calculatrice && git commit -am "Version 1.0.1" && git push)
```

Quand le pipeline est fini, relisez les lignes du cache de `unit-tests` : la clé, après `npm-`, n'est plus la même qu'en 04.2.

```exec
label: "Lire le cache dans le log de unit-tests"
---
sh atelier/tools/pipeline.sh --log unit-tests
```

```verify
grep -q '"version": "1.0.1"' atelier/calculatrice/package-lock.json || { echo "package-lock.json n'est pas en 1.0.1 : lancez le bloc qui change la version."; exit 1; }
git -C atelier/calculatrice log -1 --format=%s | grep -q '1.0.1' || { echo "Le dernier commit n'est pas « Version 1.0.1 » : publiez le changement."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
LOG=$(sh atelier/tools/pipeline.sh --log unit-tests) || exit 1
echo "$LOG" | grep -qi 'Successfully extracted cache' && { echo "unit-tests a encore trouvé un cache : le pipeline affiché est-il celui de « Version 1.0.1 » ?"; exit 1; }
echo "Nouvelle clé, pas de cache trouvé : unit-tests a retéléchargé les paquets."
```

⚖️ **Remarque.** Tous les jobs ont la politique par défaut, `pull-push` : chacun peut sauver le cache à la fin. Quand plusieurs jobs tournent en même temps, ils écrivent sous la même clé, et le dernier qui finit l'emporte. L'étape 05 ne laisse qu'un job le sauver. Une branche protégée, comme `main`, a aussi ses caches à elle : GitLab ajoute `-protected` à leur clé, pour qu'une branche non protégée ne puisse pas les modifier.
