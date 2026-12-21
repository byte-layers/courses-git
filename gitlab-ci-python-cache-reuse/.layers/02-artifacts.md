---
title: "02 - Un résultat garanti : l'artefact"
description: "Faire écrire par pytest un rapport JUnit, le garder en artefact même quand les tests échouent et le faire lire par GitLab dans l'onglet Tests ; puis voir un job qui compte sur le cache échouer quand le cache n'est pas encore là."
---

Le cache sert à **aller plus vite** : il peut manquer, et le job doit marcher quand même. L'**artefact**, lui, sert à **transmettre un résultat** : GitLab le garde avec le job, le rend téléchargeable, et le livre à coup sûr aux jobs qui en dépendent par `needs`. 02.1 est un **objectif** ; 02.2 est une **expérience**.

| | Cache | Artefact |
|---|---|---|
| But | accélérer ; tout est reconstructible | transmettre ou garder un résultat |
| Garantie | au mieux : il peut manquer | garanti aux jobs suivants du pipeline |
| Portée | par clé, d'un pipeline à l'autre | par job, dans son pipeline |
| Exemples | `.venv/`, téléchargements de pip | rapport de tests, paquet construit, rapport d'analyse |

## 02.1 - Le rapport des tests en artefact

<!-- goal: configure, observe -->

pytest sait écrire ses résultats au format **JUnit XML**, un format que la plupart des outils de CI lisent : l'option `--junitxml=report.xml` le fait en plus de l'affichage habituel. Déclaré comme **rapport** d'artefact, ce fichier est lu par GitLab, qui en tire un onglet **Tests** dans le pipeline et un résumé dans la merge request.

🚧 **À écrire** : dans `.gitlab-ci.yml`, au job `unit-test-job`, faites écrire le rapport par pytest, et gardez-le en artefact.

```yaml
  script:
    # TODO : lancer pytest avec l'option --junitxml=report.xml
  artifacts:
    # TODO : garder l'artefact même si le job échoue, avec when
    # TODO : déclarer report.xml comme rapport JUnit, avec reports
```

Le rapport sert surtout le jour où des tests échouent. Or, par défaut, un job en échec ne garde pas ses artefacts : la page de `artifacts:when` dit quelle valeur change cela.

📖 [GitLab : `artifacts:when`](https://docs.gitlab.com/ci/yaml/#artifactswhen) · [`artifacts:reports:junit`](https://docs.gitlab.com/ci/yaml/artifacts_reports/#artifactsreportsjunit) · [Unit test reports](https://docs.gitlab.com/ci/testing/unit_test_reports/) · [pytest : `--junitxml`](https://docs.pytest.org/en/stable/how-to/output.html#creating-junitxml-format-files)

```hint
`- .venv/bin/pytest --junitxml=report.xml` dans le script ; puis `artifacts:`, avec `when: always` et `reports:`, sous lequel `junit: report.xml`.
```

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Rapport des tests en artefact" && git push
```

Le log de `unit-test-job` se termine par l'envoi du rapport :

```text
-------- generated xml file: /builds/…/ipconvert/report.xml ---------
Uploading artifacts for successful job
report.xml: found 1 matching artifact files and directories
Uploading artifacts as "junit" to coordinator... 201 Created
```

Dans la page du pipeline, l'onglet **Tests** liste les tests un par un, avec leur durée. Dans la merge request, l'encadré du pipeline dit combien de tests ont réussi ; un test qui échoue y apparaît par son nom, sans ouvrir de log.

````solution
`.gitlab-ci.yml`, le job `unit-test-job` :

```yaml
unit-test-job:
  stage: test
  needs: [build-app]
  cache:
    key:
      files:
        - requirements.txt
    paths:
      - .venv/
    policy: pull
  script:
    - .venv/bin/pytest --junitxml=report.xml
  artifacts:
    when: always
    reports:
      junit: report.xml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes:
        - "**/*.py"
        - "requirements*.txt"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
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
JETON=~/byte-layers/git/ci-python/.jeton-gitlab; case "$H" in https://*) [ -s "$JETON" ] || JETON="" ;; *) JETON="" ;; esac
curl() { if [ -n "$JETON" ]; then command curl -H @- "$@" <<EOF
PRIVATE-TOKEN: $(cat "$JETON")
EOF
else command curl "$@"; fi; }
case "$(curl -s -o /dev/null -w '%{http_code}' "$A")" in
  429) if [ -n "$JETON" ]; then echo "GitLab limite les lectures de votre compte : attendez une minute, puis relancez la vérification."; else echo "GitLab limite les lectures sans token : 60 par heure pour une même connexion internet. Votre travail n'est pas en cause. Attendez, ou créez un token (« Plusieurs sur la même connexion ? », étape 01)."; fi; exit 1 ;;
  401) echo "GitLab refuse le token de ~/byte-layers/git/ci-python/.jeton-gitlab : il a expiré ou il est mal copié. Recréez-le, ou supprimez ce fichier."; exit 1 ;;
  403) echo "Le token de ~/byte-layers/git/ci-python/.jeton-gitlab n'a pas la portée read_api : recréez-le avec cette seule portée, ou supprimez ce fichier."; exit 1 ;;
