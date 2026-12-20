---
title: "02 - Un seul pipeline par changement"
description: "Voir une merge request lancer deux pipelines sur le même commit, puis n'en garder qu'un avec workflow:rules et la variable des merge requests ouvertes."
---

Un même commit peut lancer plusieurs pipelines : un **pipeline de branche**, quand la branche est poussée, et un **pipeline de merge request**, quand une merge request est ouverte sur cette branche. Deux pipelines qui font le même travail coûtent deux fois les minutes de calcul, et le relecteur ne sait pas lequel regarder. Cette étape le voit, puis le corrige.

## 02.1 - Voir deux pipelines pour un même commit

<!-- goal: run, observe -->

🧪 **Expérience.** Proposez un petit changement par une merge request : un test pour `multiply`, qui n'en a pas. Créez une branche :

```exec
label: "Créer la branche test-multiply"
---
(cd atelier/calculatrice && git switch -c test-multiply)
```

Ajoutez le test à la fin de `test.js` :

| Morceau | Rôle |
|---|---|
| `cat >> atelier/calculatrice/test.js` | ajoute à la fin du fichier ce que `cat` lit, sans effacer le reste |
| `<<'EOF'` … `EOF` | ce que `cat` lit : les lignes qui suivent, jusqu'à la ligne `EOF` |

```exec
label: "Ajouter le test de multiply"
---
cat >> atelier/calculatrice/test.js <<'EOF'

describe('multiplication', () => {
  it('multiplie deux nombres', () => {
    assert.strictEqual(require('./operations').multiply(4, 3), 12);
  });
});
EOF
```

Publiez la branche en ouvrant la merge request dans le même geste :

```exec
label: "Publier la branche et ouvrir la merge request"
---
(cd atelier/calculatrice && git commit -am "Tester multiply" && git push -u origin test-multiply -o merge_request.create -o merge_request.target=main -o merge_request.remove_source_branch)
```

| Morceau | Rôle |
|---|---|
| `git push -u origin test-multiply` | envoie la branche et la suit : les `git push` suivants n'ont plus besoin de la nommer |
| `-o merge_request.create` | une **option de push** : GitLab ouvre une merge request pour cette branche |
| `-o merge_request.target=main` | la merge request propose de fusionner dans `main` |
| `-o merge_request.remove_source_branch` | coche *Delete source branch* : la fusion supprimera la branche |

```quiz
prompt: "Avant de regarder : combien de pipelines ce push lance-t-il sur le commit « Tester multiply » ?"
answers:
  - "Deux : un pipeline de branche pour le push, un pipeline de merge request pour la merge request ouverte"
  - "Un : un commit, un pipeline"
  - "Aucun : un pipeline ne se lance que sur main"
correct: 1
explanation: "Le push lance le pipeline de la branche. La merge request ouverte en lance un second, parce que le fichier a au moins un job prévu pour les merge requests : la règle $CI_PIPELINE_SOURCE == \"merge_request_event\" de unit-tests."
```

Ouvrez la merge request (son adresse est dans la réponse du `git push`), onglet **Pipelines**, puis **Build**, **Pipelines** : le même commit y apparaît deux fois. Le terminal liste les pipelines du commit où en est votre dépôt local, avec leur source :

```exec
label: "Lister les pipelines du commit"
---
sh atelier/tools/pipeline.sh --commit
```

`push` désigne le pipeline de branche, `merge_request_event` le pipeline de merge request.

```verify
OUT=$(sh atelier/tools/pipeline.sh --commit) || exit 1
echo "$OUT" | grep -q ' push ' || { echo "Le commit n'a pas de pipeline de branche : la branche test-multiply est-elle poussée ?"; exit 1; }
echo "$OUT" | grep -q ' merge_request_event ' || { echo "Le commit n'a pas de pipeline de merge request : la merge request est-elle ouverte ? Relancez la vérification dans quelques secondes."; exit 1; }
echo "Le commit a bien deux pipelines : $(echo "$OUT" | awk '{print $3}' | tr '\n' ' ')"
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Vous poussez un second commit sur test-multiply, la merge request toujours ouverte. Combien de pipelines en plus ?"
    answers:
      - "Un de plus : GitLab n'en relance qu'un"
      - "Aucun : la merge request est déjà testée"
      - "Deux de plus : chaque push sur une branche qui a une merge request ouverte en lance deux"
    correct: 3
    explanation: "Rien n'a changé dans la configuration : chaque push lance le pipeline de branche, et chaque nouveau commit d'une merge request ouverte lance son pipeline de merge request. Le doublon se répète à chaque commit."
```

## 02.2 - Choisir le pipeline avec workflow:rules

<!-- goal: configure -->

Le bloc `workflow:` décide, avant tout job, si un pipeline est créé. `atelier/pipelines/02-workflow.yml` est le pipeline de départ, plus ce bloc. Copiez-le à la place du pipeline de la calculatrice, sur la branche `test-multiply` :

```exec
label: "Prendre le pipeline de l'étape 02"
---
cp atelier/pipelines/02-workflow.yml atelier/calculatrice/.gitlab-ci.yml
```

Le bloc ajouté, avec le blanc que vous allez remplir :

```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $____  # la variable prédéfinie qui n'existe que si la branche a une merge request ouverte
      when: never
    - if: $CI_COMMIT_BRANCH
```

Les règles se lisent de haut en bas, et la première qui correspond décide :

