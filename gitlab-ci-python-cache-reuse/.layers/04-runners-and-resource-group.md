---
title: "04 - Où tournent les jobs, un seul déploiement à la fois"
description: "Lire les leviers qui choisissent et règlent les runners (tags, concurrent, executor), ajouter un faux déploiement non interruptible dans un resource_group, voir le second attendre le premier, protéger de même le vrai job de déploiement, puis fusionner jusqu'à main."
---

Le pipeline est rapide et lisible. Reste à savoir **où** tournent ses jobs, et à empêcher que deux d'entre eux fassent en même temps ce qui ne doit se faire qu'une fois. 04.1 est un **support** ; 04.2 est une **expérience** ; 04.3 est un **objectif**, moins guidé ; 04.4 est un **objectif**.

## 04.1 - Où tournent les jobs

Quatre leviers décident où et comment un job s'exécute :

| Levier | Où il se règle | Effet |
|---|---|---|
| `tags` | dans le job | envoie le job aux runners qui portent ces tags |
| `concurrent` | dans `config.toml`, la configuration du service `gitlab-runner` | le nombre de jobs que ce service exécute en même temps, tous runners enregistrés confondus |
| l'**executor** | à l'enregistrement du runner | comment il exécute : `docker` (un conteneur par job), `shell` (directement sur la machine), `kubernetes` (un pod par job) |
| `resource_group` | dans le job | un seul job de ce groupe à la fois, dans tout le projet |

