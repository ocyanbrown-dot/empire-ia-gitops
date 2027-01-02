"""Le canari du veilleur d'unités n'écrit pas dans un dossier surveillé par Falco (#152, #1035).

Le 01/01, son unité jetable allait dans ~/.config/systemd/user toutes les 10 min : la règle Falco « Ecriture dans un
dossier stable de godadmin » mettait falco-alerte-vps au rouge à chaque passage, et cachait les vraies alertes.
"""
import os
import re

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_canari_du_veilleur_hors_des_chemins_de_falco():
    job = lire("nomad/jobs/veilleur-unites.nomad.hcl")
    dossier = re.search(r'^\s*UD="([^"]+)"', job, re.M).group(1)
    dossier = dossier.replace("$XDG_RUNTIME_DIR", "/run/user/1000").replace("$HOME", "/home/godadmin")
    assert "$" not in dossier
    falco = yaml.safe_load(lire("roles/falco/defaults/main.yml"))
    surveilles = falco["falco_chemins_systeme"] + falco["falco_chemins_utilisateur"]
    assert [c for c in surveilles if (dossier + "/").startswith(c)] == []
    # Dossier que systemd --user lit vraiment (systemd.unit(5), « Runtime units »), sinon le canari ne démarre pas.
    assert dossier == "/run/user/1000/systemd/user"
