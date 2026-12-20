---
title: "05 - Aller plus loin : une vraie review app sur votre runner"
description: "Prêter le Docker de son poste à son runner, déployer le vrai serveur de la calculatrice dans un conteneur pour une merge request, l'arrêter, puis ranger."
---

Jusqu'ici, la review app était une page servie par gitlab.io. Une vraie review app fait tourner le serveur : ici, celui de la calculatrice, dans un conteneur. Il faut une machine pour l'héberger : cette étape utilise la vôtre, à travers votre propre runner. Elle est moins expliquée : elle reprend les gestes du lab [Un runner GitLab sur son poste](https://byte-layers.com/fr/labs/gitlab-runner-local) sans les réexpliquer.

## 05.1 - Prêter le Docker du poste à un runner

Le déploiement réel passe par le conteneur `gitlab-runner` du lab sur le runner local. S'il n'existe plus, relancez-le avec la commande `docker run` de son étape 01. Ensuite, sur `calculatrice-review` : **Settings**, **CI/CD**, **Runners**, **Create project runner**, tag `local`, *Run untagged jobs* décoché. Copiez le jeton `glrt-` affiché.

Pour lancer un conteneur sur votre poste, un job a besoin du Docker de ce poste. Le runner peut le lui prêter : il monte le **socket Docker** du poste, `/var/run/docker.sock`, dans chaque conteneur de job. Enregistrez le runner avec ce volume ; la commande demande le jeton sans l'afficher :

```bash
printf 'Jeton : '; stty -echo 2>/dev/null; read -r T; stty echo 2>/dev/null; echo; docker exec gitlab-runner gitlab-runner register --non-interactive --url https://gitlab.com --token "$T" --executor docker --docker-image alpine:3.22 --docker-volumes /cache --docker-volumes /var/run/docker.sock:/var/run/docker.sock; unset T
```

| Morceau | Rôle |
|---|---|
| `printf … read -r T …` | lit le jeton au clavier sans l'afficher, dans la variable `T` |
| `docker exec gitlab-runner gitlab-runner register --non-interactive` | enregistre le runner dans le conteneur, sans questions |
| `--docker-volumes /cache` | le volume de cache des jobs, comme par défaut |
| `--docker-volumes /var/run/docker.sock:/var/run/docker.sock` | le socket Docker du poste, monté au même chemin dans chaque job |
| `unset T` | efface le jeton de la mémoire du terminal |

> ⚖️ Un job qui a le socket Docker de l'hôte peut lancer n'importe quel conteneur sur cet hôte, y compris un conteneur qui monte tout son disque : il en est l'administrateur. C'est acceptable sur votre poste, pour vos propres projets. Sur un runner partagé entre équipes, on réserve ce runner à des projets de confiance, ou on déploie autrement : par SSH, ou par l'API d'un cluster. 📖 [GitLab : Use Docker socket binding](https://docs.gitlab.com/ci/docker/using_docker_build/#use-docker-socket-binding)

```verify
docker exec gitlab-runner grep -q '/var/run/docker.sock:/var/run/docker.sock' /etc/gitlab-runner/config.toml 2>/dev/null || { echo "La configuration du runner ne monte pas le socket Docker : le conteneur gitlab-runner tourne-t-il ? Relancez la commande register ci-dessus, avec ses deux --docker-volumes."; exit 1; }
echo "Les jobs de votre runner auront le Docker de votre poste."
```

## 05.2 - Déployer le vrai serveur pour une merge request

<!-- goal: run, observe -->

🧪 **Expérience.** Pour faire tourner le vrai serveur à chaque merge request, `atelier/pipelines/05-reel.yml` garde les tests du pipeline et remplace les deux jobs de la review app :

```yaml
deploy:review:
  stage: review
  image: docker:29-cli
  tags: [local]
  needs: [unit-tests]
  interruptible: false
  script:
    - docker build -t calculatrice-review:$CI_COMMIT_REF_SLUG .
    - docker rm -f review-$CI_COMMIT_REF_SLUG
    - docker run -d --name review-$CI_COMMIT_REF_SLUG -p 3100:3000 calculatrice-review:$CI_COMMIT_REF_SLUG
  environment:
    name: review/$CI_COMMIT_REF_SLUG
    url: http://localhost:3100
    on_stop: stop:review
    auto_stop_in: 1 hour
  resource_group: review/$CI_COMMIT_REF_SLUG
```

| Élément | Rôle |
|---|---|
| `image: docker:29-cli` | une image qui contient le client `docker` ; il parle au Docker du poste par le socket |
| `tags: [local]` | le job va sur votre runner, le seul qui a ce Docker ; les tests restent sur les runners partagés |
| `docker build -t …` | construit l'image de la calculatrice avec le `Dockerfile` du kit, une image par branche |
| `docker rm -f review-…` | supprime le conteneur d'un déploiement précédent de la même branche, s'il existe ; sans conteneur, il ne fait rien |
| `docker run -d … -p 3100:3000` | démarre le serveur sur votre poste, joignable sur le port 3100 |
| `url: http://localhost:3100` | l'adresse affichée dans la merge request : elle n'a de sens que sur votre poste |

`stop:review` fait l'inverse : `docker rm -f` du conteneur, puis `docker rmi` de son image.

Ouvrez une merge request qui prend ce pipeline :

```exec
label: "Prendre le pipeline 05 et ouvrir la merge request"
---
(cd atelier/calculatrice && git switch main && git pull && git switch -c serveur-reel) && cp atelier/pipelines/05-reel.yml atelier/calculatrice/.gitlab-ci.yml && (cd atelier/calculatrice && git commit -am "Review app : le vrai serveur" && git push -u origin serveur-reel -o merge_request.create -o merge_request.target=main -o merge_request.remove_source_branch)
```

Quand `deploy:review` est vert, le bouton **View app** de la merge request ouvre `http://localhost:3100`. Interrogez le serveur :

```exec
label: "Demander une addition à la review app"
---
curl -s "localhost:3100/add?a=2&b=3"
```

Le serveur répond `{"result":5}`. Le conteneur tourne sur votre poste, à côté de celui du runner :

```exec
label: "Lister le conteneur de la review app"
---
docker ps --filter 'name=^review-' --format '{{.Names}} {{.Status}} {{.Ports}}'
```

```verify
curl -sf "localhost:3100/add?a=2&b=3" | grep -q '"result":5' || { echo "localhost:3100 ne répond pas : deploy:review est-il vert ? Son log, dans Build > Jobs, dit s'il a trouvé le Docker du poste (socket monté en 05.1) et votre runner (tag local)."; exit 1; }
echo "La review app tourne pour de vrai sur votre poste."
```

Arrêtez-la par le bouton **Stop** de **Operate**, **Environments**, comme en 03.1 : `stop:review` part sur votre runner et supprime le conteneur.

```exec
label: "Vérifier que le conteneur a disparu"
---
docker ps -a --filter 'name=^review-' --format '{{.Names}}'
```

La commande n'affiche plus rien.

```verify
[ -z "$(docker ps -aq --filter name=review-serveur-reel)" ] || { echo "Le conteneur review-serveur-reel existe encore : stop:review a-t-il tourné ? Cliquez sur Stop dans Operate > Environments, puis lisez son log."; exit 1; }
echo "L'arrêt de l'environnement a supprimé le conteneur."
```

```quiz
title: "Ce que vous avez vu"
tracksProgress: true
showNotice: false
questions:
  - prompt: "Deux merge requests déploient ce pipeline en même temps, sur deux branches. Que se passe-t-il ?"
    answers:
      - "Le second docker run échoue : le port 3100 du poste est déjà pris"
      - "Les deux tournent : chaque branche a son conteneur et son port"
      - "resource_group fait attendre la seconde"
    correct: 1
    explanation: "Chaque branche a bien son conteneur, mais le port 3100 est écrit en dur, et resource_group ne sépare que les déploiements d'une même branche. Une vraie plateforme de review apps donne à chacune son adresse : un nom d'hôte par branche, avec CI_ENVIRONMENT_SLUG, derrière un reverse proxy."
```

> ⚖️ Sur un serveur partagé, on donne à chaque review app un nom d'hôte, comme `division.review.exemple.fr`, et un reverse proxy, Traefik par exemple, route vers le bon conteneur. L'adresse se construit avec `CI_ENVIRONMENT_SLUG` dans `environment:url`. Pour une infrastructure créée à la demande, le job de déploiement appelle Terraform ou Ansible, et le job d'arrêt détruit ce qu'ils ont créé.

## 05.3 - Ranger

Fermez les merge requests `puissance` et `serveur-reel` sans les fusionner : **Close merge request** sur chacune. La fermeture arrête l'environnement de `puissance` s'il tourne encore ; celui de `serveur-reel` l'est depuis 05.2. Leurs branches restent sur GitLab : supprimez-les, puis supprimez les branches locales du lab. Chaque suppression est indépendante : une branche absente, si vous avez sauté 05.2, n'empêche pas les autres.

```exec
label: "Supprimer les branches du lab, sur GitLab puis en local"
---
(cd atelier/calculatrice && git switch main; for b in puissance serveur-reel; do git push origin --delete $b; done; for b in division puissance serveur-reel; do git branch -D $b; done)
```

| Morceau | Rôle |
|---|---|
| `git switch main;` | revient sur `main` ; le `;` enchaîne la suite même en cas d'erreur |
| `for b in puissance serveur-reel; do git push origin --delete $b; done` | supprime chaque branche sur GitLab, une par une : une branche absente affiche une erreur sans arrêter les autres |
| `for b in division puissance serveur-reel; do git branch -D $b; done` | supprime de même les branches locales, fusionnées ou non (`-D`) |

Dans **Operate**, **Environments**, onglet **Stopped**, les environnements arrêtés restent listés avec leur historique ; chacun se supprime par **Delete environment**, dans le menu de sa ligne. Les artefacts des pages expirent seuls après une semaine.

Si vous ne gardez pas le runner de ce projet : **Settings**, **CI/CD**, **Runners**, supprimez-le, puis retirez-le du conteneur avec `docker exec gitlab-runner gitlab-runner verify --delete`. Le projet `calculatrice-review` peut rester : il ne consomme rien tant qu'aucun pipeline ne tourne.

Si vous avez créé un jeton en 01.2, supprimez son fichier, puis révoquez-le sur gitlab.com : **Edit profile**, **Personal access tokens**, **Revoke** sur sa ligne.

```bash
rm -f atelier/.jeton-gitlab
```

## Récap

- Un job qui porte `environment:name` crée un **environnement** à son premier déploiement ; avec `review/$CI_COMMIT_REF_SLUG`, chaque branche a le sien.
- `environment:url` met un bouton **View app** dans la merge request et dans **Operate**, **Environments**.
- Les `rules` réservent le déploiement aux **pipelines de merge request**.
- `on_stop` relie un job d'arrêt, `action: stop`. GitLab le lance au clic sur **Stop**, à la fusion ou à la fermeture de la merge request, et après `auto_stop_in`, au passage horaire de sa tâche.
- `resource_group` met en file les déploiements qui portent le même nom ; nommé d'après la branche, il laisse les branches en parallèle.
- Une vraie review app a besoin d'une machine : ici, le Docker du poste prêté au runner par son socket, avec ce que cela donne comme droits.
