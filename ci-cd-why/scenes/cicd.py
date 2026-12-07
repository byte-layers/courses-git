"""Scènes 2D (kit plan) du bit « CI/CD : automatiser les tests et la livraison » (courses-git/ci-cd-why).

Exemple propre au bit : deux personnes qui modifient la même application et envoient leurs changements.

Dessin, une sorte = un dessin :
- un poste, du code ou une version = `v` ; ce que fait la machine (CI, étape du pipeline) = `b` ;
- la production = `g` ; une décision humaine = `n` ; un échec = `r` ;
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

# ---------- 1. l'intégration continue
c_ents = [
    ent("c-d1", "node", (-12, -3.5), (7.5, 2.8), "v", title="poste 1"),
    ent("c-d2", "node", (-12, 3.5), (7.5, 2.8), "v", title="poste 2"),
    ent("c-ci", "node", (0, 0), (8, 3.2), "b", title="intégration continue", sub="construire, tester",
        detail="À chaque changement envoyé, une machine **construit** l'application et lance les **tests**, toujours de la même façon."),
    ent("c-main", "node", (12, 0), (8, 3.2), "v", title="branche principale", sub="le code commun"),
]
step_c = {
    "id": "ci", "label": "Intégrer", "title": "Chaque changement, vérifié",
    "body": ["Deux personnes envoient leurs changements, souvent."],
    "show": ["c-d1", "c-d2", "c-ci", "c-main"],
    "links": [L("c-d1", "c-ci"), L("c-d2", "c-ci"), L("c-ci", "c-main")],
    "script": [
        wait(700),
        send(["c-d1", "c-ci", "c-main"], label="changement", explain=[
            "Le poste 1 envoie un **petit changement** ; la CI le construit et le teste.",
            "Les tests passent : le changement **rejoint** le code commun."]),
        send(["c-d2", "c-ci"], label="changement", explain=["Le poste 2 envoie le sien, vérifié de la même façon."]),
        scene(say="Un test **échoue** : le changement casse quelque chose.", set=[{"id": "c-ci", "tone": "r", "sub": "test en échec"}]),
        send(["c-ci", "c-d2"], label="à corriger", explain=["La personne le sait **en quelques minutes**, et corrige tant que c'est frais."]),
        scene(say="Le code commun reste **en état de marche**.", set=[{"id": "c-ci", "tone": "b", "sub": "construire, tester"},
                                                                          {"id": "c-main", "tone": "y"}]),
        wait(3000),
    ],
}

# ---------- 2. livraison ou déploiement continus
k_ents = [
    ent("k-ci", "node", (-11.7, 0), (5.4, 3), "b", title="intégration", sub="construire, tester"),
    ent("k-ver", "node", (-3.9, 0), (5.4, 3), "v", title="version prête"),
    ent("k-gate", "node", (3.9, 0), (5.4, 3), "n", title="décision", sub="un humain valide",
        detail="Quelqu'un choisit **quand** la version part en production : un bouton, une date, un accord du métier."),
    ent("k-prod", "node", (11.7, 0), (5.4, 3), "g", title="production"),
]
step_k = {
    "id": "livraison", "label": "Livrer ou déployer", "title": "Livraison continue, déploiement continu",
    "body": ["La différence tient à la dernière marche."],
    "show": ["k-ci", "k-ver", "k-gate", "k-prod"],
    "links": [L("k-ci", "k-ver"), L("k-ver", "k-gate"), L("k-gate", "k-prod")],
    "script": [
        wait(700),
        send(["k-ci", "k-ver"], label="changement", explain=["Chaque changement vérifié devient une **version prête** à déployer."]),
        scene(say="**Livraison continue** : la version attend qu'un **humain** décide.", set=[{"id": "k-gate", "tone": "y"}]),
        send(["k-ver", "k-gate", "k-prod"], label="version", explain=[
            "La version est prête ; quelqu'un valide.", "Elle part en production **quand on l'a choisi**."]),
        scene(say="**Déploiement continu** : la décision devient **automatique**.",
              set=[{"id": "k-gate", "tone": "b", "title": "automatique", "sub": "si tests réussis"}]),
        send(["k-ci", "k-ver", "k-gate", "k-prod"], label="changement", explain=[
            "Un changement vérifié…", "…passe la marche sans attendre…", "…et arrive en production en quelques minutes."]),
        wait(3000),
    ],
}

# ---------- 3. le pipeline et l'échec
PX = [-11.7, -3.9, 3.9, 11.7]
PS = [("p-build", "construire", "b"), ("p-test", "tester", "b"), ("p-qual", "contrôler", "b"), ("p-dep", "livrer", "b")]
p_ents = [ent(i, "node", (PX[k], 0), (5.4, 2.8), t, title=n) for k, (i, n, t) in enumerate(PS)]
p_ents.append(ent("p-push", "node", (-11.7, -5), (5.4, 2.4), "v", title="git push"))
p_ents[2]["detail"] = "Contrôler la **qualité** : le style du code, la couverture des tests, les failles connues."
step_p = {
    "id": "pipeline", "label": "Le pipeline", "title": "Des étapes qui s'enchaînent, ou s'arrêtent",
    "body": ["Le pipeline est écrit dans un fichier du dépôt."],
    "show": ["p-push"] + [p[0] for p in PS],
    "links": [L("p-push", "p-build")] + [L(PS[k][0], PS[k + 1][0]) for k in range(3)],
    "script": [
        wait(700),
        send(["p-push"] + [p[0] for p in PS], label="changement", explain=[
            "Un `git push` **déclenche** le pipeline.", "On **construit** l'application.",
            "On la **teste**.", "On **contrôle** sa qualité ; tout est vert, on livre."]),
        scene(say="Livraison continue : le pipeline s'arrête sur une **version prête** ; en déploiement continu, il irait jusqu'à la production.", set=[{"id": "p-dep", "tone": "v", "sub": "version prête"}]),
        wait(700),
        scene(say="Un autre changement arrive…", set=[{"id": "p-dep", "tone": "b", "sub": "en attente"}]),
        send(["p-push", "p-build", "p-test"], label="changement", explain=["Construit, puis testé…", "…et un test échoue."]),
        scene(say="Une étape **échoue** : les suivantes **ne se lancent pas**.",
              set=[{"id": "p-test", "tone": "r", "sub": "échec"}, {"id": "p-qual", "dim": True}, {"id": "p-dep", "dim": True}]),
        wait(3000),
    ],
}

lesson = {
    "format": "bl-scenes/0.3", "id": "ci-cd-why", "title": "CI/CD : automatiser les tests et la livraison", "lang": "fr", "kit": "plan",
    "legend": [{"tone": "v", "label": "code, version"}, {"tone": "b", "label": "automatique"},
               {"tone": "n", "label": "décision"}, {"tone": "g", "label": "production"}, {"tone": "r", "label": "échec"}],
    "entities": c_ents + k_ents + p_ents,
    "steps": [step_c, step_k, step_p],
}
write(lesson, *outputs(HERE, "ci-cd-why.scene.json", "ci-cd-why"))
