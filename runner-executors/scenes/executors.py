"""Scènes 2D (kit plan) du bit « Où installer un runner, quel executor choisir » (courses-git/runner-executors).

Exemple propre au bit : l'équipe de la calculatrice installe son propre runner, et cherche où le mettre et avec quel executor.

Dessin, une sorte = un dessin :
- une machine, l'hôte, ce qui porte les conteneurs = `n` (calques) ;
- le runner = `g` ; un job ou un conteneur créé pour un job = `b` ;
- des outils, un fichier monté = `v` ; un avantage = `g` ; un inconvénient, un risque = `r` ;
- une situation = `n` ;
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


# ---------- 1. Deux questions
q_ents = [
    ent("q-gl", "node", (0, -7), (9, 2.4), "b", title="GitLab", sub="les jobs en attente"),
    ent("q-host", "layer", (0, 2), (30, 12), "n", title="là où vit le runner", sub="machine, VM ou conteneur"),
    ent("q-run", "node", (-8, -1), (10, 2.8), "g", parent="q-host", title="runner", sub="prend les jobs",
        detail="Le **runner** est un programme : il demande du travail à GitLab et rend les résultats."),
    ent("q-sh", "node", (-8, 3.5), (10, 2.6), "b", parent="q-host", title="job", sub="executor shell",
        detail="Avec `shell`, le job tourne au même endroit que le runner, avec les mêmes outils."),
    ent("q-dk", "node", (8, 1.2), (10, 2.6), "b", parent="q-host", title="job", sub="executor docker : un conteneur",
        detail="Avec `docker`, le runner lance un **conteneur neuf** pour le job, depuis l'image que le job demande."),
]
step_q = {
    "id": "deux-questions", "label": "Deux questions", "title": "Où vit le runner, où tourne le job",
    "body": ["Le runner vit quelque part ; son executor décide où tourne chaque job."],
    "show": ["q-gl", "q-host", "q-run"],
    "links": [L("q-run", "q-gl")],
    "script": [
        wait(800),
        scene(say="Première question : **où vit le runner**. Il demande du travail à GitLab depuis cet endroit.", set=[{"id": "q-run", "tone": "y"}]),
        wait(800),
        scene(say="Seconde question : **où tourne le job**. Avec `shell`, au même endroit que le runner.", show=["q-sh"],
              link=[L("q-run", "q-sh")], set=[{"id": "q-run", "tone": "g"}, {"id": "q-sh", "tone": "y"}]),
        wait(800),
        scene(say="Avec `docker`, dans un **conteneur neuf** que le runner lance pour lui.", show=["q-dk"],
              link=[L("q-run", "q-dk")], set=[{"id": "q-sh", "tone": "b"}, {"id": "q-dk", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 2. Machine, VM ou conteneur : la même question dans les trois colonnes
# Retour de Boris (2026-12-07) : comparer la même chose partout. Ligne 1 : le runner ; ligne 2 : les outils qu'un job
# shell utilise ; ligne 3 (conteneur seulement) : ce qui vient de l'hôte par des montages.
W = [("w-m", "une machine", -11, "service du système", "Le runner est un service de la machine.",
      "outils de la machine", "node, git, docker…", "Un job `shell` utilise les outils installés sur la machine, et peut les modifier pour les suivants."),
     ("w-v", "une VM", 0, "service de la VM", "Le runner est un service de la VM, isolée de la machine qui la porte.",
      "outils de la VM", "node, git, docker…", "Les mêmes outils que sur une machine, mais dans une VM qu'on recrée à l'identique depuis son image."),
     ("w-c", "un conteneur", 11, "image gitlab-runner", "Le runner tourne dans un conteneur, lancé depuis l'image `gitlab/gitlab-runner`.",
      "outils de l'image", "peu d'outils", "Un job `shell` ne voit que l'image du runner, pas les outils de l'hôte.")]
w_ents = []
for lid, lt, x, rs, rd, tt, ts, td in W:
    w_ents.append(ent(lid, "layer", (x, 0.5), (10, 15), "n", title=lt))
    w_ents.append(ent(lid + "-r", "node", (0, -3.6), (8, 2.6), "g", parent=lid, title="runner", sub=rs, detail=rd))
    w_ents.append(ent(lid + "-t", "node", (0, 0.4), (8, 2.6), "v", parent=lid, title=tt, sub=ts, detail=td))
w_ents.append(ent("w-c-m", "node", (0, 4.4), (8, 2.6), "v", parent="w-c", title="montés depuis l'hôte", sub="config, docker.sock",
                  detail="La configuration et le **socket Docker** de l'hôte entrent par des **montages**. Avec le socket, le runner lance les conteneurs des jobs sur l'hôte : c'est l'installation de la documentation."))
step_w = {
    "id": "lieu", "label": "Où l'installer", "title": "Machine, VM ou conteneur",
    "body": ["Dans chaque colonne, la même question : avec quels outils tourne un job `shell` ?"],
    "show": ["w-m", "w-m-r", "w-v", "w-v-r", "w-c", "w-c-r"],
    "script": [
        wait(800),
        scene(say="Sur une **machine**, un job `shell` utilise les outils de la machine, sans rien qui le sépare du reste.", show=["w-m-t"],
              link=[L("w-m-r", "w-m-t")], set=[{"id": "w-m-t", "tone": "y"}]),
        wait(800),
        scene(say="Dans une **VM**, ce sont les outils de la VM : la même chose, mais isolée et recréée à l'identique.", show=["w-v-t"],
              link=[L("w-v-r", "w-v-t")], set=[{"id": "w-m-t", "tone": "v"}, {"id": "w-v-t", "tone": "y"}]),
        wait(800),
        scene(say="Dans un **conteneur**, un job `shell` ne voit que l'image du runner.", show=["w-c-t"],
              link=[L("w-c-r", "w-c-t")], set=[{"id": "w-v-t", "tone": "v"}, {"id": "w-c-t", "tone": "y"}]),
        wait(800),
        scene(say="Le reste vient de l'hôte par des **montages** : la configuration, et le **socket Docker** pour lancer les jobs en conteneurs.",
              show=["w-c-m"], set=[{"id": "w-c-t", "tone": "v"}, {"id": "w-c-m", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 3. L'executor : deux groupes, ceux qui évoluent et ceux en maintenance
E = [("e-dk", "docker", "un conteneur par job", "Chaque job tourne dans un **conteneur isolé**, créé à partir de l'image choisie par le job."),
     ("e-k8s", "kubernetes", "un pod par job", "Chaque job devient un **pod** dans un cluster Kubernetes."),
     ("e-as", "docker-autoscaler", "des machines à la demande", "Le runner crée des machines quand les jobs s'accumulent, et lance les jobs en conteneurs dessus."),
     ("e-in", "instance", "des VM à la demande", "Le runner crée des VM ; avec `max_use_count = 1`, chaque job a la sienne, entière.")]
M = [("e-sh", "shell", "sur la machine du runner", "Les commandes tournent directement sur la machine du runner, avec ses outils. En maintenance."),
     ("e-ssh", "ssh", "sur une autre machine", "Le runner se connecte en SSH à une machine qui a Git et Bash, et y lance les commandes. En maintenance.")]
e_ents = [ent("e-run", "node", (0, -7.5), (9, 2.6), "g", title="runner", sub="config.toml : executor"),
          ent("e-act", "layer", (-5.5, 2.5), (21, 12), "n", title="évoluent"),
          ent("e-mnt", "layer", (11.5, 2.5), (10, 12), "n", title="en maintenance", sub="correctifs de sécurité")]
e_ents += [ent(i, "node", (-5 + 10 * (k % 2), -2 + 5 * (k // 2)), (9, 2.8), "b", parent="e-act", title=t, sub=su, detail=d)
           for k, (i, t, su, d) in enumerate(E)]
e_ents += [ent(i, "node", (0, -2 + 5 * k), (8, 2.8), "b", parent="e-mnt", title=t, sub=su, detail=d)
           for k, (i, t, su, d) in enumerate(M)]
SAYS = {"e-dk": "**docker** : un conteneur isolé pour chaque job, le plus courant.",
        "e-k8s": "**kubernetes** : un pod par job, dans un cluster.",
        "e-as": "**docker-autoscaler** : des machines créées quand les jobs s'accumulent.",
        "e-in": "**instance** : des VM à la demande, jusqu'à une VM entière par job.",
        "e-sh": "En **maintenance** : **shell**, directement sur la machine du runner.",
        "e-ssh": "Et **ssh**, sur une autre machine jointe en SSH."}
order = [x[0] for x in E] + [x[0] for x in M]
e_script = [wait(800)]
for k, i in enumerate(order):
    prev = [{"id": order[k - 1], "tone": "b"}] if k else []
    e_script.append(scene(say=SAYS[i], show=[i], set=prev + [{"id": i, "tone": "y"}]))
    e_script.append(wait(600))
e_script[-1] = wait(3000)
step_e = {
    "id": "executors", "label": "Executors", "title": "L'executor décide où tourne le job",
    "body": ["Le runner prend le job ; son executor choisit où les commandes s'exécutent."],
    "show": ["e-run", "e-act", "e-mnt"],
    "links": [L("e-run", "e-act"), L("e-run", "e-mnt")],
    "script": e_script,
}

# ---------- 4. Stratégies : pour et contre, une ligne par stratégie
ST = [("st-1", "runner sur une VM, executor shell",
       ("pas de Docker à installer", "les outils de la VM, tout simplement"),
       ("jobs mal isolés", "ils voient le jeton et le code des autres")),
      ("st-2", "runner sur une VM, executor docker",
       ("un conteneur par job", "chaque job choisit son image"),
       ("Docker à entretenir", "sur la VM, en plus du runner")),
      ("st-3", "runner en conteneur, executor docker",
       ("installé en une commande", "mis à jour en changeant d'image"),
       ("socket de l'hôte monté", "le runner pilote le Docker de l'hôte")),
      ("st-4", "executor kubernetes",
       ("un pod par job", "dans un cluster déjà là"),
       ("un cluster à opérer", "et ses droits à régler")),
      ("st-5", "executor docker-autoscaler",
       ("des machines à la demande", "selon le nombre de jobs"),
       ("un groupe de VM chez un cloud", "et un cache distribué à prévoir"))]
DETAILS = {
    "st-1-p": "Le runner exécute les commandes directement : les outils déjà installés suffisent.",
    "st-1-c": "La documentation GitLab juge l'executor `shell` **peu sûr** : les jobs tournent sous le même utilisateur, sans isolation, et peuvent lire le code d'autres projets.",
    "st-2-p": "Chaque job part d'un conteneur neuf, depuis l'image qu'il demande : rien ne traîne d'un job à l'autre.",
    "st-2-c": "L'executor `docker` demande Docker installé sur la machine du runner.",
    "st-3-p": "Le runner lui-même est une image : `gitlab/gitlab-runner`. Mettre à jour, c'est changer de version d'image.",
    "st-3-c": "Pour lancer les conteneurs des jobs, le runner reçoit le socket Docker de l'hôte : il a la main sur tout le Docker de l'hôte.",
    "st-4-p": "Le runner crée un **pod** par job dans le cluster.",
    "st-4-c": "Il faut un cluster, et régler ce que le runner a le droit d'y créer.",
    "st-5-p": "Le runner crée des machines quand les jobs s'accumulent, et les détruit après.",
    "st-5-c": "Il lui faut un groupe d'instances chez un cloud ; un job qui change de machine retrouve son cache seulement s'il est distribué.",
}
st_ents = []
for k, (lid, lt, pro, con) in enumerate(ST):
    y = -8 + 4.1 * k
    st_ents.append(ent(lid, "layer", (0, y), (32, 3.8), "n", title=lt))
    st_ents.append(ent(lid + "-p", "node", (-5.5, 0.4), (12.5, 2.2), "g", parent=lid, title=pro[0], sub=pro[1], detail=DETAILS[lid + "-p"]))
    st_ents.append(ent(lid + "-c", "node", (8.5, 0.4), (12.5, 2.2), "r", parent=lid, title=con[0], sub=con[1], detail=DETAILS[lid + "-c"]))
SAY = ["Sur une **VM avec shell** : simple, mais les jobs se voient entre eux.",
       "Sur une **VM avec docker** : un conteneur neuf par job, au prix de Docker à entretenir.",
       "Le **runner en conteneur** s'installe en une commande, mais tient le Docker de l'hôte par son socket.",
       "**kubernetes** : un pod par job, si l'on a déjà un cluster à opérer.",
       "**docker-autoscaler** : des machines à la demande, chez un cloud."]
st_script = [wait(800)]
for k, (lid, *_ ) in enumerate(ST):
    if k == 0:
        st_script.append(scene(say=SAY[k], set=[{"id": lid, "tone": "y"}]))
    else:
        st_script.append(scene(say=SAY[k], show=[lid, lid + "-p", lid + "-c"], set=[{"id": ST[k - 1][0], "tone": "n"}, {"id": lid, "tone": "y"}]))
    st_script.append(wait(1100))
st_script.append(scene(say="Aucune n'est la bonne partout : chacune échange de la simplicité contre de l'isolation ou de l'élasticité.",
                       set=[{"id": ST[-1][0], "tone": "n"}]))
st_script.append(wait(3000))
step_st = {
    "id": "strategies", "label": "Stratégies", "title": "Pour et contre",
    "body": ["Une ligne par stratégie : à gauche ce qu'elle donne, à droite ce qu'elle coûte."],
    "show": ["st-1", "st-1-p", "st-1-c"],
    "script": st_script,
}

# ---------- 5. Quel executor dans quelle situation
SI = [("si-1", "une équipe, un serveur, des jobs variés", "docker", "Le cas le plus courant : un conteneur neuf par job, une image par job."),
      ("si-2", "des images à construire", "docker", "Avec `docker`, puis un outil de build sans démon ou un réglage Docker du runner (bit suivant)."),
      ("si-3", "un nombre de jobs qui varie beaucoup", "docker-autoscaler", "La documentation le destine aux charges qui varient."),
      ("si-4", "un cluster Kubernetes déjà en place", "kubernetes", "La documentation le destine aux environnements cloud-native."),
      ("si-5", "un job qui a besoin de l'hôte entier", "instance", "Des VM créées à la demande ; avec `max_use_count = 1`, une VM entière par job."),
      ("si-6", "des jobs sur une machine distante", "ssh", "Le runner s'y connecte en SSH ; la machine doit avoir Git, Bash et le programme `gitlab-runner` pour les artefacts. En maintenance chez GitLab.")]
si_ents = []
for k, (sid, st, ex, d) in enumerate(SI):
    y = -8.5 + 3.4 * k
    si_ents.append(ent(sid, "node", (-6, y), (17, 2.4), "n", title=st))
    si_ents.append(ent(sid + "-e", "node", (10, y), (10, 2.4), "b", title=ex, detail=d))
si_script = [wait(800)]
for k, (sid, st, ex, d) in enumerate(SI):
    if k == 0:
        si_script.append(scene(say=f"{st[0].upper() + st[1:]} : **{ex}**.", link=[L(sid, sid + "-e")], set=[{"id": sid + "-e", "tone": "y"}]))
        si_script.append(wait(900))
        continue
    prev = [{"id": SI[k - 1][0] + "-e", "tone": "b"}] if k else []
    si_script.append(scene(say=f"{st[0].upper() + st[1:]} : **{ex}**.", show=[sid, sid + "-e"],
                           link=[L(sid, sid + "-e")], set=prev + [{"id": sid + "-e", "tone": "y"}]))
    si_script.append(wait(900))
si_script.append(scene(say="L'équipe de la calculatrice : un serveur à elle, des jobs variés, une image à construire. Ce sera **docker**, avec le runner en conteneur.",
                       set=[{"id": "si-6-e", "tone": "b"}, {"id": "si-1-e", "tone": "y"}, {"id": "si-2-e", "tone": "y"}]))
si_script.append(wait(3000))
step_si = {
    "id": "situations", "label": "Situations", "title": "Quel executor, dans quelle situation",
    "body": ["À gauche, la situation ; à droite, l'executor que la documentation y destine."],
    "show": ["si-1", "si-1-e"],
    "script": si_script,
}

lesson = {
    "format": "bl-scenes/0.3", "id": "runner-executors", "title": "Où installer un runner", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "g", "label": "runner, avantage"}, {"tone": "b", "label": "job, executor"},
               {"tone": "v", "label": "outils, montage"}, {"tone": "r", "label": "inconvénient"}],
    "entities": q_ents + w_ents + e_ents + st_ents + si_ents,
    "steps": merge_show_set([step_q, step_w, step_e, step_st, step_si]),
}
write(lesson, *outputs(HERE, "runner-executors.scene.json", "runner-executors"))
