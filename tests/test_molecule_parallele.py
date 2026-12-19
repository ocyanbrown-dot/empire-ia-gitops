"""Molecule en parallèle sur main (Ocyan 19/12 02:27Z « plus vite les GitOps ça termine, le mieux c'est. Sans bâcler »,
issue #219). Mesuré 19/12 02:03Z : Molecule 339 s sur 377 s de barrières, un seul passage « complet » sur main.
Les lots de molecule/default/lots.json sont indépendants (les rôles qui se lisent l'un l'autre restent dans le même
lot) : main rejoue TOUS les lots, chacun sur son runner, en même temps ; valide attend toujours tous les lots.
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


def test_fichier_commun_rejoue_aussi_chaque_lot_a_part():
    m = lots("fichiers", entree="requirements.yml\n")
    assert len(m) > 1 and all("," not in x["lots"] for x in m)
