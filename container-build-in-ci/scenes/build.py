"""Scènes 2D (kit plan) du bit « Construire une image dans un conteneur » (courses-git/container-build-in-ci).

Exemple propre au bit : l'équipe de la calculatrice veut construire l'image de son application dans son pipeline.

Dessin, une sorte = un dessin :
- une machine (l'hôte), un conteneur = calques `n` ;
- le build, l'image en construction = `b` ; un outil de build sans privilège = `g` ;
- ce qui expose l'hôte = `r` ; une image rangée, un fichier = `v` ;
- ce qu'on veut faire remarquer passe en `y` (jaune) le temps d'un temps.
Kit plan : x vers la droite, y vers le bas, unités de 28 px ; un enfant (in) est relatif au centre du parent.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools" / "scenes"))
from paths import outputs
from plan import ent
from scene_kit import L, scene, wait, write


def merge_show_set(steps):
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


# ---------- 1. Trois couches
c_ents = [
    ent("c-host", "layer", (0, 0.5), (31, 15), "n", title="l'hôte", sub="la machine du runner",
        detail="La machine où tourne le runner. Sur un runner partagé, elle porte aussi les jobs d'autres projets."),
    ent("c-job", "layer", (0, 1.5), (24, 10.5), "n", parent="c-host", title="le conteneur du job", sub="image de l'outil de build"),
    ent("c-img", "layer", (0, 1.5), (16, 5.5), "n", parent="c-job", title="l'image en construction"),
    ent("c-run", "node", (0, 0.8), (12, 2.4), "b", parent="c-img", title="RUN npm ci",
        detail="Chaque instruction `RUN` du Dockerfile lance une commande **dans** l'image en construction : il faut créer un environnement isolé."),
]
step_c = {
    "id": "couches", "label": "Trois couches", "title": "Un build dans un conteneur",
    "body": ["Construire une image, c'est lancer des commandes isolées : dans un job, cela fait trois couches."],
    "show": ["c-host"],
    "script": [
        wait(700),
        scene(say="L'**hôte** : la machine du runner.", set=[{"id": "c-host", "tone": "y"}]),
        wait(600),
        scene(say="Le **conteneur du job**, isolé de l'hôte.", show=["c-job"], set=[{"id": "c-host", "tone": "n"}, {"id": "c-job", "tone": "y"}]),
        wait(600),
        scene(say="L'**image en construction** : chaque `RUN` y lance une commande isolée.", show=["c-img", "c-run"],
              set=[{"id": "c-job", "tone": "n"}, {"id": "c-img", "tone": "y"}]),
        wait(700),
        scene(say="Créer cet isolement demande des droits qu'un conteneur ordinaire **n'a pas**.", set=[{"id": "c-img", "tone": "n"}, {"id": "c-run", "tone": "y"}]),
        wait(700),
        scene(say="La barrière à garder **à tout prix** : celle entre le job et l'hôte.", set=[{"id": "c-run", "tone": "b"}, {"id": "c-job", "tone": "g"}]),
        wait(3000),
    ],
}

# ---------- 2. Les raccourcis qui ouvrent l'hôte
r_ents = [
    ent("r-host", "layer", (0, 0.5), (31, 15), "n", title="l'hôte"),
    ent("r-dk", "node", (0, 5), (13, 2.4), "n", parent="r-host", title="démon Docker de l'hôte"),
    ent("r-j1", "layer", (-7.5, -1.5), (13, 7), "n", parent="r-host", title="job avec socket monté"),
    ent("r-c1", "node", (0, 0.8), (10, 2.4), "b", parent="r-j1", title="docker build"),
    ent("r-j2", "layer", (7.5, -1.5), (13, 7), "n", parent="r-host", title="job Docker in Docker"),
    ent("r-c2", "node", (0, 0.8), (10, 2.4), "r", parent="r-j2", title="service docker:dind", sub="privileged",
        detail="Un démon Docker dans un service : il ne tourne qu'avec le mode `privileged`, qui lève presque toutes les protections de l'hôte."),
]
step_r = {
    "id": "raccourcis", "label": "Raccourcis", "title": "Deux raccourcis qui ouvrent l'hôte",
    "body": ["Donner Docker au job marche, mais au prix de la barrière avec l'hôte."],
    "show": ["r-host", "r-dk"],
    "script": [
        wait(700),
        scene(say="**Socket monté** : le job pilote le démon Docker **de l'hôte**.", show=["r-j1", "r-c1"], link=[L("r-c1", "r-dk")],
              set=[{"id": "r-c1", "tone": "y"}]),
        wait(700),
        scene(say="Qui pilote ce démon pilote l'hôte : la barrière est **ouverte**.", set=[{"id": "r-c1", "tone": "r"}, {"id": "r-dk", "tone": "r"}]),
        wait(700),
        scene(say="**Docker in Docker** : un démon à part, mais en mode **privileged**.", show=["r-j2", "r-c2"],
              set=[{"id": "r-c2", "tone": "y"}]),
        wait(700),
        scene(say="Le mode privileged lève presque toutes les protections : l'hôte est **exposé** aussi.", set=[{"id": "r-c2", "tone": "r"}, {"id": "r-host", "tone": "r"}]),
        wait(3000),
    ],
}

# ---------- 4. Choisir selon le runner
K = [("k-shared", "runner partagé", "gitlab.com, hébergé", -11, "k-t1", "BuildKit rootless",
      "Pas de démon permanent, pas de privilège : rien à régler sur un runner qu'on n'administre pas."),
     ("k-own", "runner à vous", "executor docker", 0, "k-t2", "Buildah",
      "Pas de privilège ; sur un runner que vous administrez, aucun réglage risqué n'est nécessaire."),
     ("k-k8s", "runner Kubernetes", "un pod par job", 11, "k-t3", "Buildah rootless",
      "Dans un cluster, Buildah tourne sans root et sans privilège, dans le pod du job.")]
k_ents = []
for lid, lt, ls, x, tid, tt, d in K:
    k_ents.append(ent(lid, "layer", (x, 0.5), (10, 11), "n", title=lt, sub=ls))
    k_ents.append(ent(tid, "node", (0, 1.5), (8, 2.8), "g", parent=lid, title=tt, sub="sans privileged", detail=d))
step_k = {
    "id": "choisir", "label": "Choisir", "title": "L'outil dépend du runner",
    "body": ["Plus de réponse universelle : on part de l'endroit où tourne le job."],
    "show": [e["id"] for e in k_ents if e["kind"] == "layer"],
    "script": [
        wait(700),
        scene(say="Sur un **runner partagé** que vous n'administrez pas : **BuildKit rootless**.", show=["k-t1"], set=[{"id": "k-t1", "tone": "y"}]),
        wait(700),
        scene(say="Sur **votre runner** Docker : **Buildah**, ou BuildKit avec un profil seccomp adapté.", show=["k-t2"],
              set=[{"id": "k-t1", "tone": "g"}, {"id": "k-t2", "tone": "y"}]),
        wait(700),
        scene(say="Sur **Kubernetes** : **Buildah rootless**, dans le pod du job.", show=["k-t3"], set=[{"id": "k-t2", "tone": "g"}, {"id": "k-t3", "tone": "y"}]),
        wait(700),
        scene(say="Aucun des trois ne demande **privileged** ni le socket de l'hôte.", set=[{"id": "k-t3", "tone": "g"}, {"id": "k-shared", "tone": "y"}, {"id": "k-own", "tone": "y"}, {"id": "k-k8s", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 5. seccomp, AppArmor, réglage du runner
s_ents = [
    ent("s-run", "layer", (0, 0.5), (31, 14), "n", title="un runner", sub="[runners.docker] security_opt"),
    ent("s-prof", "node", (0, -2.5), (16, 2.6), "v", parent="s-run", title="profil seccomp", sub="appels système permis",
        detail="**seccomp** restreint les appels système qu'un conteneur peut faire au noyau ; **AppArmor** restreint ses accès aux fichiers et aux ressources."),
    ent("s-j1", "node", (-9, 3.5), (8, 2.4), "b", parent="s-run", title="job build"),
    ent("s-j2", "node", (0, 3.5), (8, 2.4), "b", parent="s-run", title="job test"),
    ent("s-j3", "node", (9, 3.5), (8, 2.4), "b", parent="s-run", title="job lint"),
]
step_s = {
    "id": "securite", "label": "seccomp", "title": "Un réglage pour tout le runner",
    "body": ["`security_opt` s'applique à tous les jobs du runner, pas à un seul."],
    "show": ["s-run", "s-prof", "s-j1", "s-j2", "s-j3"],
    "links": [L("s-prof", "s-j1"), L("s-prof", "s-j2"), L("s-prof", "s-j3")],
    "script": [
        wait(700),
        scene(say="Le profil **seccomp** dit quels appels au noyau un conteneur peut faire.", set=[{"id": "s-prof", "tone": "y"}]),
        wait(700),
        scene(say="Le build en a besoin de quelques-uns de plus : on assouplit le profil **du runner**.", set=[{"id": "s-prof", "tone": "v"}, {"id": "s-j1", "tone": "y"}]),
        wait(700),
        scene(say="Mais **tous** les jobs de ce runner en profitent, pas seulement le build.", set=[{"id": "s-j2", "tone": "r"}, {"id": "s-j3", "tone": "r"}]),
        wait(700),
        scene(say="D'où deux règles : un profil qui ajoute **le strict nécessaire**, sur un runner **dédié** aux builds.", set=[{"id": "s-j2", "tone": "b"}, {"id": "s-j3", "tone": "b"}, {"id": "s-run", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 6. Autres voies
o_ents = [
    ent("o-vm", "node", (-11, 0), (9.5, 4), "g", title="une VM par job", sub="runners de gitlab.com",
        detail="Sur gitlab.com, chaque job tourne dans une machine virtuelle neuve, détruite juste après : un job ne peut pas atteindre les autres."),
    ent("o-rt", "node", (0, 0), (9.5, 4), "g", title="runtimes isolants", sub="Kata, gVisor, Sysbox",
        detail="Des moteurs de conteneurs qui glissent une petite VM, ou un noyau simulé, sous chaque conteneur."),
    ent("o-bp", "node", (11, 0), (9.5, 4), "g", title="Buildpacks", sub="image sans Dockerfile",
        detail="Les **Cloud Native Buildpacks** reconnaissent le langage du projet et fabriquent l'image eux-mêmes."),
    ent("o-ko", "node", (0, 6.5), (13, 2.6), "n", title="kaniko", sub="projet d'origine abandonné",
        detail="Longtemps l'outil de référence ; le projet d'origine n'est plus maintenu. Un fork communautaire existe, que GitLab ne soutient pas."),
]
step_o = {
    "id": "autres", "label": "Autres voies", "title": "Isoler autrement, ou construire autrement",
    "body": ["D'autres réponses existent, à plus grande échelle ou sans Dockerfile."],
    "show": ["o-vm"],
    "script": [
        wait(600),
        scene(say="Isoler **chaque job** dans sa VM : c'est ce que font les runners de gitlab.com.", set=[{"id": "o-vm", "tone": "y"}]),
        wait(700),
        scene(say="Glisser une **VM légère** ou un noyau simulé sous chaque conteneur.", show=["o-rt"], set=[{"id": "o-vm", "tone": "g"}, {"id": "o-rt", "tone": "y"}]),
        wait(700),
        scene(say="Ou laisser des **Buildpacks** fabriquer l'image, sans Dockerfile.", show=["o-bp"], set=[{"id": "o-rt", "tone": "g"}, {"id": "o-bp", "tone": "y"}]),
        wait(700),
        scene(say="Et **kaniko**, longtemps la référence, n'est plus maintenu par son projet d'origine.", show=["o-ko"], set=[{"id": "o-bp", "tone": "g"}]),
        wait(3000),
    ],
}

# ---------- 7. Un tag par commit
t_ents = [
    ent("t-reg", "layer", (5, 0.5), (20, 14), "n", title="registre du projet", sub="Deploy > Container registry"),
    ent("t-a", "node", (0, -2.5), (15, 2.4), "v", parent="t-reg", title="calculatrice:3f9a1c2", sub="commit du lundi"),
    ent("t-b", "node", (0, 1.5), (15, 2.4), "v", parent="t-reg", title="calculatrice:8be04d7", sub="commit du mardi"),
    ent("t-prod", "node", (-12, 0), (7, 3), "b", title="production"),
]
step_t = {
    "id": "tags", "label": "Tag par commit", "title": "Une image par commit, jamais réécrite",
    "body": ["Un tag tiré du commit désigne toujours la même image."],
    "show": ["t-reg", "t-a", "t-prod"],
    "links": [L("t-prod", "t-a", label="déploie")],
    "script": [
        wait(700),
        scene(say="Le pipeline du lundi pousse l'image **taguée par son commit**.", set=[{"id": "t-a", "tone": "y"}]),
        wait(700),
        scene(say="Le mardi, une autre image, un **autre tag** : celle du lundi ne bouge pas.", show=["t-b"],
              unlink=[{"from": "t-prod", "to": "t-a"}], link=[L("t-prod", "t-b", label="déploie")],
              set=[{"id": "t-a", "tone": "v"}, {"id": "t-b", "tone": "y"}]),
        wait(700),
        scene(say="La version du mardi a un défaut : on **redéploie le tag du lundi**, identique à l'octet près.",
              unlink=[{"from": "t-prod", "to": "t-b"}], link=[L("t-prod", "t-a")],
              set=[{"id": "t-b", "tone": "r"}, {"id": "t-a", "tone": "y"}]),
        wait(3000),
    ],
}

lesson = {
    "format": "bl-scenes/0.3", "id": "container-build-in-ci", "title": "Construire une image dans un conteneur", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "b", "label": "build, job"}, {"tone": "g", "label": "sans privilège"},
               {"tone": "r", "label": "risque, défaut"}, {"tone": "v", "label": "image, réglage"},
               {"tone": "y", "label": "en service"}],
    "entities": c_ents + r_ents + k_ents + s_ents + o_ents + t_ents,
    "steps": merge_show_set([step_c, step_r, step_k, step_s, step_o, step_t]),
}
write(lesson, *outputs(HERE, "container-build-in-ci.scene.json", "container-build-in-ci"))