| Règle | Elle correspond à | Résultat |
|---|---|---|
| `$CI_PIPELINE_SOURCE == "merge_request_event"` | un pipeline de merge request | créé |
| `$CI_COMMIT_BRANCH && $____` avec `when: never` | un pipeline de branche, sur une branche qui a une merge request ouverte | pas de pipeline |
| `$CI_COMMIT_BRANCH` | tout autre pipeline de branche, par exemple sur `main` | créé |

Un pipeline qu'aucune règle ne retient n'est pas créé. Il reste à trouver la variable de la deuxième règle : GitLab la définit seulement quand la branche est la source d'une merge request ouverte. Ouvrez `atelier/calculatrice/.gitlab-ci.yml` et remplacez `____` par son nom, sans le `$`, déjà écrit. Le commentaire peut rester.

📖 [GitLab : Predefined CI/CD variables reference](https://docs.gitlab.com/ci/variables/predefined_variables/#predefined-variables)

```hint
Dans la table des variables prédéfinies, cherchez celles dont le nom commence par `CI_OPEN_`. Celle qu'il faut liste les merge requests ouvertes dont la branche est la source : elle n'existe que si la branche en a une.
```

```solution
`atelier/calculatrice/.gitlab-ci.yml` :
```yaml
workflow:
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```
```

```verify
F=atelier/calculatrice/.gitlab-ci.yml
grep -q '^workflow:' "$F" || { echo "$F n'a pas de bloc workflow : copiez atelier/pipelines/02-workflow.yml (bloc ci-dessus), depuis le dossier du lab."; exit 1; }
grep -q '____' "$F" && { echo "Il reste un blanc ____ dans $F : remplacez-le par le nom de la variable."; exit 1; }
grep -qE '^    - if: \$CI_COMMIT_BRANCH && \$CI_OPEN_MERGE_REQUESTS *(#.*)?$' "$F" || { echo "La deuxième règle n'écarte pas encore une branche qui a une merge request ouverte : il manque la variable de GitLab qui liste ces merge requests."; exit 1; }
echo "La règle écarte le pipeline de branche quand une merge request est ouverte."
```

Publiez ce pipeline sur la branche `test-multiply`, où la merge request est toujours ouverte :

```exec
label: "Publier workflow:rules sur la branche"
---
(cd atelier/calculatrice && git commit -am "Un seul pipeline par changement" && git push)
```

Puis listez les pipelines de ce nouveau commit, une fois le push fini :

```exec
label: "Lister les pipelines du nouveau commit"
---
sh atelier/tools/pipeline.sh --commit
```

Le nouveau commit n'a plus qu'un pipeline, de merge request. Ouvrez-le : il contient tous les jobs sauf `livrer`, réservé à `main` par sa règle. En 02.1, le pipeline de merge request n'avait que `unit-tests`, le seul job prévu pour les merge requests ; avec `workflow:rules`, un job sans `rules` tourne aussi dans les pipelines de merge request.

```verify
OUT=$(sh atelier/tools/pipeline.sh --commit) || exit 1
[ -n "$OUT" ] || { echo "Le dernier commit n'a pas encore de pipeline : le git push a-t-il réussi ? Relancez la vérification dans quelques secondes."; exit 1; }
echo "$OUT" | grep -q ' push ' && { echo "Le commit a encore un pipeline de branche : la deuxième règle de workflow est-elle bien celle de la solution, et la merge request ouverte ?"; exit 1; }
[ "$(echo "$OUT" | grep -c ' merge_request_event ')" -eq 1 ] || { echo "On attend un seul pipeline de merge request pour ce commit : $OUT"; exit 1; }
echo "Un seul pipeline, de merge request, pour ce commit."
```

## 02.3 - Fusionner et revenir sur main

<!-- goal: run -->

Quand le pipeline de merge request est vert, cliquez **Merge** dans la merge request. GitLab fusionne dans `main`, supprime la branche `test-multiply`, et le push de la fusion sur `main` lance un pipeline de branche : `main` n'a pas de merge request ouverte, la troisième règle le crée.

Revenez sur `main` dans votre dépôt local et récupérez la fusion :

```exec
label: "Revenir sur main et récupérer la fusion"
---
(cd atelier/calculatrice && git switch main && git pull)
```

```verify
D=atelier/calculatrice
[ "$(git -C "$D" branch --show-current)" = main ] || { echo "Votre dépôt n'est pas sur main : git switch main, dans $D."; exit 1; }
grep -q 'CI_OPEN_MERGE_REQUESTS' "$D/.gitlab-ci.yml" || { echo "main n'a pas encore workflow:rules : la merge request est-elle fusionnée ? Puis git pull, dans $D."; exit 1; }
OUT=$(sh atelier/tools/pipeline.sh) || exit 1
echo "$OUT" | head -1 | grep -q ' success$' || { echo "Le dernier pipeline de main n'est pas vert : $(echo "$OUT" | head -1). En cours ? Relancez la vérification dans une minute."; exit 1; }
echo "main a workflow:rules, et son pipeline est vert, $(echo "$OUT" | sed -n 2p) : notez-la."
```

⚖️ **Remarque.** Ce `workflow` garde le pipeline de merge request et écarte celui de branche. L'inverse se défend aussi : garder les pipelines de branche et n'avoir aucun pipeline de merge request. Le pipeline de merge request a deux avantages : il s'affiche dans la merge request, et des réglages comme *Pipelines must succeed* s'appuient sur lui. Écrire ces trois règles soi-même vaut mieux que reprendre un modèle de GitLab : le modèle *MergeRequest-Pipelines* est déprécié, et il ne crée aucun pipeline sur une branche sans merge request.
