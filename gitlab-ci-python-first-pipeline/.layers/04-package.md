---
title: "04 - Livrer une archive"
description: "Ajouter un stage package qui produit une archive tar.gz du script, gardée par GitLab en artefact ; y ajouter le README ; voir que l'archive n'est pas produite quand un test échoue."
---

Le pipeline teste le code ; il peut aussi **livrer** quelque chose. Un troisième stage, `package`, fabrique une archive du script et la confie à GitLab comme **artefact** : un fichier produit par un job, gardé et téléchargeable depuis la page du pipeline. 04.1 est un **objectif** ; 04.2 et 04.3 sont des **expériences**, et 04.2 vous fait modifier le pipeline vous-même.

## 04.1 - Livrer une archive en artefact

<!-- goal: run, observe -->

Ouvrez `atelier/pipelines/04-package.yml`. Il reprend le pipeline de 03.2 et ajoute un stage et un job :

```yaml
stages:
  - build
  - test
  - package                  # après test : on n'archive que du code testé

package-job:
  stage: package
  script:
    - tar czf ipconvert.tar.gz ipconvert.py requirements.txt
  artifacts:                 # gardé par GitLab, téléchargeable
    paths:
      - ipconvert.tar.gz
    expire_in: 1 week        # expire au bout d'une semaine
```

| Élément | Rôle |
|---|---|
| `tar czf ipconvert.tar.gz …` | crée (`c`) une archive compressée (`z`) dans le fichier (`f`) `ipconvert.tar.gz`, avec les fichiers listés ensuite |
| `artifacts:paths` | les fichiers que GitLab garde à la fin du job |
| `expire_in` | combien de temps GitLab les garde ; sans cette clé, c'est le réglage de l'instance (30 jours sur gitlab.com). Par défaut, GitLab garde quand même ceux du dernier pipeline réussi de chaque branche, même expirés |

```exec
label: "Copier le pipeline avec archive"
---
cp atelier/pipelines/04-package.yml atelier/ipconvert/.gitlab-ci.yml
```

Le fichier remplacé, publiez-le : le `git push` lance le pipeline.

```exec
label: "Publier le pipeline avec archive"
---
(cd atelier/ipconvert && git commit -am "Livre une archive du script" && git push)
```

Le pipeline a maintenant trois colonnes. Quand il est vert, ouvrez le job `package-job` : à droite, l'encadré **Job artifacts** propose **Download** et **Browse**. Dans **Build > Pipelines**, l'icône de téléchargement au bout de la ligne du pipeline donne le même fichier.

Le script du kit `atelier/tools/show-archive.sh` télécharge l'archive du dernier `package-job` réussi de `develop` et en affiche le contenu :

```exec
label: "Afficher le contenu de l'archive"
---
sh atelier/tools/show-archive.sh
```

Il affiche les deux fichiers de la commande `tar` :

```text
ipconvert.py
requirements.txt
```

