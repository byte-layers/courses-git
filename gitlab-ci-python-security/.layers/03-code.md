---
title: "03 - Un motif dangereux dans le code"
description: "Écrire un job Semgrep qui analyse le code du dépôt avec les règles p/default, planter un eval sur une saisie dans ipconvert.py, voir Semgrep le trouver là où les scanners de dépendances ne disent rien, puis annuler le commit."
---

Les scanners de l'étape 02 ne lisent que les dépendances : une faille écrite dans votre propre code leur est invisible. C'est le rôle de l'analyse statique, le **SAST**, qui lit le code sans l'exécuter et cherche des motifs connus pour être dangereux. 03.1 est un **objectif** ; 03.2 est une **expérience**.

## 03.1 - Semgrep sur le dépôt

<!-- goal: configure, secure -->

**Semgrep** applique des **règles** : chacune décrit un motif de code, dans un ou plusieurs langages. Le jeu **`p/default`** est une sélection générale maintenue par l'éditeur, téléchargée à chaque lancement. `--metrics=off` coupe l'envoi de statistiques d'usage ; `--error` fait sortir la commande en erreur dès qu'une règle trouve quelque chose, sans quoi le job resterait vert.

🚧 **À écrire** : dans `.gitlab-ci.yml`, un job `semgrep` à partir de ce squelette.

```yaml
semgrep:
  stage: scan
  needs: []
  image:
    # TODO : l'image semgrep/semgrep:1.184.0, sans sa commande de démarrage
  script:
    # TODO : semgrep scan avec --config p/default, --metrics=off et --error,
    #        sur le dossier courant
  allow_failure: true
```

📖 [Semgrep : `semgrep scan`](https://semgrep.dev/docs/cli-reference) · [Semgrep dans GitLab CI](https://semgrep.dev/docs/semgrep-ci/sample-ci-configs#gitlab-cicd)

```hint
`image:` avec `name: semgrep/semgrep:1.184.0` et `entrypoint: [""]`, comme pour Trivy ; puis `- semgrep scan --config p/default --metrics=off --error .`
```

````solution
`.gitlab-ci.yml` :

```yaml
semgrep:
  stage: scan
  needs: []
  image:
    name: semgrep/semgrep:1.184.0
    entrypoint: [""]
  script:
    - semgrep scan --config p/default --metrics=off --error .
  allow_failure: true
```
````

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Analyse du code avec Semgrep" && git push
```

Le journal de `semgrep` liste les règles chargées et les fichiers lus, puis `Findings: 0` : aucune des règles chargées ne trouve de motif dans le code d'`ipconvert`, et le job est vert.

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
echo "$Y" | grep -q '^semgrep:' || { echo "Le job semgrep n'est pas dans .gitlab-ci.yml."; exit 1; }
echo "$Y" | grep -q 'semgrep scan --config p/default' || { echo "semgrep doit lancer semgrep scan --config p/default."; exit 1; }
echo "$Y" | grep -q -- '--error' || { echo "Sans --error, semgrep reste vert même quand il trouve."; exit 1; }
echo "Le code est analysé par Semgrep."
```

## 03.2 - Un eval planté

<!-- goal: observe -->

🧪 **Expérience.** Ajoutez à `ipconvert.py` une fonction qui calcule une expression saisie par l'utilisateur, avec `eval`. `eval` exécute comme du Python n'importe quel texte qu'on lui passe : la saisie `__import__('os').system('…')` lance une commande sur la machine.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && printf '\n\ndef compute(expr):\n    """Calcule une expression saisie, par exemple 2**32."""\n    return eval(expr)\n' >> ipconvert.py && tail -4 ipconvert.py && git commit -am "Ajoute un calcul d'expression" && git push
```

`printf` écrit la fonction à la fin du fichier ; `\n` est un retour à la ligne, et les quatre espaces sont l'indentation que Python exige.

Ouvrez le pipeline de la merge request. `semgrep` est orange : son journal nomme la règle, le fichier, la ligne de `eval`, et explique le risque. `pip-audit`, `trivy-fs` et `osv-scanner` rendent exactement le même résultat qu'avant : le code de votre projet ne fait pas partie de ce qu'ils lisent. Les tests, eux, passent.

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
  curl -fsS "$A/pipelines/$I/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"semgrep"' | grep -q '"status":"failed"' && F=1
done
[ "$F" = 1 ] || { echo "Aucun pipeline récent n'a de semgrep en échec : le commit avec eval est-il poussé, et son pipeline terminé ?"; exit 1; }
echo "Semgrep a trouvé l'eval."
```

Annulez ce commit : `git revert` crée un commit qui retire exactement ce que le précédent avait ajouté.

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git revert --no-edit HEAD && git push
```

⚖️ **Le modèle SAST de GitLab.** GitLab fournit un modèle prêt à inclure, `include: - template: Jobs/SAST.gitlab-ci.yml`, qui lance des analyseurs selon les langages qu'il détecte (Semgrep pour Python). Sur les offres payantes, ses résultats remontent dans le widget de sécurité de la merge request ; sur l'offre gratuite, ils restent un artefact JSON à télécharger. Ce lab écrit le job lui-même pour que vous voyiez la commande ; le modèle est le choix d'une équipe qui veut la même chose sur tous ses projets.

📖 [GitLab : SAST](https://docs.gitlab.com/user/application_security/sast/)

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
curl -fsS "$A/repository/files/ipconvert.py/raw?ref=feat%2Fsecurity" 2>/dev/null | grep -q 'eval(' && { echo "ipconvert.py contient encore eval : lancez le git revert."; exit 1; }
echo "L'eval est retiré."
```
