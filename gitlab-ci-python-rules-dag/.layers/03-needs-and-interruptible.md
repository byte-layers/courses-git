---
title: "03 - Démarrer plus tôt, annuler ce qui est dépassé"
description: "Mesurer la durée d'un pipeline où les stages s'enchaînent, puis avec needs, qui fait démarrer chaque job dès que ses dépendances sont prêtes ; rendre les jobs interruptibles pour qu'un push annule le pipeline dépassé ; fusionner jusqu'à main et y voir le déploiement manuel."
---

Par défaut, un stage attend que **tous** les jobs du stage précédent soient finis. Le mot-clé **`needs`** remplace cette attente par des dépendances explicites : un job démarre dès que les jobs qu'il cite ont réussi. Les jobs et leurs dépendances forment alors un graphe, le **DAG**. 03.1 est un **objectif**, mené comme une **expérience** ; 03.2 est un **objectif moins guidé** ; 03.3 est un **objectif**.

## 03.1 - Mesurer stages contre needs

<!-- goal: configure, measure -->

🧪 **Expérience.** Pour rendre l'effet visible sur un projet aussi petit, on ajoute une attente artificielle de 20 secondes aux tests, et un faux job d'analyse dans un nouveau stage `scan`, lui aussi de 20 secondes. Le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) y mettra de vraies analyses.

Dans `.gitlab-ci.yml`, ajoutez `scan` entre `test` et `deploy` dans la liste `stages`, ajoutez `- sleep 20` en première ligne du `script` de `unit-test-job`, et ce job :

```yaml
fake-scan:
  stage: scan
  script:
    - sleep 20
    - echo "scan ok"
```

Publiez, attendez la fin du pipeline, et notez sa durée, affichée dans **Build > Pipelines** :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Ajoute un faux scan" && git push
```

`unit-test-job` attend `build-app`, puis `fake-scan` attend `unit-test-job` : les deux attentes s'additionnent. Pourtant le scan n'a pas besoin des tests, seulement de ce que `build-app` prépare.

🚧 **À écrire** : faites dépendre `unit-test-job` et `fake-scan` de `build-app` seulement.

```yaml
  # TODO : dans unit-test-job et dans fake-scan, une dépendance
  #        explicite à build-app, avec needs
```

📖 [GitLab : `needs`](https://docs.gitlab.com/ci/yaml/#needs) · [Needs dependency visualization](https://docs.gitlab.com/ci/pipelines/#group-jobs-by-stage-or-needs-configuration)

```hint
Une ligne dans chacun des deux jobs : `needs: [build-app]`.
```

Publiez, et attendez la fin du pipeline :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Tests et scan en parallèle" && git push
```

Comparez les deux durées. Sur les instances GitLab où le lab a été rejoué, le pipeline est passé de 67 secondes à 39, puis de 86 à 44 sur un runner plus chargé : les durées varient. L'écart vient de ce que les deux jobs de 20 secondes tournent en même temps, alors qu'ils sont dans deux stages différents. Dans la vue du pipeline, l'option **Group jobs by** **Job dependencies** dessine le graphe : deux flèches partent de `build-app`.

Les stages gardent un rôle : ils rangent les jobs à l'affichage, et ils ordonnent ceux qui n'ont pas de `needs`. `deploy:prod`, sans `needs`, attend toujours la fin des stages précédents.

````solution
`.gitlab-ci.yml`, les deux jobs :

```yaml
unit-test-job:
  stage: test
  needs: [build-app]
  script:
    - sleep 20
    - .venv/bin/pytest
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

fake-scan:
  stage: scan
  needs: [build-app]
  script:
    - sleep 20
    - echo "scan ok"
```
````

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q '^fake-scan:' || { echo "Le job fake-scan manque."; exit 1; }
N=$(echo "$Y" | grep -cE 'needs: \[ *"?build-app"? *\]')
N2=$(echo "$Y" | grep -A1 -E '^  needs:$' | grep -cE '^ *- *"?build-app"?$')
[ $((N + N2)) -ge 2 ] || { echo "unit-test-job et fake-scan doivent dépendre chacun de build-app, avec needs."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Frules" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
S=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{[^}]*"status":"([a-z_]+)".*/\1/')
case "$S" in
  success) echo "Tests et scan démarrent ensemble, dès que build-app a fini." ;;
  failed) echo "Le dernier pipeline a échoué : lisez le log du job en rouge."; exit 1 ;;
  *) echo "Le dernier pipeline est encore « $S » : relancez la vérification dans une minute."; exit 1 ;;