📖 [GitLab : Job artifacts](https://docs.gitlab.com/ci/jobs/job_artifacts/) · [`artifacts:paths`](https://docs.gitlab.com/ci/yaml/#artifactspaths) · [`artifacts:expire_in`](https://docs.gitlab.com/ci/yaml/#artifactsexpire_in)

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | grep -q '"name":"package-job"' || { echo "Le dernier pipeline de develop n'a pas de job package-job : avez-vous copié 04-package.yml ?"; exit 1; }
sh atelier/tools/show-archive.sh 2>/dev/null | grep -q '^ipconvert.py$' || { echo "L'archive de package-job ne contient pas ipconvert.py."; exit 1; }
echo "L'archive est produite et gardée en artefact."
```

## 04.2 - Ajouter le README à l'archive

<!-- goal: configure, observe -->

🧪 **Expérience.** Une archive livrée devrait dire ce qu'elle contient : ajoutez-y le `README.md` du projet. C'est à vous de modifier le pipeline, dans `atelier/ipconvert/.gitlab-ci.yml` : trouvez la ligne qui fabrique l'archive et faites-y entrer le README.

📖 [GNU tar : créer une archive](https://www.gnu.org/software/tar/manual/html_node/create.html)

```hint
`tar` prend les fichiers à archiver à la suite du nom de l'archive, séparés par des espaces : `- tar czf ipconvert.tar.gz ipconvert.py requirements.txt README.md`.
```

````solution
`atelier/ipconvert/.gitlab-ci.yml` :

```yaml
image: python:3.13-slim

cache:
  paths:
    - .venv/

stages:
  - build
  - test
  - package                  # après test : on n'archive que du code testé

build-app:
  stage: build
  script:
    - python -m venv .venv
    - .venv/bin/pip install -r requirements.txt

unit-test-job:
  stage: test
  script:
    - .venv/bin/pytest

package-job:
  stage: package
  script:
    - tar czf ipconvert.tar.gz ipconvert.py requirements.txt README.md
  artifacts:                 # gardé par GitLab, téléchargeable
    paths:
      - ipconvert.tar.gz
    expire_in: 1 week        # expire au bout d'une semaine
```
````

Quand la ligne est modifiée, publiez le pipeline : le `git push` en lance un nouveau.

```exec
label: "Publier le changement"
---
(cd atelier/ipconvert && git commit -am "Ajoute le README à l'archive" && git push)
```

Quand le pipeline est vert, affichez à nouveau le contenu de l'archive :

```exec
label: "Afficher le contenu de l'archive"
---
sh atelier/tools/show-archive.sh
```

`README.md` apparaît maintenant dans la liste.

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
sh atelier/tools/show-archive.sh 2>/dev/null | grep -q '^README.md$' || { echo "L'archive du dernier package-job de develop n'a pas README.md : ajoutez-le à la fin de la commande tar, puis publiez."; exit 1; }
echo "L'archive contient le README."
```

## 04.3 - Vérifier qu'un test rouge bloque l'archive

<!-- goal: run, observe -->

🧪 **Expérience.** Le stage `package` vient après `test`.

```quiz
prompt: "Avant de lancer : si un test échoue, que devient package-job ?"
answers:
  - "Il produit quand même l'archive"
  - "Il n'est pas lancé : le pipeline s'arrête au stage test"
  - "Il échoue à son tour, avec un message d'erreur"
correct: 2
explanation: "Gardez votre réponse en tête, et vérifiez-la dans la vue du pipeline."
```

Cassez à nouveau le test `test_to_ipv4`, comme en 02.4 :

```exec
label: "Casser un test"
---
sed -i.bak 's/== "192.168.1.10"/== "192.168.1.11"/' atelier/ipconvert/test_ipconvert.py && rm atelier/ipconvert/test_ipconvert.py.bak
```

Publiez le test cassé, puis ouvrez le nouveau pipeline :

```exec
label: "Publier le test cassé"
---
(cd atelier/ipconvert && git commit -am "Casse un test, pour voir" && git push)
```

Dans la vue du pipeline, `unit-test-job` est rouge et `package-job` est gris, **skipped** : il n'a pas été lancé, et ce pipeline n'a pas d'archive. La dernière archive téléchargeable reste celle du dernier pipeline vert.

```quiz
title: "Qu'avez-vous observé ?"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Pourquoi package-job n'a-t-il pas été lancé ?"
    answers:
      - "Un job du stage précédent a échoué : les stages suivants ne sont pas lancés"
      - "Son script contient une erreur"
      - "L'archive précédente n'avait pas expiré"
    correct: 1
    explanation: "C'est l'intérêt de l'ordre des stages : on n'archive que du code dont les tests passent."
  - prompt: "Quelle différence entre le cache de .venv/ et l'artefact ipconvert.tar.gz ?"
    answers:
      - "Le cache accélère les jobs suivants sans garantie ; l'artefact est un résultat gardé et téléchargeable, jusqu'à expire_in"
      - "Aucune : les deux gardent des fichiers entre deux jobs"
      - "Le cache se télécharge depuis la page du pipeline ; l'artefact non"
    correct: 1
    explanation: "Le cache peut manquer et ne se télécharge pas. L'artefact est attaché au job qui l'a produit : on le retrouve sur la page du pipeline. Le principe est dans le bit Cache ou artefacts : partager des fichiers entre jobs."
```

Annulez le changement par `git revert`, puis publiez : le pipeline suivant repasse au vert et produit une nouvelle archive.

```exec
label: "Annuler le changement et publier"
---
(cd atelier/ipconvert && git revert --no-edit HEAD && git push)
```

📖 [GitLab : Pipeline architecture, stages](https://docs.gitlab.com/ci/pipelines/pipeline_architectures/#basic-pipelines) · [Cache ou artefacts : partager des fichiers entre jobs](https://byte-layers.com/fr/bits/cache-vs-artifacts)

```verify
R=$(git -C atelier/ipconvert remote get-url origin 2>/dev/null)
[ -n "$R" ] || { echo "atelier/ipconvert n'est pas un clone de votre projet : refaites 01.1, depuis le dossier du lab."; exit 1; }
case "$R" in
  git@*) H="https://$(echo "$R" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$R" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$R" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$R" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
F=$(curl -fsS "$A/pipelines?ref=develop&status=failed&per_page=1" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
[ -n "$F" ] && curl -fsS "$A/pipelines/$F/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"package-job"' | grep -q '"status":"skipped"' || { echo "Le dernier pipeline rouge de develop n'a pas de package-job sauté : le test cassé a-t-il été poussé après 04.2 ?"; exit 1; }
L=$(curl -fsS "$A/pipelines?ref=develop&per_page=1" 2>/dev/null)
echo "$L" | grep -q '"id"' || { echo "Aucun pipeline sur develop : le git push a-t-il réussi ?"; exit 1; }
ID=$(echo "$L" | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
S=$(echo "$L" | sed -E 's/.*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) ;;
  failed) echo "Le dernier pipeline de develop a échoué : ouvrez Build > Pipelines, puis le job en rouge, et lisez la fin de son log."; exit 1 ;;
  *) echo "Le dernier pipeline de develop est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
echo "Un pipeline rouge n'a pas produit d'archive, et develop est revenu au vert."
```
