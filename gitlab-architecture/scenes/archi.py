"""Scènes 2D (kit plan) du bit « Les briques d'une instance GitLab » (courses-git/gitlab-architecture).

Exemple propre au bit : une équipe qui héberge le code de sa calculatrice sur GitLab et veut savoir où tournent ses jobs.

Dessin, une sorte = un dessin :
- ce qui répond aux personnes et aux runners (interface, API) = `b` ;
- ce qui garde des données (dépôts, base, images) = `v` ; un service interne de l'instance = `n` ;
- un runner, ou ce qui exécute un job = `g` ;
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

# ---------- 1. Une instance, plusieurs services
b_ents = [
    ent("b-user", "node", (0, -11), (9, 2.4), "n", title="vous", sub="navigateur ou git"),
    ent("b-inst", "layer", (0, 1), (31, 15), "n", title="une instance GitLab"),
    ent("b-web", "node", (0, -3), (8.5, 2.8), "b", parent="b-inst", title="interface et API", sub="Puma",
        detail="Le programme principal de GitLab : il sert les **pages web** et l'**API**, l'adresse que les outils et les runners appellent."),
    ent("b-side", "node", (-10, -3), (8.5, 2.8), "n", parent="b-inst", title="tâches de fond", sub="Sidekiq",
        detail="Ce qui peut attendre passe ici : envoyer un courriel, préparer un pipeline, nettoyer de vieilles données."),
    ent("b-git", "node", (10, -3), (8.5, 2.8), "v", parent="b-inst", title="dépôts Git", sub="Gitaly",
        detail="**Gitaly** garde les dépôts et répond à toutes les opérations Git : lire un fichier, recevoir un envoi."),
    ent("b-pg", "node", (-10, 3.5), (8.5, 2.8), "v", parent="b-inst", title="données", sub="PostgreSQL",
        detail="La base de données : utilisateurs, projets, tickets, merge requests, pipelines et leurs jobs."),
    ent("b-redis", "node", (0, 3.5), (8.5, 2.8), "n", parent="b-inst", title="file et cache", sub="Redis",
        detail="Une mémoire rapide : la file des tâches de fond, les sessions, ce qu'on relit souvent."),
    ent("b-reg", "node", (10, 3.5), (8.5, 2.8), "v", parent="b-inst", title="registre d'images", sub="Registry",
        detail="Range les **images de conteneur** construites par les pipelines. Sur une instance installée, il demande un réglage en plus."),
]
step_b = {
    "id": "briques", "label": "Les briques", "title": "Une instance, plusieurs services",
    "body": ["Derrière une seule adresse, plusieurs programmes travaillent ensemble."],
    "show": ["b-user", "b-inst", "b-web"],
    "links": [L("b-user", "b-web")],
    "script": [
        wait(800),
        scene(say="Vous parlez à GitLab par l'**interface** et l'**API**, depuis un navigateur ou avec `git`.", set=[{"id": "b-web", "tone": "y"}]),
        wait(700),
        scene(say="Le code vit dans les **dépôts Git**, servis par Gitaly.", show=["b-git"], link=[L("b-web", "b-git")],
              set=[{"id": "b-web", "tone": "b"}, {"id": "b-git", "tone": "y"}]),
        wait(700),
        scene(say="Tout le reste, projets, tickets, pipelines, est dans une **base de données** ; Redis garde ce qui doit aller vite.",
              show=["b-pg", "b-redis"], link=[L("b-web", "b-pg"), L("b-web", "b-redis")],
              set=[{"id": "b-git", "tone": "v"}, {"id": "b-pg", "tone": "y"}]),
        wait(700),
        scene(say="Ce qui peut attendre part en **tâche de fond** ; les images construites vont au **registre**.",
              show=["b-side", "b-reg"], link=[L("b-side", "b-redis"), L("b-web", "b-reg")],
              set=[{"id": "b-pg", "tone": "v"}, {"id": "b-side", "tone": "y"}, {"id": "b-reg", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 2. Le runner interroge GitLab
a_ents = [
    ent("a-gl", "node", (-10, -1), (9, 3), "b", title="GitLab", sub="interface et API"),
    ent("a-wait", "node", (-10, 4), (9, 2.6), "n", title="job en attente", sub="dans GitLab",
        detail="Le pipeline a créé le job ; il reste en attente tant qu'aucun runner ne le prend."),
    ent("a-net", "layer", (8, 1), (14, 13), "n", title="votre réseau"),
    ent("a-run", "node", (0, -2.2), (9, 2.6), "g", parent="a-net", title="runner",
        detail="Un programme installé sur une machine. Toutes les 3 secondes par défaut, il demande du travail à GitLab."),
    ent("a-job", "node", (0, 3.4), (9, 2.6), "g", parent="a-net", title="le job", sub="exécuté ici",
        detail="Le job tourne sur la machine du runner, ou dans un conteneur qu'il crée pour lui."),
]
step_a = {
    "id": "polling", "label": "Le runner", "title": "Le runner demande, GitLab répond",
    "body": ["GitLab n'appelle jamais le runner : c'est le runner qui vient chercher le travail."],
    "show": ["a-gl", "a-net", "a-run"],
    "links": [L("a-run", "a-gl")],
    "script": [
        wait(800),
        send(["a-run", "a-gl"], label="un job ?", reply="rien", explain=[
            "Le runner **demande** du travail à GitLab, à intervalle régulier.",
            "Pas de job en attente : il redemandera un peu plus tard."]),
        scene(say="Quelqu'un envoie du code : un pipeline démarre, son job **attend** un runner.", show=["a-wait"],
              link=[L("a-gl", "a-wait")], set=[{"id": "a-gl", "tone": "y"}, {"id": "a-wait", "tone": "y"}]),
        wait(600),
        send(["a-run", "a-gl"], label="un job ?", reply="le job", explain=[
            "Le runner redemande.",
            "Cette fois, GitLab lui **confie** le job : le code à récupérer, les commandes à lancer."]),
        scene(say="Le runner **exécute** le job chez lui.", show=["a-job"], link=[L("a-run", "a-job")],
              set=[{"id": "a-gl", "tone": "b"}, {"id": "a-wait", "tone": "n", "sub": "confié au runner"}, {"id": "a-job", "tone": "y"}]),
        wait(600),
        send(["a-run", "a-gl"], label="trace, résultat", tone="g", explain=["Il renvoie la **trace** du job et son résultat, visibles dans GitLab."]),
        scene(say="Le runner ne fait qu'**appeler** GitLab : il peut vivre dans un réseau privé, sans rien ouvrir vers l'extérieur.",
              set=[{"id": "a-job", "tone": "g"}, {"id": "a-net", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 3. Où tournent les runners
# Trois planches côte à côte : gitlab.com et ses runners, votre runner pour gitlab.com, puis GitLab CE installé
# chez vous avec vos runners (retour de Boris du 2026-12-07 : montrer aussi le cas tout chez vous).
h_ents = [
    ent("h-com", "layer", (-11, 0), (10.5, 13), "n", title="chez GitLab", sub="gitlab.com"),
    ent("h-gl", "node", (0, -2.4), (9, 2.6), "b", parent="h-com", title="gitlab.com", sub="l'instance"),
    ent("h-run", "node", (0, 3.2), (9, 2.6), "g", parent="h-com", title="runner hébergé", sub="saas-linux-small-amd64",
        detail="Les **runners hébergés** de gitlab.com : rien à installer, mais des minutes de calcul comptées par mois."),
    ent("h-you", "layer", (0, 0), (10.5, 13), "n", title="chez vous", sub="votre machine"),
    ent("h-mine", "node", (0, 0.4), (9, 2.6), "g", parent="h-you", title="runner à vous", sub="tag « local »",
        detail="Un runner que vous installez : il exécute les jobs sur **votre** machine, avec votre réseau et vos outils."),
    ent("h-self", "layer", (11, 0), (10.5, 13), "n", title="tout chez vous", sub="vos serveurs"),
    ent("h-ce", "node", (0, -2.4), (9, 2.6), "b", parent="h-self", title="votre instance", sub="GitLab CE",
        detail="**GitLab CE**, la version libre (ou **EE**, commerciale), installée sur vos serveurs : à vous de l'entretenir."),
    ent("h-ce-run", "node", (0, 3.2), (9, 2.6), "g", parent="h-self", title="vos runners", sub="sur vos machines",
        detail="Les runners hébergés ne servent que gitlab.com : une instance installée chez vous n'a que les runners que vous lui donnez."),
]
step_h = {
    "id": "hebergement", "label": "Où ça tourne", "title": "Les runners de GitLab, ou les vôtres",
    "body": ["Sur gitlab.com, les jobs vont aux runners de GitLab ou au vôtre ; une instance installée chez vous n'a que les vôtres."],
    "show": ["h-com", "h-gl", "h-run"],
    "links": [L("h-run", "h-gl")],
    "script": [
        wait(800),
        scene(say="Sur gitlab.com, des **runners hébergés** prennent les jobs : rien à installer.", set=[{"id": "h-run", "tone": "y"}]),
        wait(700),
        scene(say="Vous pouvez aussi installer **votre runner** : il appelle gitlab.com depuis chez vous.",
              show=["h-you", "h-mine"], link=[L("h-mine", "h-gl")], set=[{"id": "h-run", "tone": "g"}, {"id": "h-mine", "tone": "y"}]),
        wait(700),
        scene(say="Les **tags** orientent : `test` demande le tag « local » et part chez vous ; `lint`, sans tag, part sur un runner hébergé.",
              set=[{"id": "h-mine", "tone": "y", "sub": "prend test (tag local)"}, {"id": "h-run", "tone": "y", "sub": "prend lint (sans tag)"}]),
        wait(1500),
        scene(say="Si vous installez **GitLab CE** chez vous, les runners hébergés n'y viennent pas : ce sont **vos runners** qui prennent les jobs.",
              show=["h-self", "h-ce", "h-ce-run"], link=[L("h-ce-run", "h-ce")],
              set=[{"id": "h-mine", "tone": "g", "sub": "tag « local »"}, {"id": "h-run", "tone": "g", "sub": "saas-linux-small-amd64"},
                   {"id": "h-ce-run", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 4. La portée d'un runner
p_ents = [
    ent("p-inst", "layer", (0, 1), (31, 15), "n", title="instance"),
    ent("p-grp", "layer", (4, 1.5), (21, 11), "n", parent="p-inst", title="groupe « calcul »"),
    ent("p-a", "node", (-5, 2.5), (8, 3), "n", parent="p-grp", title="projet A"),
    ent("p-b", "node", (5, 2.5), (8, 3), "n", parent="p-grp", title="projet B"),
    ent("p-c", "node", (-11, 3), (7, 3), "n", parent="p-inst", title="projet C"),
    ent("p-ri", "node", (-11, -3), (7, 2.4), "g", parent="p-inst", title="runner d'instance",
        detail="Déclaré par l'administrateur de l'instance : il sert **tous** les projets. Sur gitlab.com, les runners hébergés en sont."),
    ent("p-rg", "node", (-5, -2.5), (8, 2.4), "g", parent="p-grp", title="runner de groupe",
        detail="Déclaré dans un groupe : il sert les projets de ce groupe et de ses sous-groupes."),
    ent("p-rp", "node", (5, -2.5), (8, 2.4), "g", parent="p-grp", title="runner de projet",
        detail="Déclaré dans un projet : il ne sert que lui, sauf si on l'active ailleurs."),
]
step_p = {
    "id": "portee", "label": "Portée", "title": "Instance, groupe, projet",
    "body": ["L'endroit où l'on déclare un runner décide des projets qu'il sert."],
    "show": ["p-inst", "p-grp", "p-a", "p-b", "p-c"],
    "script": [
        wait(800),
        scene(say="Un **runner d'instance** sert tous les projets de l'instance.", show=["p-ri"],
              link=[L("p-ri", "p-c"), L("p-ri", "p-a"), L("p-ri", "p-b")],
              set=[{"id": "p-ri", "tone": "y"}, {"id": "p-a", "tone": "y"}, {"id": "p-b", "tone": "y"}, {"id": "p-c", "tone": "y"}]),
        wait(800),
        scene(say="Un **runner de groupe** sert les projets du groupe, pas le projet C.", show=["p-rg"],
              unlink=[{"from": "p-ri", "to": "p-c"}, {"from": "p-ri", "to": "p-a"}, {"from": "p-ri", "to": "p-b"}],
              link=[L("p-rg", "p-a"), L("p-rg", "p-b")],
              set=[{"id": "p-ri", "tone": "g"}, {"id": "p-c", "tone": "n"}, {"id": "p-rg", "tone": "y"}]),
        wait(800),
        scene(say="Un **runner de projet** ne sert que son projet.", show=["p-rp"],
              unlink=[{"from": "p-rg", "to": "p-a"}, {"from": "p-rg", "to": "p-b"}], link=[L("p-rp", "p-b")],
              set=[{"id": "p-rg", "tone": "g"}, {"id": "p-a", "tone": "n"}, {"id": "p-rp", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 6. Où vit l'instance, où tournent les jobs
# Trois combinaisons, une par ligne ; chaque ligne dit en toutes lettres l'instance (à gauche) et le runner
# qui vient la chercher (à droite). Pas de matrice : une case vide ou des en-têtes de colonne se lisaient mal.
ROWS = [("o-r1", "1 · tout chez GitLab", -6.4,
         ("o-1i", "gitlab.com", "instance chez GitLab",
          "L'instance tourne chez GitLab : rien à installer ni à entretenir."),
         ("o-1r", "runner hébergé", "fourni par GitLab",
          "Les **runners hébergés** de gitlab.com : rien à installer, des minutes de calcul comptées par mois.")),
        ("o-r2", "2 · code chez GitLab, jobs chez vous", 0,
         ("o-2i", "gitlab.com", "instance chez GitLab",
          "La même instance gitlab.com que dans la ligne 1."),
         ("o-2r", "votre runner", "sur votre machine",
          "Un runner que vous installez : il appelle gitlab.com et exécute les jobs chez vous, avec votre réseau et vos outils.")),
        ("o-r3", "3 · tout chez vous", 6.4,
         ("o-3i", "votre instance", "GitLab CE ou EE",
          "**GitLab CE** (libre) ou **EE** (commercial) installé sur vos serveurs : tout reste chez vous, et tout est à entretenir."),
         ("o-3r", "vos runners", "sur vos machines",
          "Les runners hébergés de GitLab ne servent que gitlab.com : une instance installée chez vous a besoin des vôtres."))]
o_ents = []
for lid, lt, y, inst, run in ROWS:
    o_ents.append(ent(lid, "layer", (0, y), (30, 5.6), "n", title=lt))
    for (cid, ct, cs, det), x, tone in ((inst, -7.5, "b"), (run, 7.5, "g")):
        o_ents.append(ent(cid, "node", (x, 0.7), (12, 2.6), tone, parent=lid, title=ct, sub=cs, detail=det))
step_o = {
    "id": "offres", "label": "Instance et runners", "title": "Trois combinaisons",
    "body": ["À gauche, où vit l'instance ; à droite, le runner qui vient y chercher les jobs."],
    "show": ["o-r1", "o-1i", "o-1r"],
    "links": [L("o-1r", "o-1i")],
    "script": [
        wait(800),
        scene(say="gitlab.com et ses **runners hébergés** : rien à installer.", set=[{"id": "o-1r", "tone": "y"}]),
        wait(900),
        scene(say="gitlab.com avec **votre runner** : le code chez GitLab, les jobs chez vous.",
              show=["o-r2", "o-2i", "o-2r"], link=[L("o-2r", "o-2i")],
              set=[{"id": "o-1r", "tone": "g"}, {"id": "o-2r", "tone": "y"}]),
        wait(900),
        scene(say="Une **instance installée chez vous**, CE ou EE, ne reçoit pas les runners hébergés : elle a les vôtres.",
              show=["o-r3", "o-3i", "o-3r"], link=[L("o-3r", "o-3i")],
              set=[{"id": "o-2r", "tone": "g"}, {"id": "o-3i", "tone": "y"}]),
        wait(900),
        scene(say="Sur gitlab.com, le runner reste à choisir ; sur votre instance, ce sont forcément les vôtres.",
              set=[{"id": "o-3i", "tone": "b"}, {"id": "o-1r", "tone": "y"}, {"id": "o-2r", "tone": "y"}, {"id": "o-3r", "tone": "y"}]),
        wait(3500),
    ],
}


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


lesson = {
    "format": "bl-scenes/0.3", "id": "gitlab-architecture", "title": "Les briques d'une instance GitLab", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "b", "label": "interface et API"}, {"tone": "v", "label": "données"},
               {"tone": "n", "label": "service interne"}, {"tone": "g", "label": "runner et job"}],
    "entities": b_ents + a_ents + h_ents + p_ents + o_ents,
    "steps": merge_show_set([step_b, step_a, step_h, step_p, step_o]),
}
write(lesson, *outputs(HERE, "gitlab-architecture.scene.json", "gitlab-architecture"))