esac
```

## 03.2 - Annuler le pipeline dépassé

<!-- goal: configure, observe -->

Cette section est **moins guidée** : un objectif, la documentation, et une vérification.

Quand vous poussez deux commits coup sur coup, le pipeline du premier ne sert plus à rien : seul compte celui du dernier. GitLab peut l'annuler, à deux conditions. Le réglage **Auto-cancel redundant pipelines** doit être actif, dans **Settings > CI/CD**, section **General pipelines** ; il l'est par défaut. Et les jobs déjà démarrés doivent être déclarés **interruptibles** : par prudence, GitLab n'arrête pas un job en cours qui n'a pas dit qu'on pouvait l'interrompre. Un pipeline dont aucun job n'a encore démarré est annulé dans tous les cas.

**Objectif** : dans `.gitlab-ci.yml`, rendre tous les jobs interruptibles en une seule déclaration, puis pousser deux commits à quelques secondes d'intervalle, et voir le premier pipeline passer à **canceled**.

📖 [GitLab : `interruptible`](https://docs.gitlab.com/ci/yaml/#interruptible) · [`default`](https://docs.gitlab.com/ci/yaml/#default) · [Auto-cancel redundant pipelines](https://docs.gitlab.com/ci/pipelines/settings/#auto-cancel-redundant-pipelines)

```hint
Le mot-clé `default`, en haut du fichier, donne une valeur à tous les jobs : `default:` puis, indenté, `interruptible: true`. Vous pouvez y ranger aussi `image: python:3.13-slim`, à la place de la ligne `image` globale. Pour deux push rapprochés : publiez le fichier, puis, sans attendre, un commit vide avec `git commit --allow-empty -m "Second push"` et `git push`.
```

> ⚖️ Un job qui modifie quelque chose hors du pipeline, un déploiement par exemple, ne doit pas être interrompu en cours de route : on lui met `interruptible: false`. Le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) le fait pour son déploiement. Ici, `deploy:prod` hérite pour l'instant du `true` du `default`.

````solution
`.gitlab-ci.yml`, en haut du fichier, à la place de la ligne `image` :

```yaml
default:
  image: python:3.13-slim
  interruptible: true
```

Puis :

```bash
git commit -am "Pipelines interruptibles" && git push
git commit --allow-empty -m "Second push" && git push
```
````

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Frules" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/rules."; exit 1; }
echo "$Y" | grep -q 'interruptible: true' || { echo "Aucun job n'est déclaré interruptible."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/rules" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
OK=""
for SHA in $(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | tr '{' '\n' | grep '"status":"canceled"' | sed -E 's/.*"sha":"([0-9a-f]+)".*/\1/'); do
  curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=$SHA" 2>/dev/null | grep -q 'interruptible: true' && OK=1
done
[ -n "$OK" ] || { echo "Aucun pipeline de la merge request annulé depuis que les jobs sont interruptibles : poussez deux commits à quelques secondes d'intervalle, pendant que le premier pipeline tourne."; exit 1; }
echo "Un pipeline dépassé a été annulé par le push suivant."
```

## 03.3 - Fusionner jusqu'à main

<!-- goal: observe -->

Fusionnez la merge request de `feat/rules` dans `develop` : son pipeline est vert, cliquez sur **Merge**. Ici, la branche de fonctionnalité peut être supprimée à la fusion.

Puis ouvrez une merge request de `develop` vers `main`, titre `Pipeline : règles et DAG`, et fusionnez-la à son tour, une fois son pipeline vert. La fusion lance un pipeline sur `main` : ouvrez-le dans **Build > Pipelines**. Le stage `deploy` contient `deploy:prod`, en gris, avec un bouton ▶ : sa règle l'a fait entrer, puisque `main` est la branche par défaut, et `when: manual` attend votre clic. Cliquez si vous voulez : le log affiche le commit court.

Le pipeline de `main` est marqué **blocked** : tous ses autres jobs ont réussi, mais `when: manual` posé dans `rules` rend le job bloquant (`allow_failure: false` par défaut), et le pipeline attend votre clic pour se terminer. Avec `allow_failure: true` sur `deploy:prod`, il serait marqué **passed**.

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=main" 2>/dev/null | grep -q 'needs: \[build-app\]' || { echo "main n'a pas encore le pipeline de ce lab : les deux merge requests sont-elles fusionnées ?"; exit 1; }
ID=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null)
echo "$J" | grep -q '"name":"deploy:prod"' || { echo "Le dernier pipeline de main n'a pas deploy:prod : vérifiez sa règle."; exit 1; }
echo "$J" | grep -q '"name":"unit-test-job"' || { echo "Le pipeline de main doit lancer unit-test-job : sa seconde règle vise la branche par défaut."; exit 1; }
echo "main a son pipeline, avec les tests et deploy:prod qui attend un clic."
```

Mettez votre clone à jour :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull && git switch develop && git pull
```

## Récapitulatif

- Un push sur une branche qui a une merge request peut lancer deux pipelines ; les quatre règles de **`workflow:rules`** n'en gardent qu'un.
- **`rules`** fait entrer un job selon le contexte (`if`), les fichiers changés (`changes`, réservé aux merge requests) ou la présence d'un fichier (`exists`) ; `when: manual` l'y met sans le lancer.
- **`needs`** fait démarrer un job dès que ses dépendances ont réussi : les jobs indépendants tournent en parallèle, même dans des stages différents.
- **`interruptible: true`** et **Auto-cancel redundant pipelines** annulent le pipeline qu'un push plus récent rend inutile ; un déploiement, lui, ne doit pas s'interrompre : ici, `deploy:prod` hérite encore de `true`, et le lab suivant le corrige.

Le lab [Accélérer et factoriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-cache-reuse) repart de ce pipeline.
