---
title: "02 - Les failles connues des dépendances"
description: "Écrire un job pip-audit qui garde son rapport et prévient sans bloquer, un job Trivy qui produit un rapport HTML, ajouter OSV-Scanner, puis comparer ce que trois outils de la même famille trouvent sur la même dépendance."
---

La première famille lit `requirements.txt` et compare chaque version à des bases de failles publiées. Flask 2.2.0 y figure. 02.1 et 02.2 sont des **objectifs** ; 02.3 est une **expérience**.

## 02.1 - pip-audit, le contrôle de l'écosystème Python

<!-- goal: configure, secure -->

**pip-audit** est l'outil de la Python Packaging Authority : il résout les dépendances de `requirements.txt`, y compris celles qu'elles tirent elles-mêmes, et les compare à la base d'avis de PyPI. Un **avis** décrit une faille connue : la version touchée, la version corrigée, et souvent un identifiant **CVE**, le numéro public commun à tous les outils. Sa **sévérité**, de LOW à CRITICAL, vient de son score CVSS, de 0 à 10. Il sort en erreur dès qu'il trouve une faille.

Deux choix pour ce job. Le **rapport** doit survivre à l'échec, sinon on perd ce qu'il a trouvé au moment où on en a besoin : c'est un artefact avec `when: always`, comme le rapport des tests. Et tant que l'équipe n'a pas décidé quoi faire des failles déjà là, le job **prévient sans bloquer** : **`allow_failure: true`** laisse le pipeline continuer, et le job s'affiche en orange avec un point d'exclamation.

🚧 **À écrire** : dans `.gitlab-ci.yml`, un job `pip-audit` à partir de ce squelette.

```yaml
pip-audit:
  stage: scan
  # TODO : démarrer sans attendre build-app, avec needs et une liste vide
  script:
    - pip install pip-audit==2.10.1
    # TODO : pip-audit avec -r sur requirements.txt, -f markdown, -o pip-audit.md
  after_script:
    # TODO : afficher pip-audit.md dans le journal, avec cat
  artifacts:
    # TODO : garder pip-audit.md même en échec, avec when et paths
  # TODO : le job échoue sans bloquer le pipeline, avec allow_failure
```

`needs: []` : le job lit des fichiers du dépôt, il n'a besoin d'aucun autre job. `after_script` s'exécute même quand `script` a échoué, ce qui est exactement le cas ici quand une faille est trouvée.