esac
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/cache."; exit 1; }
echo "$Y" | grep -q 'junitxml=report.xml' || { echo "pytest ne reçoit pas l'option --junitxml=report.xml."; exit 1; }
echo "$Y" | grep -q 'junit: report.xml' || { echo "report.xml n'est pas déclaré comme rapport junit."; exit 1; }
echo "$Y" | grep -q 'when: always' || { echo "L'artefact n'est pas gardé quand le job échoue : il manque artifacts:when."; exit 1; }
SHA=$(curl -fsS "$A/repository/branches/feat%2Fcache" 2>/dev/null | sed -E 's/.*"commit":\{"id":"([0-9a-f]+)".*/\1/')
ID=$(curl -fsS "$A/pipelines?sha=$SHA" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
T=$(curl -fsS "$A/pipelines/$ID/test_report_summary" 2>/dev/null)
echo "$T" | grep -qE '"count":[1-9]' || { echo "GitLab n'a lu aucun test dans le dernier pipeline : attendez sa fin, et vérifiez que unit-test-job y tourne."; exit 1; }
echo "GitLab lit le rapport des tests du dernier pipeline."
```

## 02.2 - Ne jamais compter sur le cache

<!-- goal: observe -->

🧪 **Expérience.** Ce job lance les tests en supposant que `.venv/` est dans le cache, sans attendre `build-app` : `needs: []` le fait démarrer dès le début du pipeline, et `policy: pull` le fait seulement lire le cache.

Ajoutez-le à `.gitlab-ci.yml`, et changez dans le même commit le commentaire de `requirements.txt` : la clé du cache change, il n'existe pas encore.

```yaml
flaky-job:
  stage: test
  needs: []
  cache:
    key:
      files:
        - requirements.txt
    paths:
      - .venv/
    policy: pull
  script:
    - .venv/bin/pytest
```

La commande suivante change le commentaire de `requirements.txt`, puis publie les deux fichiers :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && sed -i.bak 's/^# Outils de test$/# Outils de test, épinglés/' requirements.txt && rm requirements.txt.bak && git commit -am "Ajoute flaky-job" && git push
```

`flaky-job` échoue : `.venv/bin/pytest: No such file or directory`, après `WARNING: Cache file does not exist`. Attendez que `build-app` ait fini et écrit le cache, puis relancez le pipeline sans rien changer ; un push plus tôt annulerait le pipeline en cours, et son cache avec, puisque les jobs sont interruptibles.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit --allow-empty -m "Relance" && git push
```

Cette fois, `build-app` a rempli le cache au pipeline précédent, et `flaky-job` passe. Le même job, sur le même code, échoue ou réussit selon l'état d'un cache : c'est la définition d'un job instable, *flaky*. Ici on l'a provoqué ; en vrai, un cache manque parce qu'il a expiré, parce que le job tombe sur un autre runner, ou parce qu'il a été vidé à la main.

La règle : la **justesse** d'un job ne dépend jamais du cache ; seule sa **vitesse** en dépend. `unit-test-job` la respecte, parce qu'il attend `build-app` par `needs` : quand le cache manque, `build-app` reconstruit `.venv/` et réécrit le cache avant les tests.

Retirez `flaky-job` du fichier, et publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Retire flaky-job" && git push
```

> ⚖️ Pour transmettre `.venv/` de façon garantie, il faudrait en faire un artefact de `build-app`. GitLab le permet, mais un environnement Python pèse vite des dizaines de mégaoctets, envoyés puis téléchargés à chaque job : on garde le cache à clé pour la vitesse, et les artefacts pour les résultats. 📖 [Cache ou artefacts : partager des fichiers entre jobs](https://byte-layers.com/fr/bits/cache-vs-artifacts)

```verify
C=$(cat ~/byte-layers/git/ci-python/url 2>/dev/null)
[ -n "$C" ] || { echo "L'adresse du projet n'est pas enregistrée dans ~/byte-layers/git/ci-python/url."; exit 1; }
case "$C" in
  git@*) H="https://$(echo "$C" | sed -E 's#git@([^:]+):.*#\1#')"; P=$(echo "$C" | sed -E 's#git@[^:]+:##') ;;
  *) H=$(echo "$C" | sed -E 's#^(https?://)([^/@]*@)?([^/]+)/.*#\1\3#'); P=$(echo "$C" | sed -E 's#^https?://[^/]+/##') ;;
esac
A="$H/api/v4/projects/$(echo "$P" | sed -E 's#\.git$##; s#/#%2F#g')"
JETON=~/byte-layers/git/ci-python/.jeton-gitlab; case "$H" in https://*) [ -s "$JETON" ] || JETON="" ;; *) JETON="" ;; esac
curl() { if [ -n "$JETON" ]; then command curl -H @- "$@" <<EOF
PRIVATE-TOKEN: $(cat "$JETON")
EOF
else command curl "$@"; fi; }
case "$(curl -s -o /dev/null -w '%{http_code}' "$A")" in
  429) if [ -n "$JETON" ]; then echo "GitLab limite les lectures de votre compte : attendez une minute, puis relancez la vérification."; else echo "GitLab limite les lectures sans token : 60 par heure pour une même connexion internet. Votre travail n'est pas en cause. Attendez, ou créez un token (« Plusieurs sur la même connexion ? », étape 01)."; fi; exit 1 ;;
  401) echo "GitLab refuse le token de ~/byte-layers/git/ci-python/.jeton-gitlab : il a expiré ou il est mal copié. Recréez-le, ou supprimez ce fichier."; exit 1 ;;
  403) echo "Le token de ~/byte-layers/git/ci-python/.jeton-gitlab n'a pas la portée read_api : recréez-le avec cette seule portée, ou supprimez ce fichier."; exit 1 ;;
esac
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/cache" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
FAIL=""; OK=""
for I in $(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | cut -d: -f2 | head -8); do
  J=$(curl -fsS "$A/pipelines/$I/jobs?include_retried=true" 2>/dev/null | tr '{' '\n' | grep '"name":"flaky-job"')
  echo "$J" | grep -q '"status":"failed"' && FAIL=yes
  echo "$J" | grep -q '"status":"success"' && OK=yes
done
[ -n "$FAIL" ] && [ -n "$OK" ] || { echo "On attend flaky-job une fois en échec, puis une fois vert : changez requirements.txt avec le job, puis relancez."; exit 1; }
curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fcache" 2>/dev/null | grep -q '^flaky-job:' && { echo "Retirez flaky-job du fichier, puis publiez."; exit 1; }
echo "Vous avez vu flaky-job échouer puis réussir sur le même code, et il est retiré."
```
