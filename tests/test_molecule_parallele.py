"""Molecule en parallèle sur main (Ocyan 19/12 02:27Z « plus vite les GitOps ça termine, le mieux c'est. Sans bâcler »,
issue #219). Mesuré 19/12 02:03Z : Molecule 339 s sur 377 s de barrières, un seul passage « complet » sur main.
Les lots de molecule/default/lots.json sont indépendants (les rôles qui se lisent l'un l'autre restent dans le même
lot) : la grosse vérification de fin de chapitre joue chaque lot sur son runner, en même temps.
Aucun changement de .github/workflows : la matrice existe déjà, seul ci/molecule_lots.sh la remplit. Rouge sur main."""
import json
import subprocess

from conftest import RACINE


def lots(*args, entree=""):
    r = subprocess.run(["bash", "ci/molecule_lots.sh", *args], cwd=RACINE, input=entree, capture_output=True,
                       text=True, check=True)
    return json.loads(r.stdout)


def test_main_rejoue_tous_les_lots_en_parallele():
    tous = json.load(open(RACINE + "/molecule/default/lots.json", encoding="utf-8"))["lots"]
    m = lots("tous")
    assert sorted(x["nom"] for x in m) == sorted(tous)
    assert all("," not in x["lots"] for x in m)


def test_fichier_commun_joue_le_seul_lot_temoin():
    # Ocyan 21/12 « je veux plus de relecture complète de rien » (issue #697) ; avant : les 7 lots.
    for f in ("requirements.yml", "ansible.cfg", ".github/workflows/barrieres.yml", "ci/molecule_lots.sh"):
        assert [x["nom"] for x in lots("fichiers", entree=f + "\n")] == ["glm"], f


def test_chaque_role_cree_le_dossier_de_ses_unites():
    """Lots rejoués chacun à part (19/12) : un rôle qui écrit une unité dans ~/.config/systemd/user crée ce dossier
    lui-même. Vu sur la PR 262 : le lot glm seul échouait (bascule_glm comptait sur un rôle d'un autre lot)."""
    import glob
    import re
    roles = [r for lot in json.load(open(RACINE + "/molecule/default/lots.json", encoding="utf-8"))["lots"].values()
             for r in lot["roles"]]
    fautifs = []
    for r in roles:
        t = "".join(open(f, encoding="utf-8").read() for f in glob.glob(RACINE + "/roles/%s/tasks/*.yml" % r))
        if re.search(r"dest: .*\.config/systemd/user/", t) and not re.search(
                r"\.config/systemd/user(/\{\{[^}]*\}\}\.d)?[\"']", t):
            fautifs.append(r)
    assert fautifs == []