Sur gitlab.com, les runners partagés sont déjà enregistrés et réglés : `concurrent` et l'executor ne sont pas à vous, et un job sans `tags` part sur eux. Sur une instance à vous, `tags` est ce qui fait passer un pipeline d'un runner à un autre sans toucher au reste du fichier. Le bit [Les runners : qui exécute vos pipelines](https://byte-layers.com/fr/bits/gitlab-runner) détaille le rôle du runner.

📖 [GitLab : `tags`](https://docs.gitlab.com/ci/yaml/#tags) · [Runner : `concurrent`](https://docs.gitlab.com/runner/configuration/advanced-configuration/#the-global-section) · [Executors](https://docs.gitlab.com/runner/executors/)

```acknowledge
J'ai lu les quatre leviers : tags, concurrent, executor, resource_group
```

## 04.2 - Le second déploiement attend son tour

<!-- goal: configure, observe -->

🧪 **Expérience.** Deux pipelines peuvent lancer leur déploiement en même temps : deux déploiements concurrents sur le même environnement, c'est un état final imprévisible. **`resource_group`** range des jobs dans un groupe nommé, et GitLab n'en exécute qu'un à la fois : le suivant attend, au statut **waiting for resource**.

Ajoutez ce faux déploiement à `.gitlab-ci.yml`, le temps de l'expérience :

```yaml
fake-deploy:
  stage: deploy
  needs: []
  interruptible: false
  resource_group: production
  script:
    - echo "Déploiement en cours"
    - sleep 30
```

| Ligne | Pourquoi |
|---|---|
| `needs: []` | le job démarre dès le début du pipeline, pour que l'expérience soit rapide |
| `interruptible: false` | un déploiement commencé ne s'interrompt pas ; sans cette ligne, le second push annulerait le premier pipeline, puisque `default` rend tout interruptible |
| `resource_group: production` | un seul job du groupe `production` à la fois |
| `sleep 30` | le déploiement dure assez pour qu'on voie l'attente |

Publiez :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit -am "Déploiement factice sérialisé" && git push
```

Ouvrez **Build > Jobs** et attendez que ce `fake-deploy` soit **running**. Pendant ses 30 secondes, poussez un commit vide :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git commit --allow-empty -m "Second déploiement" && git push
```

Ouvrez **Build > Jobs** : le `fake-deploy` du second pipeline est **waiting for resource** tant que celui du premier tourne, puis il démarre. Sans `resource_group`, les deux auraient tourné ensemble. Le premier pipeline, lui, n'a pas été annulé par le second push : un job non interruptible y était en cours. Si vous aviez poussé avant que `fake-deploy` démarre, GitLab l'aurait annulé avec le reste du pipeline.

> ⚖️ `resource_group` garantit qu'un seul job du groupe tourne à la fois, pas l'ordre dans lequel les suivants partent : c'est le **process mode** du groupe qui le règle (`unordered` par défaut, `oldest_first`, `newest_first`). Et pour qu'un vieux pipeline ne redéploie pas une version dépassée après un plus récent, GitLab a le réglage **Prevent outdated deployment jobs**, dans **Settings > CI/CD > General pipelines**. 📖 [Process modes](https://docs.gitlab.com/ci/resource_groups/#process-modes)

📖 [GitLab : `resource_group`](https://docs.gitlab.com/ci/yaml/#resource_group) · [Resource group](https://docs.gitlab.com/ci/resource_groups/)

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
echo "$Y" | grep -q 'resource_group: production' || { echo "fake-deploy n'a pas de resource_group: production."; exit 1; }
echo "$Y" | grep -q 'interruptible: false' || { echo "fake-deploy doit être interruptible: false."; exit 1; }
IID=$(curl -fsS "$A/merge_requests?state=opened&source_branch=feat/cache" 2>/dev/null | sed -E 's/^\[\{"id":[0-9]+,"iid":([0-9]+).*/\1/')
T=""
for I in $(curl -fsS "$A/merge_requests/$IID/pipelines" 2>/dev/null | grep -o '"id":[0-9]*' | cut -d: -f2 | head -4); do
  J=$(curl -fsS "$A/pipelines/$I/jobs" 2>/dev/null | tr '{' '\n' | grep '"name":"fake-deploy"' | grep '"status":"success"')
  [ -n "$J" ] && T="$T$(echo "$J" | sed -E 's/.*"started_at":"([^"]+)".*"finished_at":"([^"]+)".*/\1 \2/')
"
done
[ "$(echo "$T" | grep -c .)" -ge 2 ] || { echo "On attend deux fake-deploy réussis, dans deux pipelines : poussez deux fois de suite, puis attendez la fin des deux."; exit 1; }
S1=$(echo "$T" | sort | sed -n 2p | cut -d' ' -f1); F0=$(echo "$T" | sort | sed -n 1p | cut -d' ' -f2)
[ "$(printf '%s\n%s\n' "$F0" "$S1" | sort | head -1)" = "$F0" ] || { echo "Les deux fake-deploy ont tourné en même temps : resource_group: production est-il dans le job ?"; exit 1; }
echo "Deux déploiements, l'un après l'autre."
```

## 04.3 - Protéger le vrai déploiement

<!-- goal: configure -->

L'expérience est faite : `fake-deploy` ralentirait chaque pipeline de 30 secondes, retirez-le. Le vrai job de déploiement du projet est `deploy:prod`. Il hérite aujourd'hui du `interruptible: true` du `default`, et rien n'empêche deux clics sur **Run** de le lancer deux fois en même temps.

**Objectif** : dans `.gitlab-ci.yml`, supprimer le job `fake-deploy`, et donner à `deploy:prod` les deux protections que vous venez de voir à l'œuvre. Publiez.

```hint
`deploy:prod` reçoit, sous `stage: deploy`, les lignes `interruptible: false` et `resource_group: production`. Puis `git commit -am "Déploiement protégé"` et `git push`.
```

````solution
`.gitlab-ci.yml`, le job `deploy:prod`, une fois le job `fake-deploy` supprimé :

```yaml
deploy:prod:
  stage: deploy
  interruptible: false
  resource_group: production
  script:
    - echo "Déploiement (factice) de $CI_COMMIT_SHORT_SHA"
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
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
echo "$Y" | grep -q '^fake-deploy:' && { echo "fake-deploy est encore dans le fichier."; exit 1; }
D=$(echo "$Y" | sed -n '/^deploy:prod:/,/^$/p')
echo "$D" | grep -q 'interruptible: false' || { echo "deploy:prod doit être interruptible: false."; exit 1; }
echo "$D" | grep -q 'resource_group: production' || { echo "deploy:prod doit être dans le resource_group production."; exit 1; }
echo "deploy:prod ne s'interrompt pas et ne se lance qu'une fois à la fois."
```

## 04.4 - Fusionner jusqu'à main

<!-- goal: observe -->

Fusionnez la merge request de `feat/cache` dans `develop`, puis ouvrez et fusionnez une merge request de `develop` vers `main`, titre `Pipeline : cache à clé et factorisation`. Sur `main`, le pipeline lance `unit-test-job`, garde son rapport dans l'onglet **Tests**, et présente `deploy:prod` en attente d'un clic.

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
curl -fsS "$A/repository/files/.gitlab%2Fci%2Ftest.yml?ref=main" >/dev/null 2>&1 || { echo "main n'a pas encore .gitlab/ci/test.yml : les deux merge requests sont-elles fusionnées ?"; exit 1; }
ID=$(curl -fsS "$A/pipelines?ref=main&per_page=1" 2>/dev/null | sed -E 's/^\[\{"id":([0-9]+).*/\1/')
curl -fsS "$A/pipelines/$ID/test_report_summary" 2>/dev/null | grep -qE '"count":[1-9]' || { echo "Le dernier pipeline de main n'a pas encore de rapport de tests : attendez sa fin."; exit 1; }
echo "main a le pipeline factorisé, avec son rapport de tests."
```

Mettez votre clone à jour :

```exec
cd ~/byte-layers/git/ci-python/ipconvert && git switch main && git pull && git switch develop && git pull
```

Si vous avez créé un token, gardez-le pour le lab suivant, qui s'en sert de la même façon. Si vous vous arrêtez là, supprimez-le : effacez le fichier, puis, dans **Edit profile > Access > Personal access tokens**, ouvrez le menu **⋮** en face de `byte-layers`, choisissez **Revoke** et confirmez.

```exec
label: "Je m'arrête là : supprimer le token"
rm -f ~/byte-layers/git/ci-python/.jeton-gitlab
```

## Récapitulatif

- **`cache:key:files`** nomme le cache d'après le contenu de `requirements.txt` : réutilisé tant que le fichier ne change pas, refait dès qu'il change ; `policy: pull` pour les jobs qui ne font que lire.
- Le cache peut manquer : un job ne doit jamais en dépendre pour être juste, seulement pour aller vite.
- L'**artefact** garde un résultat ; déclaré en rapport `junit`, il nourrit l'onglet **Tests** et la merge request, et `when: always` le garde quand les tests échouent.
- **`extends`** fait hériter d'un job caché, en profondeur ; **`!reference`** reprend une seule clé ; les ancres YAML restent dans un fichier.
- **`include`** assemble le pipeline à partir de plusieurs fichiers, d'autres projets, de modèles ou de composants versionnés.
- **`resource_group`** sérialise les jobs d'un même groupe ; un déploiement est `interruptible: false`.

Le lab [Sécuriser le pipeline Python](https://byte-layers.com/fr/labs/gitlab-ci-python-security) ajoute à ce pipeline les contrôles de sécurité.
