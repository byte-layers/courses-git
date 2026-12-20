---
title: "02 - Une review app pour chaque merge request"
description: "Lancer le job donné deploy:review, trouver la variable qui nomme l'environnement d'après la branche, ouvrir une merge request et essayer sa review app depuis la merge request."
---

Le pipeline de départ teste la calculatrice. Cette étape lui ajoute un job qui déploie une review app, mais seulement pour une merge request : vous trouvez d'abord comment nommer l'environnement d'après la branche, puis vous ouvrez une merge request pour le voir naître.

## 02.1 - Nommer l'environnement de review d'après la branche

<!-- goal: configure -->

Le fichier `atelier/pipelines/02-review.yml` est le pipeline de départ, plus un stage `review` et un job `deploy:review`. Copiez-le à la place du pipeline de la calculatrice :

```exec
label: "Prendre le pipeline de l'étape 02"
---
cp atelier/pipelines/02-review.yml atelier/calculatrice/.gitlab-ci.yml
```

Le job ajouté se trouve en bas du fichier ; le voici, avec le blanc que vous allez remplir :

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
    - echo "Review app déployée pour $CI_COMMIT_REF_NAME"
  artifacts:
    paths:
      - public/
    expire_in: 1 week
  environment:
    name: review/$____  # la variable prédéfinie qui donne le nom de la branche, réduit pour une URL
    url: https://$CI_PROJECT_ROOT_NAMESPACE.gitlab.io/-/$CI_PROJECT_NAME/-/jobs/$CI_JOB_ID/artifacts/public/index.html
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
```

| Élément | Rôle |
|---|---|
| `extends: .npm` | reprend le modèle du pipeline de départ : `npm ci` avant le script, avec le cache npm ; il installe `lodash`, dont les opérations ont besoin |
| `needs: [unit-tests]` | on ne déploie que du code dont les tests passent |
| `interruptible: false` | un déploiement commencé n'est pas annulé quand un nouveau pipeline démarre sur la même branche |
| `script` | rassemble dans `public/` la page `review/index.html`, avec le nom de la branche et le commit à la place de `__REF__` et `__SHA__`, et les deux fichiers JavaScript qu'elle charge |
| `artifacts: paths: [public/]` | garde `public/` après le job ; gitlab.io sert les fichiers HTML des artefacts d'un projet public |
| `environment: name` | le nom de l'environnement ; le préfixe `review/` est une convention : il distingue les review apps des environnements durables (staging, production) et permet de les retrouver par la recherche de la page des environnements |
| `environment: url` | l'adresse de la review app : la page `index.html` des artefacts de ce job, servie par gitlab.io ; GitLab l'affiche dans la merge request |
| `rules` | le job n'existe que dans un pipeline de merge request ; un push sur `main` ne déploie rien |

Il reste un blanc, `____`, dans le nom de l'environnement. Chaque merge request doit avoir **son** environnement : le nom doit donc venir de la branche. Le nom brut d'une branche peut contenir des `/` ou des majuscules ; GitLab fournit aussi une forme réduite, faite pour une URL ou un nom d'hôte. Ouvrez `atelier/calculatrice/.gitlab-ci.yml` et remplacez `____` par le nom de cette variable, sans le `$`, déjà écrit.

📖 [GitLab : Predefined CI/CD variables reference](https://docs.gitlab.com/ci/variables/predefined_variables/#predefined-variables)

```hint
Dans la table des variables prédéfinies, cherchez celles qui décrivent la branche, dont le nom commence par `CI_COMMIT_REF_`. L'une donne le nom tel quel, l'autre une forme réduite : en minuscules, 63 caractères au plus, et tout ce qui n'est ni lettre ni chiffre remplacé par `-`.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
  environment:
    name: review/$CI_COMMIT_REF_SLUG
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q 'deploy:review:' "$F" || { echo "Le job deploy:review est absent : copiez atelier/pipelines/02-review.yml (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F : remplacez-le par le nom de la variable."; exit 1; }
grep -qE '^    name: review/\$CI_COMMIT_REF_SLUG *(#.*)?$' "$F" || { echo "Le nom de l'environnement n'est pas review/ suivi de la bonne variable. CI_COMMIT_REF_NAME garde les / et les majuscules du nom de la branche : il faut sa forme réduite."; exit 1; }
echo "L'environnement portera le nom réduit de la branche."
```

Publiez ce pipeline sur `main`, la branche par défaut du projet :

```exec
label: "Publier la review app sur main"
---
(cd atelier/calculatrice && git commit -am "Une review app par merge request" && git push)
```

Le pipeline de `main` tourne comme avant : `deploy:review` n'y apparaît pas, ses `rules` le réservent aux merge requests.

```verify
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute. En échec ? Ouvrez Build > Pipelines et lisez le log du job en rouge."; exit 1; }
echo "$OUT" | grep -q '^deploy:review ' && { echo "Le pipeline de main contient deploy:review : les rules du job ont-elles été modifiées ?"; exit 1; }
echo "Le pipeline de main est vert, sans déploiement de review."
```

## 02.2 - Essayer la review app d'une merge request

<!-- goal: run, observe -->

🧪 **Expérience.** Proposez un changement visible : une division. Créez une branche, puis ajoutez l'opération à `operations.js` :

```exec
label: "Créer la branche division"
---
(cd atelier/calculatrice && git switch -c division)
```

Ajoutez la fonction à la fin du fichier, avec la même forme que `multiply` :

| Morceau | Rôle |
|---|---|
| `cat >> atelier/calculatrice/operations.js` | ajoute à la fin du fichier ce que `cat` lit, sans effacer le reste |
| `<<'EOF'` … `EOF` | ce que `cat` lit : les lignes qui suivent, jusqu'à la ligne `EOF` |

```exec
label: "Ajouter l'opération divide"
---
cat >> atelier/calculatrice/operations.js <<'EOF'

