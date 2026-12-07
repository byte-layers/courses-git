"""Scènes 2D (kit plan) du bit « Où installer un runner, quel executor choisir » (courses-git/runner-executors).

Exemple propre au bit : l'équipe de la calculatrice installe son propre runner, puis ajoute une base PostgreSQL à ses tests.

Dessin, une sorte = un dessin :
- une machine, l'hôte, ce qui porte les conteneurs = `n` (calques) ;
- le runner = `g` ; un job ou un conteneur créé pour un job = `b` ;
- un fichier ou un stockage (config, cache) = `v` ; un risque = `r` ;
- ce qu'on veut faire remarquer passe en `y` (jaune) le temps d'un temps.
Kit plan : x vers la droite, y vers le bas, unités de 28 px ; un enfant (in) est relatif au centre du parent.
Largeur visée : 33 unités au plus.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools" / "scenes"))
from paths import outputs
from plan import ent
from scene_kit import L, scene, send, wait, write


def merge_show_set(steps):
    """Une entité affichée et colorée dans le même temps : la couleur passe dans le show."""
    for st in steps:
        for a in st["script"]:
            if a.get("do") != "scene" or "show" not in a or "set" not in a:
                continue
            shown = {x if isinstance(x, str) else x["id"] for x in a["show"]}
            moved = {c["id"]: c for c in a["set"] if c["id"] in shown}
            a["show"] = [dict(moved[x], id=x) if isinstance(x, str) and x in moved else x for x in a["show"]]
            a["set"] = [c for c in a["set"] if c["id"] not in moved]
            if not a["set"]:
                del a["set"]
    return steps


# ---------- 1. Où vit le runner
W = [("w-m", "une machine", -11, "w-rm", "installé sur le système", "Le runner est un service du système : il voit tout ce qui est installé sur la machine.",
      "w-xm", "node, git, docker…", "outils de la machine", "Les jobs voient et utilisent ces outils, et peuvent les modifier."),
     ("w-v", "une VM", 0, "w-rv", "dans une machine virtuelle", "Une **VM** isole le runner du reste ; on la recrée à l'identique si elle se dégrade.",
      "w-xv", "image de VM", "recréée à l'identique", "La VM se reconstruit depuis son image : rien ne déborde sur la machine qui la porte."),
     ("w-c", "un conteneur", 11, "w-rc", "image gitlab-runner", "Le runner tourne dans un conteneur : sa configuration vient d'un dossier **monté** depuis l'hôte.",
      "w-xc", "config.toml, données", "montées depuis l'hôte", "Sans montage, la configuration disparaît avec le conteneur.")]
w_ents = []
for lid, lt, x, rid, rs, d, xid, xt, xs, xd in W:
    w_ents.append(ent(lid, "layer", (x, 0), (10, 10), "n", title=lt))
    w_ents.append(ent(rid, "node", (0, -1.2), (8, 2.8), "g", parent=lid, title="runner", sub=rs, detail=d))
    w_ents.append(ent(xid, "node", (0, 2.6), (8, 2.6), "v", parent=lid, title=xt, sub=xs, detail=xd))
step_w = {
    "id": "lieu", "label": "Où l'installer", "title": "Machine, VM ou conteneur",
    "body": ["Le même runner peut vivre à trois endroits ; chacun change ce que voient les jobs."],
    "show": ["w-m", "w-rm", "w-v", "w-rv", "w-c", "w-rc"],
    "script": [
        wait(800),
        scene(say="Sur une **machine** : le runner et ses jobs voient tous les outils installés.", show=["w-xm"],
              link=[L("w-rm", "w-xm")], set=[{"id": "w-rm", "tone": "y"}]),
        wait(700),
        scene(say="Dans une **VM** : isolé, et recréé à l'identique depuis son image.", show=["w-xv"],
              link=[L("w-xv", "w-rv")], set=[{"id": "w-rm", "tone": "g"}, {"id": "w-rv", "tone": "y"}]),
        wait(700),
        scene(say="Dans un **conteneur** : sa configuration et ses données viennent de l'hôte, par des **montages**.", show=["w-xc"],
              link=[L("w-xc", "w-rc", label="monté")], set=[{"id": "w-rv", "tone": "g"}, {"id": "w-rc", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 2. L'executor
E = [("e-sh", "shell", "sur la machine du runner", "Les commandes tournent directement sur la machine du runner, avec ses outils. En maintenance chez GitLab."),
     ("e-ssh", "ssh", "sur une autre machine", "Le runner se connecte en SSH à une autre machine et y lance les commandes. En maintenance."),
     ("e-dk", "docker", "un conteneur par job", "Chaque job tourne dans un **conteneur neuf**, créé à partir de l'image choisie par le job."),
     ("e-k8s", "kubernetes", "un pod par job", "Chaque job devient un **pod** dans un cluster Kubernetes."),
     ("e-as", "docker-autoscaler", "des VM à la demande", "Le runner crée des machines quand les jobs s'accumulent, et les détruit après.")]
e_ents = [ent("e-run", "node", (0, -6), (9, 2.8), "g", title="runner", sub="config.toml : executor")]
e_ents += [ent(i, "node", (-13.2 + 6.6 * k, 2), (6, 3), "b", title=t, sub=s, detail=d) for k, (i, t, s, d) in enumerate(E)]
step_e = {
    "id": "executors", "label": "Executors", "title": "L'executor décide où tourne le job",
    "body": ["Le runner prend le job ; son executor choisit où les commandes s'exécutent."],
    "show": ["e-run"],
    "script": [
        wait(800),
        scene(say="**shell** : directement sur la machine du runner.", show=["e-sh"], link=[L("e-run", "e-sh")], set=[{"id": "e-sh", "tone": "y"}]),
        wait(600),
        scene(say="**ssh** : sur une autre machine, par une connexion SSH.", show=["e-ssh"], link=[L("e-run", "e-ssh")],
              set=[{"id": "e-sh", "tone": "b"}, {"id": "e-ssh", "tone": "y"}]),
        wait(600),
        scene(say="**docker** : un conteneur neuf pour chaque job, le plus courant.", show=["e-dk"], link=[L("e-run", "e-dk")],
              set=[{"id": "e-ssh", "tone": "b"}, {"id": "e-dk", "tone": "y"}]),
        wait(600),
        scene(say="**kubernetes** : un pod par job, dans un cluster.", show=["e-k8s"], link=[L("e-run", "e-k8s")],
              set=[{"id": "e-dk", "tone": "b"}, {"id": "e-k8s", "tone": "y"}]),
        wait(600),
        scene(say="**docker-autoscaler** : des machines créées quand les jobs s'accumulent.", show=["e-as"], link=[L("e-run", "e-as")],
              set=[{"id": "e-k8s", "tone": "b"}, {"id": "e-as", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 3. config.toml monté
c_ents = [
    ent("c-host", "layer", (0, 0.5), (31, 13), "n", title="l'hôte"),
    ent("c-file", "node", (-9, 1), (10, 3), "v", parent="c-host", title="config.toml", sub="/srv/gitlab-runner",
        detail="Le fichier vit sur l'hôte : il survit quand on recrée le conteneur du runner."),
    ent("c-ctr", "layer", (7, 0.5), (14, 11.5), "n", parent="c-host", title="conteneur gitlab-runner"),
    ent("c-in", "node", (0, -1.3), (11, 3), "v", parent="c-ctr", title="config.toml", sub="/etc/gitlab-runner",
        detail="Le même fichier, vu de l'intérieur du conteneur grâce au montage."),
    ent("c-run", "node", (0, 3.8), (11, 2.4), "g", parent="c-ctr", title="runner"),
]
step_c = {
    "id": "config", "label": "config.toml", "title": "Un fichier monté, relu tout seul",
    "body": ["Le réglage du runner tient dans un fichier, monté depuis l'hôte."],
    "show": ["c-host", "c-file"],
    "script": [
        wait(800),
        scene(say="Le fichier `config.toml` vit **sur l'hôte**, dans un dossier qu'on monte entier.", set=[{"id": "c-file", "tone": "y"}]),
        wait(700),
        scene(say="Il est **monté** dans le conteneur du runner, à l'endroit où le runner le cherche.",
              show=["c-ctr", "c-in", "c-run"], link=[L("c-file", "c-in", label="monté"), L("c-in", "c-run")],
              set=[{"id": "c-file", "tone": "v"}, {"id": "c-in", "tone": "y"}]),
        wait(700),
        scene(say="On modifie le fichier sur l'hôte : le runner le **relit tout seul**, en quelques secondes.",
              set=[{"id": "c-file", "tone": "y", "sub": "modifié"}, {"id": "c-in", "tone": "v"}, {"id": "c-run", "tone": "y", "sub": "relu"}]),
        wait(700),
        scene(say="Il porte le **jeton** `glrt-` du runner : il reste sur l'hôte, jamais dans Git.",
              set=[{"id": "c-file", "tone": "r", "sub": "jeton glrt-"}, {"id": "c-run", "tone": "g", "sub": "prend les jobs"}]),
        wait(3000),
    ],
}

# ---------- 4. Le réseau du job
n_ents = [
    ent("n-net", "layer", (-7, 0.5), (17, 13), "n", title="réseau du job"),
    ent("n-job", "node", (0, -2.5), (11, 2.8), "b", parent="n-net", title="job test", sub="localhost = lui-même",
        detail="Dans le conteneur du job, `localhost` désigne le job lui-même, pas l'hôte ni un autre conteneur."),
    ent("n-pg", "node", (0, 3.5), (11, 2.8), "b", parent="n-net", title="service postgres", sub="nom d'hôte : postgres",
        detail="Un **service** déclaré dans le job : un conteneur à côté, joignable par son nom."),
    ent("n-cmp", "layer", (11, 0.5), (12, 13), "n", title="réseau « outils »", sub="network_mode"),
    ent("n-api", "node", (0, 1.5), (9, 2.8), "b", parent="n-cmp", title="api-fictive", sub="déjà lancée",
        detail="Un conteneur lancé à part, par exemple avec Compose. `network_mode` place les jobs sur son réseau."),
]
step_n = {
    "id": "reseau", "label": "Réseau", "title": "Qui le job peut-il joindre ?",
    "body": ["Dans un conteneur, `localhost` n'est que lui-même."],
    "show": ["n-net", "n-job"],
    "script": [
        wait(800),
        scene(say="Les tests ont besoin d'une base : on déclare un **service** `postgres`.", show=["n-pg"], link=[L("n-job", "n-pg")],
              set=[{"id": "n-pg", "tone": "y"}]),
        wait(500),
        send(["n-job", "n-pg"], label="postgres:5432", explain=["Le job joint le service par son **nom** : `postgres`, pas `localhost`."]),
        scene(say="Un conteneur lancé à part vit sur un **autre réseau** : le job ne le voit pas.", show=["n-cmp", "n-api"],
              set=[{"id": "n-pg", "tone": "b"}, {"id": "n-api", "tone": "r"}]),
        wait(800),
        scene(say="`network_mode` dans `config.toml` met les jobs **sur ce réseau** : ils le joignent par son nom.",
              link=[L("n-job", "n-api", dashed=True)], set=[{"id": "n-api", "tone": "y"}, {"id": "n-cmp", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 5. Le cache
k_ents = [
    ent("k-a", "layer", (-9, -1), (13, 10), "n", title="hôte A"),
    ent("k-ra", "node", (0, -1.5), (9, 2.4), "g", parent="k-a", title="runner A"),
    ent("k-ca", "node", (0, 2.5), (9, 2.6), "v", parent="k-a", title="cache local", sub="volume Docker",
        detail="Sans réglage, le cache d'un runner Docker reste dans un volume de **sa** machine."),
    ent("k-b", "layer", (9, -1), (13, 10), "n", title="hôte B"),
    ent("k-rb", "node", (0, -1.5), (9, 2.4), "g", parent="k-b", title="runner B"),
    ent("k-cb", "node", (0, 2.5), (9, 2.6), "v", parent="k-b", title="cache local", sub="vide"),
    ent("k-s3", "node", (0, 7.5), (13, 2.6), "v", title="cache distribué", sub="S3, GCS ou Azure",
        detail="Un stockage partagé, déclaré dans `[runners.cache]` : tous les runners y lisent et y écrivent."),
]
step_k = {
    "id": "cache", "label": "Cache", "title": "Cache local ou cache distribué",
    "body": ["Chaque runner a son cache local ; un cache distribué est partagé par tous."],
    "show": ["k-a", "k-ra", "k-ca", "k-b", "k-rb", "k-cb"],
    "links": [L("k-ra", "k-ca"), L("k-rb", "k-cb")],
    "script": [
        wait(800),
        scene(say="Un job sur le runner A remplit son **cache** : `node_modules` est gardé sur l'hôte A.", set=[{"id": "k-ca", "tone": "y", "sub": "node_modules"}]),
        wait(700),
        scene(say="Le job suivant part sur le runner B : son cache est **vide**, tout se réinstalle.", set=[{"id": "k-ca", "tone": "v"}, {"id": "k-cb", "tone": "r"}]),
        wait(700),
        scene(say="Un **cache distribué** est partagé : chaque runner y retrouve le cache des autres. Les runners hébergés de gitlab.com en ont déjà un.", show=["k-s3"],
              link=[L("k-ra", "k-s3"), L("k-rb", "k-s3")], set=[{"id": "k-cb", "tone": "v"}, {"id": "k-s3", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 6. Socket monté ou Docker in Docker
s_ents = [
    ent("s-sock", "layer", (-8.5, 0.5), (16, 14), "n", title="socket monté", sub="docker.sock"),
    ent("s-d", "node", (0, -3.5), (12, 2.4), "n", parent="s-sock", title="démon Docker de l'hôte"),
    ent("s-job", "node", (-3.2, 1), (5.4, 2.6), "b", parent="s-sock", title="job"),
    ent("s-new", "node", (3.2, 1), (5.4, 2.6), "b", parent="s-sock", title="conteneur", sub="frère du job",
        detail="Le conteneur créé par le job est lancé par le démon de l'hôte : il est **frère** du job et du runner, pas son enfant."),
    ent("s-run", "node", (0, 5), (12, 2.4), "g", parent="s-sock", title="runner et autres jobs",
        detail="Ils tournent sur le même démon : un job peut les voir, les arrêter ou les supprimer."),
    ent("s-dind", "layer", (8.5, 0.5), (16, 14), "n", title="Docker in Docker", sub="privileged"),
    ent("s-job2", "node", (0, -3.5), (12, 2.4), "b", parent="s-dind", title="job"),
    ent("s-svc", "layer", (0, 2.5), (13, 6.5), "n", parent="s-dind", title="service docker:dind"),
    ent("s-new2", "node", (0, 0.8), (8, 2.4), "b", parent="s-svc", title="conteneur", sub="enfant",
        detail="Le conteneur naît **dans** le service `docker:dind`, un démon Docker à part, qui demande le mode `privileged`."),
]
step_s = {
    "id": "socket-dind", "label": "Socket ou DinD", "title": "Lancer des conteneurs depuis un job",
    "body": ["Deux façons de donner Docker à un job, deux risques différents."],
    "show": ["s-sock", "s-d", "s-job", "s-run"],
    "links": [L("s-job", "s-d")],
    "script": [
        wait(800),
        scene(say="**Socket monté** : le job parle au démon Docker **de l'hôte**.", set=[{"id": "s-d", "tone": "y"}]),
        wait(600),
        scene(say="Ce qu'il lance est **frère** du job, à côté du runner et des autres jobs.", show=["s-new"],
              link=[L("s-d", "s-new")], set=[{"id": "s-d", "tone": "n"}, {"id": "s-new", "tone": "y"}]),
        wait(600),
        scene(say="Un job peut donc arrêter les autres conteneurs, et **atteindre l'hôte**.", set=[{"id": "s-new", "tone": "b"}, {"id": "s-run", "tone": "r"}]),
        wait(700),
        scene(say="**Docker in Docker** : un démon à part, dans un service ; les conteneurs y naissent **enfants**.",
              show=["s-dind", "s-job2", "s-svc", "s-new2"], link=[L("s-job2", "s-svc")],
              set=[{"id": "s-run", "tone": "g"}, {"id": "s-new2", "tone": "y"}]),
        wait(700),
        scene(say="Mais ce service demande le mode **privileged** : il a presque tous les droits sur l'hôte.", set=[{"id": "s-new2", "tone": "b"}, {"id": "s-dind", "tone": "r"}]),
        wait(3000),
    ],
}

lesson = {
    "format": "bl-scenes/0.3", "id": "runner-executors", "title": "Où installer un runner", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "g", "label": "runner"}, {"tone": "b", "label": "job, conteneur"},
               {"tone": "v", "label": "fichier, stockage"}, {"tone": "r", "label": "risque"}],
    "entities": w_ents + e_ents + c_ents + n_ents + k_ents + s_ents,
    "steps": merge_show_set([step_w, step_e, step_c, step_n, step_k, step_s]),
}
write(lesson, *outputs(HERE, "runner-executors.scene.json", "runner-executors"))
