"""Scènes 2D (kit plan) du bit « Stages ou DAG : quand un job démarre » (courses-git/pipeline-dag).

Exemple propre au bit : le pipeline de la calculatrice, cinq jobs en trois stages, chacun avec sa durée.
install (1 min) ; test : lint (1 min), unit (4 min) ; package : docs (1 min, besoin de lint), image (2 min, besoin d'install).
Avec les stages : 7 min. Avec needs : 5 min.

Dessin, une sorte = un dessin :
- un stage = un calque `n` ; un job qui attend = `n` ; qui tourne = `y` ; fini = `g` ; annulé = `r` ;
- les liens pleins = un besoin déclaré (`needs`).
Kit plan : x vers la droite, y vers le bas, unités de 28 px ; un enfant (in) est relatif au centre du parent.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools" / "scenes"))
from paths import outputs
from plan import ent
from scene_kit import L, hud, scene, wait, write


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


STAGES = [("install", -11, [("install", "1 min", -3)]),
          ("test", 0, [("lint", "1 min", 1), ("unit", "4 min", 5)]),
          ("package", 11, [("docs", "1 min", 1), ("image", "2 min", -3)])]


def pipeline(p, tall=False):
    """Les trois stages et leurs jobs, ids préfixés par p ; tall : place pour un job de plus en bas."""
    es = []
    cy, h = (3, 18) if tall else (1, 14)
    for st, x, jobs in STAGES:
        es.append(ent(f"{p}-s-{st}", "layer", (x, cy), (10, h), "n", title=f"stage {st}"))
        for j, d, y in jobs:
            es.append(ent(f"{p}-{j}", "node", (0, y - cy), (8, 2.6), "n", parent=f"{p}-s-{st}", title=j, sub=d))
    return es


def ids(p):
    return [f"{p}-s-{st}" for st, _, _ in STAGES] + [f"{p}-{j}" for _, _, jobs in STAGES for j, _, _ in jobs]


def S(p, **tones):
    return [{"id": f"{p}-{k}", "tone": v[0], "sub": v[1]} for k, v in tones.items()]


# ---------- 1. Les stages
st_ents = pipeline("st")
step_st = {
    "id": "stages", "label": "Stages", "title": "Tout le stage attend",
    "body": ["Sans autre consigne, un stage ne commence que quand le précédent est fini."],
    "show": ids("st"),
    "script": [
        wait(700),
        scene(say="Minute 0 : **install** tourne seul.", set=S("st", install=("y", "en cours")), hud=[hud("temps", "0 min")]),
        wait(600),
        scene(say="Minute 1 : install fini, le stage **test** démarre : lint et unit.",
              set=S("st", install=("g", "fini"), lint=("y", "en cours"), unit=("y", "en cours")), hud=[hud("temps", "1 min")]),
        wait(600),
        scene(say="Minute 2 : lint a fini, mais **docs attend** : unit n'a pas fini son stage.",
              set=S("st", lint=("g", "fini"), docs=("n", "attend unit")), hud=[hud("temps", "2 min")]),
        wait(800),
        scene(say="Minute 5 : unit fini ; **package** démarre enfin.",
              set=S("st", unit=("g", "fini"), docs=("y", "en cours"), image=("y", "en cours")), hud=[hud("temps", "5 min")]),
        wait(600),
        scene(say="Minute 7 : le pipeline est fini.", set=S("st", docs=("g", "fini"), image=("g", "fini")),
              hud=[hud("temps", "7 min", "r")]),
        wait(3000),
    ],
}

# ---------- 2. needs
nd_ents = pipeline("nd")
step_nd = {
    "id": "needs", "label": "needs", "title": "Partir dès que ses besoins sont prêts",
    "body": ["Avec `needs`, un job attend seulement les jobs qu'il nomme."],
    "show": ids("nd"),
    "links": [L("nd-install", "nd-lint"), L("nd-install", "nd-unit"), L("nd-lint", "nd-docs"), L("nd-install", "nd-image")],
    "script": [
        wait(700),
        scene(say="Chaque flèche est un **besoin** : docs a besoin de lint, image d'install.", set=S("nd", install=("y", "en cours")),
              hud=[hud("temps", "0 min")]),
        wait(700),
        scene(say="Minute 1 : install fini ; lint, unit **et image** partent ensemble.",
              set=S("nd", install=("g", "fini"), lint=("y", "en cours"), unit=("y", "en cours"), image=("y", "en cours")), hud=[hud("temps", "1 min")]),
        wait(700),
        scene(say="Minute 2 : lint fini, **docs part** sans attendre unit.",
              set=S("nd", lint=("g", "fini"), docs=("y", "en cours")), hud=[hud("temps", "2 min")]),
        wait(700),
        scene(say="Minute 3 : docs et image ont fini.", set=S("nd", docs=("g", "fini"), image=("g", "fini")), hud=[hud("temps", "3 min")]),
        wait(600),
        scene(say="Minute 5 : unit fini, le pipeline aussi : **5 minutes au lieu de 7**.", set=S("nd", unit=("g", "fini")),
              hud=[hud("temps", "5 min", "g")]),
        wait(3000),
    ],
}

# ---------- 3. needs: []
ne_ents = pipeline("ne", tall=True) + [ent("ne-scan", "node", (0, 6.5), (8, 2.6), "n", parent="ne-s-test", title="secrets", sub="needs: []",
                                detail="Un scan qui lit seulement le dépôt : il n'a besoin d'aucun autre job.")]
step_ne = {
    "id": "needs-vide", "label": "needs: []", "title": "Partir tout de suite",
    "body": ["Une liste vide : le job n'attend personne."],
    "show": ids("ne") + ["ne-scan"],
    "links": [L("ne-install", "ne-lint"), L("ne-install", "ne-unit"), L("ne-lint", "ne-docs"), L("ne-install", "ne-image")],
    "script": [
        wait(700),
        scene(say="Le job **secrets** est rangé dans le stage test, mais déclare `needs: []`.", set=[{"id": "ne-scan", "tone": "y", "sub": "needs: []"}]),
        wait(700),
        scene(say="Minute 0 : il démarre **avec install**, dès la création du pipeline.",
              set=S("ne", install=("y", "en cours"), scan=("y", "en cours")), hud=[hud("temps", "0 min")]),
        wait(700),
        scene(say="Minute 1 : il a déjà fini.", set=S("ne", install=("g", "fini"), scan=("g", "fini")), hud=[hud("temps", "1 min")]),
        wait(3000),
    ],
}

# ---------- 4. interruptible
it_ents = [
    ent("it-p1", "layer", (0, -4.5), (31, 6.5), "n", title="pipeline du commit A"),
    ent("it-p2", "layer", (0, 4.5), (31, 6.5), "n", title="pipeline du commit B"),
]
for p, y in (("it-p1", 0), ("it-p2", 0)):
    for k, (j, sub) in enumerate((("install", ""), ("unit", "interruptible"), ("deploy", "interruptible: false"))):
        it_ents.append(ent(f"{p}-{j}", "node", (-10 + 10 * k, 0.8), (8.5, 2.4), "n", parent=p, title=j, sub=sub or None))
step_it = {
    "id": "interruptible", "label": "interruptible", "title": "Annuler un pipeline dépassé",
    "body": ["Un nouveau commit sur la même branche rend l'ancien pipeline inutile."],
    "show": ["it-p1", "it-p1-install", "it-p1-unit", "it-p1-deploy"],
    "links": [L("it-p1-install", "it-p1-unit"), L("it-p1-unit", "it-p1-deploy")],
    "script": [
        wait(700),
        scene(say="Le pipeline du commit A teste encore.", set=[{"id": "it-p1-install", "tone": "g"}, {"id": "it-p1-unit", "tone": "y"}]),
        wait(700),
        scene(say="Le commit B arrive sur la même branche : **un nouveau pipeline** démarre.",
              show=["it-p2", "it-p2-install", "it-p2-unit", "it-p2-deploy"],
              link=[L("it-p2-install", "it-p2-unit"), L("it-p2-unit", "it-p2-deploy")], set=[{"id": "it-p2-install", "tone": "y"}]),
        wait(700),
        scene(say="Les tests de A sont **interruptibles** : GitLab annule A, ses minutes ne sont plus perdues.",
              set=[{"id": "it-p1-unit", "tone": "r", "sub": "annulé"}, {"id": "it-p1", "tone": "r"}]),
        wait(800),
        scene(say="Mais si `deploy`, non interruptible, avait **déjà démarré**, A irait jusqu'au bout.",
              set=[{"id": "it-p1-deploy", "tone": "y"}]),
        wait(3000),
    ],
}

lesson = {
    "format": "bl-scenes/0.3", "id": "pipeline-dag", "title": "Stages ou DAG", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "n", "label": "attend"}, {"tone": "y", "label": "en cours"},
               {"tone": "g", "label": "fini"}, {"tone": "r", "label": "annulé, plus lent"}],
    "entities": st_ents + nd_ents + ne_ents + it_ents,
    "steps": merge_show_set([step_st, step_nd, step_ne, step_it]),
}
write(lesson, *outputs(HERE, "pipeline-dag.scene.json", "pipeline-dag"))