function divide(a, b) {
  return _.divide(a, b);
}

module.exports.divide = divide;
EOF
```

Publiez la branche en ouvrant la merge request dans le même geste :

```exec
label: "Publier la branche et ouvrir la merge request"
---
(cd atelier/calculatrice && git commit -am "Ajouter la division" && git push -u origin division -o merge_request.create -o merge_request.target=main -o merge_request.remove_source_branch)
```

| Morceau | Rôle |
|---|---|
| `git push -u origin division` | envoie la branche et la suit : les `git push` suivants n'ont plus besoin de la nommer |
| `-o merge_request.create` | une **option de push** : GitLab ouvre une merge request pour cette branche |
| `-o merge_request.target=main` | la merge request propose de fusionner dans `main` |
| `-o merge_request.remove_source_branch` | coche *Delete source branch* : la fusion supprimera la branche, ce qui compte à l'étape 03 |

GitLab affiche l'adresse de la merge request dans la réponse du `git push`. Comme une merge request est ouverte, la règle `workflow` du pipeline lance un **pipeline de merge request**, et lui seul.

```quiz
prompt: "Avant de regarder : combien de review apps existent quand ce pipeline est fini ?"
answers:
  - "Une, pour la branche division"
  - "Deux : une pour division, une pour main"
  - "Aucune : un environnement se crée à la main dans Operate > Environments"
correct: 1
explanation: "deploy:review ne tourne que dans un pipeline de merge request, et son nom d'environnement vient de la branche : review/division. main n'a pas de merge request, donc pas de review app. L'environnement naît du job : rien à créer à la main."
```

Ouvrez la merge request : sous sa description, un encart *Deployed to review/division* apparaît quand `deploy:review` est fini, avec un bouton **View app**. Ouvrez-le : la page indique la branche et le commit, et la liste des opérations propose maintenant `divide`. Calculez 6 divisé par 3.

![L'encart de la merge request : pipeline de merge request réussi, Deployed to review/division, bouton View app et bouton d'arrêt (projet de test calculatrice-review-r8b, décembre 2026)](assets/02-2-mr-deployed.webp)

![La review app de la branche division sur gitlab.io : le bandeau donne la branche et le commit, la calculatrice affiche 6 divide 3 = 2 (projet de test calculatrice-review-r8b, décembre 2026)](assets/02-2-review-app.webp)

Ouvrez ensuite **Operate**, **Environments** : l'onglet **Active** liste `review/division`, avec son dernier déploiement, le commit, et un bouton **Open** pour ouvrir l'application. Le terminal en donne l'état :

```exec
label: "Afficher le pipeline de merge request et les environnements"
---
sh atelier/tools/pipeline.sh --mr --envs
```

Les lignes `env` donnent chaque environnement du projet et son état : `available` tant qu'il est déployé.

```verify
OUT=$(sh atelier/tools/pipeline.sh --mr --envs) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de merge request n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "$OUT" | grep -q '^deploy:review success$' || { echo "deploy:review n'a pas réussi dans le pipeline de merge request : ouvrez son log dans Build > Jobs."; exit 1; }
echo "$OUT" | grep -qE '^env review/division available( |$)' || { echo "L'environnement review/division n'est pas disponible : la merge request est-elle ouverte depuis la branche division ?"; exit 1; }
echo "La review app de la branche division est déployée."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Une collègue ouvre une seconde merge request, depuis la branche fix/Arrondi. Que devient la review app de division ?"
    answers:
      - "Rien : la nouvelle merge request a son propre environnement, review/fix-arrondi"
      - "Elle est remplacée : un projet n'a qu'une review app à la fois"
      - "Le pipeline échoue : le / du nom de la branche est interdit dans un nom d'environnement"
    correct: 1
    explanation: "Le nom vient de CI_COMMIT_REF_SLUG, la forme réduite du nom de la branche : fix/Arrondi devient fix-arrondi. Chaque branche a son environnement ; avec un nom fixe, review, chaque déploiement écraserait celui de l'autre."
  - prompt: "Pourquoi la page propose-t-elle divide alors que main ne la connaît pas ?"
    answers:
      - "Le job copie l'operations.js du commit qu'il teste, celui de la branche division"
      - "gitlab.io recompile la calculatrice à chaque visite"
      - "La page lit operations.js sur main, mis à jour par la merge request"
    correct: 1
    explanation: "Un pipeline de merge request tourne sur le code de la branche : deploy:review y copie operations.js tel qu'il est dans ce commit. C'est ce qui fait l'intérêt d'une review app : essayer le changement avant de le fusionner."
```
