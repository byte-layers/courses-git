"""Scènes 2D (kit plan) du bit « Un environnement par branche » (courses-git/review-apps).

Exemple propre au bit : l'équipe de la calculatrice ajoute une touche « % » dans une branche feat-pourcent.

Dessin, une sorte = un dessin :
- une branche, une merge request = `v` ; un pipeline, un job = `b` ;
- un environnement qui tourne = `g` ; arrêté = `n` ; un coût, un problème = `r` ;
- ce qu'on veut faire remarquer passe en `y` (jaune) le temps d'un temps.
Kit plan : x vers la droite, y vers le bas, unités de 28 px ; un enfant (in) est relatif au centre du parent.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools" / "scenes"))
from paths import outputs
from plan import ent
from scene_kit import L, hud, scene, send, wait, write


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


# ---------- 1. Relire en voyant tourner
r_ents = [
    ent("r-mr", "node", (-10, 0), (10, 3.2), "v", title="merge request", sub="touche % ajoutée"),
    ent("r-rev", "node", (10, -4), (9, 2.6), "n", title="relectrice"),
    ent("r-diff", "node", (10, 1.5), (9, 2.6), "v", title="le code modifié", sub="12 lignes"),
    ent("r-app", "node", (10, 6.5), (9, 2.6), "g", title="l'application", sub="feat-pourcent",
        detail="La version de la branche, déployée et ouverte dans le navigateur."),
]
step_r = {
    "id": "relire", "label": "Relire", "title": "Relire en voyant tourner",
    "body": ["Lire un changement ne dit pas toujours ce qu'il fait à l'écran."],
    "show": ["r-mr", "r-rev"],
    "links": [L("r-rev", "r-mr")],
    "script": [
        wait(700),
        scene(say="La relectrice lit le **code** de la merge request.", show=["r-diff"], link=[L("r-rev", "r-diff")], set=[{"id": "r-diff", "tone": "y"}]),
        wait(700),
        scene(say="Mais la touche % s'affiche-t-elle au bon endroit ? Le code ne le montre pas.", set=[{"id": "r-diff", "tone": "r"}]),
        wait(700),
        scene(say="Avec une **review app**, elle ouvre la version de la branche et **essaie** la touche.", show=["r-app"],
              link=[L("r-rev", "r-app")], set=[{"id": "r-diff", "tone": "v"}, {"id": "r-app", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 2. Un environnement par branche
b_ents = [
    ent("b-main", "node", (-11, -5), (9, 2.6), "v", title="main"),
    ent("b-f1", "node", (-11, 0.5), (9, 2.6), "v", title="feat-pourcent"),
    ent("b-f2", "node", (-11, 6), (9, 2.6), "v", title="fix-division"),
    ent("b-prod", "node", (9, -5), (13, 2.6), "g", title="production", sub="calculatrice.example.com"),
    ent("b-r1", "node", (9, 0.5), (13, 2.6), "g", title="review/feat-pourcent", sub="feat-pourcent.review.example.com",
        detail="Le nom vient de la branche (`$CI_COMMIT_REF_SLUG`) : un environnement par branche, créé par le pipeline."),
    ent("b-r2", "node", (9, 6), (13, 2.6), "g", title="review/fix-division", sub="fix-division.review.example.com"),
]
step_b = {
    "id": "par-branche", "label": "Par branche", "title": "Un environnement par branche",
    "body": ["Le nom de l'environnement vient de la branche, son adresse aussi."],
    "show": ["b-main", "b-f1", "b-f2", "b-prod"],
    "links": [L("b-main", "b-prod")],
    "script": [
        wait(700),
        scene(say="`main` a son environnement fixe : la **production**.", set=[{"id": "b-prod", "tone": "y"}]),
        wait(700),
        scene(say="Chaque branche obtient le sien, **nommé d'après elle**.", show=["b-r1"], link=[L("b-f1", "b-r1")],
              set=[{"id": "b-prod", "tone": "g"}, {"id": "b-r1", "tone": "y"}]),
        wait(600),
        scene(say="Une autre branche, un autre environnement, une **autre adresse**.", show=["b-r2"], link=[L("b-f2", "b-r2")],
              set=[{"id": "b-r1", "tone": "g"}, {"id": "b-r2", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 3. S'arrêter
a_ents = [
    ent("a-env", "node", (0, -4), (14, 3), "g", title="review/feat-pourcent", sub="en ligne"),
    ent("a-merge", "node", (-11, 3.5), (8.5, 2.8), "v", title="fusion", sub="ou branche supprimée"),
    ent("a-close", "node", (0, 3.5), (8.5, 2.8), "v", title="MR fermée", sub="job on_stop"),
    ent("a-time", "node", (11, 3.5), (8.5, 2.8), "n", title="délai", sub="auto_stop_in",
        detail="Passé ce délai sans nouveau déploiement, GitLab arrête l'environnement (vérifié une fois par heure)."),
]
step_a = {
    "id": "arret", "label": "S'arrêter", "title": "Trois façons de s'arrêter",
    "body": ["Un environnement de review est fait pour disparaître."],
    "show": ["a-env"],
    "script": [
        wait(700),
        scene(say="La branche est **fusionnée** ou supprimée : GitLab arrête l'environnement.", show=["a-merge"], link=[L("a-merge", "a-env")],
              set=[{"id": "a-merge", "tone": "y"}, {"id": "a-env", "tone": "n", "sub": "arrêté"}]),
        wait(800),
        scene(say="Le job `on_stop` démonte l'application, à la fusion comme à la **fermeture** de la merge request.", show=["a-close"], link=[L("a-close", "a-env")],
              set=[{"id": "a-merge", "tone": "v"}, {"id": "a-close", "tone": "y"}]),
        wait(800),
        scene(say="Personne n'y touche plus : passé le **délai** `auto_stop_in`, il s'arrête aussi.", show=["a-time"], link=[L("a-time", "a-env")],
              set=[{"id": "a-close", "tone": "v"}, {"id": "a-time", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 4. Les oubliés
o_ents = [ent(f"o-{k}", "node", (-10.4 + 5.2 * (k % 5), -3 + 5 * (k // 5)), (4.8, 2.6), "g", title=f"review/{n}")
          for k, n in enumerate(["menu", "pourcent", "theme", "logo", "racine", "export", "aide", "tva", "copie", "zoom"])]
step_o = {
    "id": "oublis", "label": "Oubliés", "title": "Le coût des environnements oubliés",
    "body": ["Un environnement qui tourne consomme, même si plus personne ne le regarde."],
    "show": ["o-0", "o-1"],
    "script": [
        wait(700),
        scene(say="Deux branches, deux environnements.", hud=[hud("environnements", "2")]),
        wait(600),
        scene(say="Des semaines plus tard, les branches sont oubliées, leurs environnements **tournent encore**.",
              show=[f"o-{k}" for k in range(2, 10)], hud=[hud("environnements", "10", "r")]),
        wait(800),
        scene(say="Chacun occupe une machine, de la mémoire, parfois une base : la facture monte.",
              set=[{"id": f"o-{k}", "tone": "r"} for k in range(10)]),
        wait(800),
        scene(say="Avec un **arrêt automatique**, il ne reste que les branches actives.",
              hide=[f"o-{k}" for k in range(2, 10)], set=[{"id": "o-0", "tone": "g"}, {"id": "o-1", "tone": "g"}],
              hud=[hud("environnements", "2", "g")]),
        wait(3000),
    ],
}

# ---------- 5. Un déploiement à la fois
u_ents = [
    ent("u-p1", "node", (-11, -4), (9, 2.6), "b", title="déploiement 1", sub="commit A"),
    ent("u-p2", "node", (-11, 3), (9, 2.6), "b", title="déploiement 2", sub="commit B"),
    ent("u-env", "node", (10, -0.5), (12, 3), "g", title="review/feat-pourcent", sub="resource_group"),
]
step_u = {
    "id": "un-a-la-fois", "label": "Un à la fois", "title": "Un déploiement à la fois",
    "body": ["Deux déploiements simultanés vers le même environnement le laissent dans un état mélangé."],
    "show": ["u-p1", "u-p2", "u-env"],
    "links": [L("u-p1", "u-env"), L("u-p2", "u-env", dashed=True)],
    "script": [
        wait(700),
        scene(say="Deux commits coup sur coup : **deux** déploiements vers le même environnement.", set=[{"id": "u-p1", "tone": "y"}, {"id": "u-p2", "tone": "y"}]),
        wait(700),
        scene(say="Avec `resource_group`, le premier déploie, le second **attend** son tour.",
              set=[{"id": "u-p2", "tone": "n", "sub": "attend la ressource"}]),
        wait(500),
        send(["u-p1", "u-env"], label="commit A", explain=["Le premier déploiement va jusqu'au bout."]),
        scene(say="Puis le second passe.",
              set=[{"id": "u-p1", "tone": "g", "sub": "fini"}, {"id": "u-p2", "tone": "y", "sub": "commit B"}]),
        send(["u-p2", "u-env"], label="commit B"),
        scene(say="L'environnement n'est jamais à moitié l'un, à moitié l'autre.",
              set=[{"id": "u-p2", "tone": "g", "sub": "fini"}]),
        wait(3000),
    ],
}

# ---------- 6. Une vraie infrastructure à la demande
d_ents = [
    ent("d-mr", "node", (-12, -4.5), (7.5, 2.6), "v", title="merge request"),
    ent("d-tf", "node", (-3, -4.5), (8, 2.6), "b", title="Terraform", sub="crée la machine"),
    ent("d-an", "node", (6.5, -4.5), (8, 2.6), "b", title="Ansible", sub="configure"),
    ent("d-vm", "node", (6.5, 3), (11, 3), "g", title="machine de review", sub="l'application tourne",
        detail="Une vraie machine, créée pour la merge request, configurée, puis détruite quand on n'en a plus besoin."),
]
step_d = {
    "id": "a-la-demande", "label": "À la demande", "title": "Une vraie infrastructure, à la demande",
    "body": ["La review app peut aussi être une vraie machine, créée puis détruite par le pipeline."],
    "show": ["d-mr", "d-tf"],
    "links": [L("d-mr", "d-tf")],
    "script": [
        wait(700),
        scene(say="La merge request lance **Terraform**, qui crée une machine.", show=["d-vm"], link=[L("d-tf", "d-vm")],
              set=[{"id": "d-tf", "tone": "y"}, {"id": "d-vm", "tone": "n", "sub": "créée, vide"}]),
        wait(800),
        scene(say="**Ansible** la configure et y installe l'application.", show=["d-an"], link=[L("d-tf", "d-an"), L("d-an", "d-vm")],
              set=[{"id": "d-tf", "tone": "b"}, {"id": "d-an", "tone": "y"}, {"id": "d-vm", "tone": "g", "sub": "l'application tourne"}]),
        wait(800),
        scene(say="À la fusion, le job d'arrêt demande à Terraform de **détruire** la machine.",
              set=[{"id": "d-an", "tone": "b"}, {"id": "d-tf", "tone": "y"}, {"id": "d-vm", "tone": "n", "sub": "détruite"}]),
        wait(3000),
    ],
}

lesson = {
    "format": "bl-scenes/0.3", "id": "review-apps", "title": "Un environnement par branche", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "v", "label": "branche, MR"}, {"tone": "b", "label": "pipeline, outil"},
               {"tone": "g", "label": "environnement"}, {"tone": "r", "label": "coût, problème"}],
    "entities": r_ents + b_ents + a_ents + o_ents + u_ents + d_ents,
    "steps": merge_show_set([step_r, step_b, step_a, step_o, step_u, step_d]),
}
write(lesson, *outputs(HERE, "review-apps.scene.json", "review-apps"))
