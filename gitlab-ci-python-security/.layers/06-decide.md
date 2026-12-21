---
title: "06 - Décider ce qui bloque"
description: "Choisir, contrôle par contrôle, ce qui arrête le pipeline et ce qui prévient seulement ; faire échouer Trivy sur les failles hautes, constater le blocage, régler le seuil, rendre Semgrep et Gitleaks bloquants, fusionner jusqu'à main, puis mettre le projet en privé ou le supprimer."
---

Tous les contrôles préviennent ; aucun n'arrête rien. Un pipeline où chaque job orange est ignoré finit par ne plus être lu. 06.1 est un **objectif moins guidé** : le but, la documentation, un indice ; 06.2 est un **objectif** guidé ; 06.3 est un **support**.

## 06.1 - Faire échouer Trivy sur les failles hautes

<!-- goal: configure, secure -->

**Objectif** : que `trivy-fs` fasse échouer le pipeline dès qu'il trouve une faille de sévérité HIGH ou CRITICAL. Deux choses s'y opposent aujourd'hui : la commande de Trivy sort toujours en succès, et le job a le droit d'échouer. Publiez, puis ouvrez le pipeline de la merge request : vous devez le voir en **échec**.

📖 [Trivy : `--exit-code`](https://trivy.dev/docs/latest/configuration/others/#exit-code) · [GitLab : `allow_failure`](https://docs.gitlab.com/ci/yaml/#allow_failure)

```hint
La seconde ligne devient `- trivy fs --scanners vuln --severity HIGH,CRITICAL --exit-code 1 .`, et la ligne `allow_failure: true` de `trivy-fs` disparaît. Puis `git commit -am "Trivy bloque les failles hautes"` et `git push`.
```

`trivy-fs` est rouge, le pipeline est en **échec**, et la merge request le montre. Si le projet exigeait un pipeline réussi pour fusionner (**Settings > Merge requests > Pipelines must succeed**), le bouton **Merge** serait bloqué. La faille de Flask est de sévérité **HIGH**.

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
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
F=0
for I in $(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | cut -d: -f2 | head -4); do
  curl -fsS "$A/pipelines/$I/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"trivy-fs"' | grep '"status":"failed"' | grep -q '"allow_failure":false' && F=1
done
[ "$F" = 1 ] || { echo "Aucun pipeline récent n'a de trivy-fs en échec bloquant : --exit-code 1 est-il ajouté, allow_failure retiré, et le pipeline terminé ?"; exit 1; }
echo "Trivy a bloqué le pipeline sur la faille HIGH de Flask."
```

## 06.2 - Choisir le seuil, rendre les autres bloquants

<!-- goal: configure, secure -->

Deux façons de rendre le pipeline vert : corriger, c'est-à-dire monter Flask à une version corrigée et recalculer `requirements.lock`, ou accepter la faille en connaissance de cause et relever le seuil. Le projet garde ici sa dépendance ancienne : relevez le seuil de `trivy-fs` à `CRITICAL` seulement. Les failles hautes restent dans le rapport HTML et dans les journaux de `pip-audit` et `osv-scanner`, qui continuent de prévenir.

`semgrep` et `gitleaks` sont verts depuis le retrait de l'`eval` et la déclaration de la clé : rendez-les **bloquants**, pour qu'un nouvel `eval` ou un nouveau secret arrête le pipeline.

🚧 **À écrire** : dans `.gitlab-ci.yml`, le seuil de `trivy-fs` à `CRITICAL`, et plus de `allow_failure` sur `semgrep` ni sur `gitleaks`. Publiez.

📖 [Trivy : filtrer par sévérité](https://trivy.dev/docs/latest/configuration/filtering/#by-severity)

```hint
Sur la seconde ligne de `trivy-fs`, `--severity CRITICAL --exit-code 1`. Dans `semgrep` et `gitleaks`, supprimez la ligne `allow_failure: true`. Seuls `pip-audit` et `osv-scanner` la gardent.
```

````solution
`.gitlab-ci.yml` :

```yaml
trivy-fs:
  stage: scan
  needs: []
  image:
    name: aquasec/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
    entrypoint: [""]
  script:
    - trivy fs --scanners vuln --format template --template "@/contrib/html.tpl" --output trivy-report.html .
    - trivy fs --scanners vuln --severity CRITICAL --exit-code 1 .
  artifacts:
    when: always
    paths:
      - trivy-report.html

semgrep:
  stage: scan
  needs: []
  image:
    name: semgrep/semgrep:1.184.0
    entrypoint: [""]
  script:
    - semgrep scan --config p/default --metrics=off --error .

gitleaks:
  stage: scan
  needs: []
  image:
    name: zricethezav/gitleaks:v8.30.1
    entrypoint: [""]
  variables:
    GIT_DEPTH: "0"
  script:
    - gitleaks git --verbose --redact .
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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null)
L2=$(echo "$Y" | grep 'trivy fs' | grep -v 'html.tpl')
echo "$L2" | grep -qE -- '--severity CRITICAL( |$)' && echo "$L2" | grep -q -- '--exit-code 1' || { echo "La seconde ligne de trivy-fs doit être filtrée sur CRITICAL, avec --exit-code 1."; exit 1; }
[ "$(echo "$Y" | grep -c 'allow_failure: true')" = 2 ] || { echo "Seuls pip-audit et osv-scanner gardent allow_failure: true."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n')
for N in trivy-fs semgrep gitleaks; do
  echo "$J" | grep "\"name\":\"$N\"" | grep -q '"status":"success"' || { echo "$N n'est pas vert dans le dernier pipeline : attendez sa fin, ou lisez son journal."; exit 1; }
done
echo "Trivy bloque le critique, Semgrep et Gitleaks bloquent, les autres préviennent."
```

Fusionnez la merge request de `feat/security` dans `develop`, puis ouvrez et fusionnez une merge request de `develop` vers `main`, titre `Contrôles de sécurité`.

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
curl -fsS "$A/repository/files/requirements.lock?ref=main" >/dev/null 2>&1 || { echo "main n'a pas encore requirements.lock : les deux merge requests sont-elles fusionnées ?"; exit 1; }
ID=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"gitleaks"' | grep -q '"status":"success"' || { echo "Le dernier pipeline de main n'a pas encore de gitleaks vert : attendez sa fin."; exit 1; }
echo "main a ses contrôles de sécurité."
```

Mettez votre clone à jour :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull && git switch develop && git pull
```

## 06.3 - Ranger le projet

Le projet contient une dépendance vulnérable assumée et un faux secret dans son historique. Sur gitlab.com, un projet public est lu par des robots qui cherchent exactement cela : passez-le en **privé** (**Settings > General > Visibility, project features, permissions**, puis **Project visibility**), ou supprimez-le (**Settings > General > Advanced > Delete project**). Les fichiers de votre poste restent.

Pour aller plus loin, trois pistes qui sortent de ce lab : SonarQube, qui ajoute la qualité du code et un tableau de bord aux résultats de sécurité ; `trivy image`, qui analyse l'image construite et non plus seulement les dépendances déclarées ; et les modèles de sécurité de GitLab (SAST, Secret Detection, Dependency Scanning), qui alimentent le tableau de vulnérabilités des offres payantes.

```acknowledge
J'ai passé le projet en privé ou je l'ai supprimé, ou il est sur une instance locale
```

Si vous avez créé un token, supprimez-le : effacez le fichier, puis, dans **Edit profile > Access > Personal access tokens**, ouvrez le menu **⋮** en face de `byte-layers`, choisissez **Revoke** et confirmez.

```exec
label: "Supprimer le token"
rm -f ~/byte-layers/git/ci-python/.jeton-gitlab
```

## Récapitulatif

- Quatre familles, quatre questions : **SCA** pour les failles connues des dépendances, **SAST** pour les motifs dangereux du code, **secrets** pour l'historique entier, **intégrité** pour installer exactement ce qui a été vérifié.
- Trois scanners de la même famille ne rendent pas la même liste : un résultat se lit et se recoupe.
- Un rapport est un artefact `when: always` ; un contrôle qui prévient est `allow_failure: true`, pas `|| true` ; `after_script` tourne même après un échec.
- `GIT_DEPTH: "0"` donne à Gitleaks tout l'historique ; un secret poussé se **révoque**, puis se déclare dans `.gitleaksignore`.
- `--require-hashes` et les digests figent ce qui s'installe ; les outils de sécurité sont des dépendances comme les autres.
- Bloquer est une décision par contrôle et par seuil : `--exit-code` et le retrait de `allow_failure`.

Ce lab termine la stack [Les essentiels de la CI pour les pipelines GitLab](https://byte-layers.com/fr/stacks/gitlab-ci-python).