📖 [pip-audit : usage](https://github.com/pypa/pip-audit#usage) · [GitLab : `after_script`](https://docs.gitlab.com/ci/yaml/#after_script) · [`allow_failure`](https://docs.gitlab.com/ci/yaml/#allow_failure)

```hint
`needs: []` ; dans `script`, `pip-audit -r requirements.txt -f markdown -o pip-audit.md` ; dans `after_script`, `cat pip-audit.md` ; `artifacts:` avec `when: always` et `paths:` puis `- pip-audit.md` ; enfin `allow_failure: true` au niveau du job.
```

````solution
`.gitlab-ci.yml` :

```yaml
pip-audit:
  stage: scan
  needs: []
  script:
    - pip install pip-audit==2.10.1
    - pip-audit -r requirements.txt -f markdown -o pip-audit.md
  after_script:
    - cat pip-audit.md
  artifacts:
    when: always
    paths:
      - pip-audit.md
  allow_failure: true
```
````

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Analyse des dépendances avec pip-audit" && git push
```

Ouvrez le job `pip-audit` du pipeline de la merge request. Le journal se termine par un tableau : Flask 2.2.0, l'identifiant de chaque avis (`PYSEC-…`) et les versions qui le corrigent. Le job est orange, le pipeline continue.

⚖️ **Pourquoi pas `|| true` ?** Écrire `pip-audit … || true` rend aussi le job vert, mais le pipeline ne garde alors aucune trace : un job vert ne se distingue pas d'un job qui n'a rien trouvé. `allow_failure: true` garde l'information (le job est orange, la merge request le montre) sans bloquer. C'est aussi la raison du `after_script` : une ligne de `script` placée après `pip-audit` ne s'exécuterait jamais quand il échoue.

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/security."; exit 1; }
echo "$Y" | grep -q '^pip-audit:' || { echo "Le job pip-audit n'est pas dans .gitlab-ci.yml."; exit 1; }
echo "$Y" | grep -q 'pip-audit -r requirements.txt' || { echo "pip-audit doit lire requirements.txt avec -r."; exit 1; }
echo "$Y" | grep -q 'allow_failure: true' || { echo "Le job pip-audit doit prévenir sans bloquer : allow_failure: true."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"pip-audit"')
echo "$J" | grep -q '"status":"failed"' || { echo "Le dernier pipeline de la merge request n'a pas encore de pip-audit en échec : attendez sa fin."; exit 1; }
echo "$J" | grep -q '"allow_failure":true' || { echo "Le job pip-audit du pipeline ne porte pas allow_failure: true."; exit 1; }
echo "pip-audit a trouvé la faille, sans bloquer le pipeline."
```

## 02.2 - Trivy, un scanner généraliste

<!-- goal: configure -->

**Trivy** lit les dépendances de nombreux langages, les images Docker, les fichiers d'infrastructure. Sa commande **`trivy fs`** analyse un dossier ; `--scanners vuln` la limite aux failles connues. Le job tourne dans l'image de Trivy, pas dans l'image Python du `default`.

Ce job produit deux sorties : un **rapport HTML** à télécharger, fabriqué avec le modèle `html.tpl` livré dans l'image, et un résumé dans le journal, filtré sur les sévérités hautes. Le rapport HTML se lit sans rien installer, par quelqu'un qui n'ouvre jamais un journal de job.

🚧 **À écrire** : dans `.gitlab-ci.yml`, un job `trivy-fs` à partir de ce squelette.

```yaml
trivy-fs:
  stage: scan
  needs: []
  image:
    name: aquasec/trivy:0.77.0
    entrypoint: [""]
  script:
    # TODO : trivy fs --scanners vuln sur le dossier courant, au format
    #        template, avec --template "@/contrib/html.tpl",
    #        et --output trivy-report.html
    # TODO : trivy fs --scanners vuln, filtré avec --severity HIGH,CRITICAL
  artifacts:
    # TODO : garder trivy-report.html même en échec
  allow_failure: true
```

`entrypoint: [""]` : l'image de Trivy lance `trivy` au démarrage ; GitLab a besoin d'un shell pour exécuter le `script`, et cette ligne retire la commande de démarrage.

📖 [Trivy : `trivy fs`](https://trivy.dev/docs/latest/target/filesystem/) · [Rapports par modèle](https://trivy.dev/docs/latest/configuration/reporting/#template) · [GitLab : `image:entrypoint`](https://docs.gitlab.com/ci/yaml/#imageentrypoint)

```hint
Première ligne : `trivy fs --scanners vuln --format template --template "@/contrib/html.tpl" --output trivy-report.html .` ; seconde : `trivy fs --scanners vuln --severity HIGH,CRITICAL .` ; puis `artifacts:` avec `when: always` et `paths:`, `- trivy-report.html`.
```

````solution
`.gitlab-ci.yml` :

```yaml
trivy-fs:
  stage: scan
  needs: []
  image:
    name: aquasec/trivy:0.77.0
    entrypoint: [""]
  script:
    - trivy fs --scanners vuln --format template --template "@/contrib/html.tpl" --output trivy-report.html .
    - trivy fs --scanners vuln --severity HIGH,CRITICAL .
  artifacts:
    when: always
    paths:
      - trivy-report.html
  allow_failure: true
```
````

Ajoutez aussi **OSV-Scanner**, de Google, qui interroge la base [OSV.dev](https://osv.dev) ; ce job est donné tel quel :

```yaml
osv-scanner:
  stage: scan
  needs: []
  image:
    name: ghcr.io/google/osv-scanner:v2.7.1
    entrypoint: [""]
  script:
    - /osv-scanner scan -L requirements.txt
  allow_failure: true
```

`scan -L` lit un fichier de dépendances précis, ici `requirements.txt`. Le chemin `/osv-scanner` est voulu : l'image range l'outil à sa racine, hors du `PATH`, et `entrypoint: [""]` retire la commande qui l'appelait.

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Analyse des dépendances avec Trivy et OSV-Scanner" && git push
```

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
Y=$(curl -fsS "$A/repository/files/.gitlab-ci.yml/raw?ref=feat%2Fsecurity" 2>/dev/null) || { echo "Pas de .gitlab-ci.yml sur feat/security."; exit 1; }
echo "$Y" | grep -q '^trivy-fs:' || { echo "Le job trivy-fs n'est pas dans .gitlab-ci.yml."; exit 1; }
echo "$Y" | grep -q 'html.tpl' || { echo "trivy-fs doit produire le rapport HTML avec le modèle html.tpl."; exit 1; }
echo "$Y" | grep -q '^osv-scanner:' || { echo "Le job osv-scanner n'est pas dans .gitlab-ci.yml."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/security" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
ID=$(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
J=$(curl -fsS "$A/pipelines/$ID/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"trivy-fs"')
echo "$J" | grep -qE '"status":"(success|failed)"' || { echo "Le job trivy-fs du dernier pipeline n'est pas terminé : attendez sa fin."; exit 1; }
JID=$(echo "$J" | sed -E 's/^"id":([0-9]+).*/\1/')
curl -fsS "$A/jobs/$JID/artifacts/trivy-report.html" 2>/dev/null | grep -qi '<html' || { echo "Le job trivy-fs n'a pas gardé trivy-report.html en artefact."; exit 1; }
echo "Trivy et OSV-Scanner analysent les dépendances."
```

## 02.3 - Trois outils, trois réponses

<!-- goal: observe -->

🧪 **Expérience.** Ouvrez les journaux des trois jobs du dernier pipeline, et téléchargez l'artefact de `trivy-fs` (bouton **Download** de la page du job, ou **Browse** puis `trivy-report.html`).

| Job | Ce qu'il lit | Ce qu'il trouve sur Flask 2.2.0 |
|---|---|---|
| `pip-audit` | `requirements.txt` et tout ce que ses lignes tirent | deux avis : `PYSEC-2023-62`, corrigé en 2.2.5 et 2.3.2, et `PYSEC-2026-2151`, corrigé en 3.1.3 ; la version 2.10.1 affiche chaque ligne deux fois |
| `trivy-fs` | les lignes de `requirements.txt` telles qu'écrites | dans le journal, filtré sur HIGH et CRITICAL, une faille : `CVE-2023-30861`, de sévérité HIGH, le même défaut que `PYSEC-2023-62` sous son identifiant CVE ; le rapport HTML n'est pas filtré |
| `osv-scanner` | `requirements.txt`, dont il résout lui-même les dépendances indirectes | les deux avis de Flask, et deux autres sur **pygments 2.9.0** |

Les trois appartiennent à la même famille et ne rendent pas la même liste : chacun lit une base différente, mise à jour à un rythme différent, et ne résout pas les dépendances de la même manière. Les deux avis sur pygments sont des **faux positifs** pour ce projet : pytest accepte pygments à partir de la version 2.7.2, OSV-Scanner a retenu 2.9.0 pour faire sa résolution, alors que pip installe la plus récente, 2.21.0, qui n'est pas concernée. Le journal de `build-app` le montre. Un scanner n'est pas une vérité : un résultat se lit, se recoupe, et se décide.

La vraie correction est de monter Flask à une version corrigée. Vous ne le ferez pas : la dépendance ancienne sert jusqu'à la fin du lab, et l'étape 06 décide ce qu'on en fait.

```acknowledge
J'ai comparé les trois résultats
```
