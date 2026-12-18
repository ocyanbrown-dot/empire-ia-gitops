"""Zéro maison ([F-17], Ocyan 18/12 18:54Z : « en exterminant tout ce qui est homemade puis en le remplaçant par les
modules officiels »). L'inventaire des pièces maison du VPS, de la tour et du portable est refait par Ansible lui-même
(ansible.builtin.find, ansible.windows.win_find, systemctl, crontab, tâches planifiées de Windows) et un gabarit, au lieu
du script maison amorcage/pieces_maison.py (17/12, VPS et tour seulement, jamais le portable). Le fichier écrit,
etat/pieces_maison.md, reste lisible par suivi_pieces.py (compte des TROU à chaque passage)."""
import os
import re

import pytest
import yaml

from conftest import RACINE

GABARIT = "roles/inventaire_maison/templates/pieces_maison.md.j2"
H = "/home/godadmin"

DOC = """| motif (glob) | ce que la pièce faisait | module officiel | sonde |
|---|---|---|---|
| `*.bak*` | copie | aucun : l'historique git | - |
| `alarme*` | alarmes | Gatus + ntfy | gatus |
| `*.ps1` | script Windows | stratégies Windows | - |
| `*` | (à décrire : lire la pièce) | à désigner | - |

## Retraits faits par le dépôt

| pièce retirée | machine | ce qu'elle faisait | unités | décision |
|---|---|---|---|---|
| ~/e/scripts/evolution.py | vps | auto | x | y |
"""

UNITES = """Id=alarme.service
ExecStart={ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 %(h)s/empire-ia/scripts/alarme.py ; ignore_errors=no }
ActiveState=active
UnitFileState=enabled
Triggers=

Id=vieux.service
ExecStart={ path=%(h)s/empire-ia/scripts/vieux.sh ; argv[]=%(h)s/empire-ia/scripts/vieux.sh ; ignore_errors=no }
ActiveState=inactive
UnitFileState=disabled
Triggers=

Id=rapport.timer
ExecStart=
ActiveState=active
UnitFileState=enabled
Triggers=rapport.service

Id=rapport.service
ExecStart={ path=/bin/bash ; argv[]=/bin/bash %(h)s/.config/empire/rapport.sh ; ignore_errors=no }
ActiveState=inactive
UnitFileState=static
Triggers=
""" % {"h": H}


def _releves():
    vps = {
        "windows": False, "home": H,
        "fichiers": [H + "/empire-ia/scripts/alarme.py", H + "/empire-ia/scripts/vieux.sh",
                     H + "/.config/empire/rapport.sh", H + "/empire-ia/scripts/nuit.py",
                     H + "/.hermes/scripts/gate_heartbeat.sh", H + "/.local/libexec/empire-ia/compte_modules.py",
                     H + "/empire-ia/scripts/dort.py", H + "/empire-ia/scripts/vieux.py.bak2",
                     H + "/empire-ia/services/web/node_modules/x/index.js"],
        "unites": UNITES,
        "cron": "*/5 * * * * ~/empire-ia/scripts/nuit.py\n# " + H + "/empire-ia/scripts/dort.py\n",
        "hermes": '{"jobs": [{"script": "gate_heartbeat.sh", "cmd": "~/.hermes/scripts/gate_heartbeat.sh"}]}',
    }
    portable = {
        "windows": True, "home": "C:\\Users\\ocyan",
        "fichiers": ["C:\\empire-ia\\garde.ps1", "C:\\empire-ia\\essai.py",
                     "C:\\empire-ia\\outils\\mingit\\usr\\bin\\x.sh", "C:\\empire-ia\\prefect\\.venv\\Scripts\\a.py"],
        "taches": "powershell.exe -File C:\\EMPIRE-IA\\garde.ps1\n",
    }
    return {"vps": vps, "portable": portable}


def rendre(releves=None, machines=("vps", "tour", "portable")):
    pytest.importorskip("ansible")
    from ansible.parsing.dataloader import DataLoader
    from ansible.template import Templar
    try:
        from ansible.template import trust_as_template
    except ImportError:  # ansible-core < 2.19
        def trust_as_template(x):
            return x
    variables = {"inventaire_maison_quand": "18/12 14:20", "inventaire_maison_doc": DOC,
                 "inventaire_maison_depot": ["compte_modules.py", "preuves.sh"],
                 "inventaire_maison_machines": list(machines),
                 "inventaire_maison_releves": _releves() if releves is None else releves}
    with open(os.path.join(RACINE, GABARIT), encoding="utf-8") as f:
        source = f.read()
    return Templar(loader=DataLoader(), variables=variables).template(trust_as_template(source))


def _ligne(texte, piece):
    return [l for l in texte.splitlines() if l.startswith("| %s |" % piece)]


def test_unite_active_cron_et_hermes_font_une_piece_active():
    t = rendre()
    for p in ("~/empire-ia/scripts/alarme.py", "~/.config/empire/rapport.sh", "~/empire-ia/scripts/nuit.py",
              "~/.hermes/scripts/gate_heartbeat.sh"):
        assert _ligne(t, p) and _ligne(t, p)[0].split("|")[2].strip() == "active", p


def test_unite_eteinte_ou_cron_commente_ne_lancent_rien():
    t = rendre()
    for p in ("~/empire-ia/scripts/vieux.sh", "~/empire-ia/scripts/dort.py"):
        assert _ligne(t, p)[0].split("|")[2].strip() == "fichier", p


def test_colle_du_depot_et_dossiers_officiels():
    t = rendre()
    assert _ligne(t, "~/.local/libexec/empire-ia/compte_modules.py")[0].split("|")[2].strip() == "depot"
    assert "node_modules" not in t and "mingit" not in t and ".venv" not in t


def test_portable_lu_par_les_taches_planifiees():
    t = rendre()
    assert _ligne(t, "C:\\empire-ia\\garde.ps1")[0].split("|")[2].strip() == "active"
    assert _ligne(t, "C:\\empire-ia\\essai.py")[0].split("|")[2].strip() == "fichier"
    assert "script Windows" in _ligne(t, "C:\\empire-ia\\garde.ps1")[0]


def test_machine_injoignable_dite_et_comptes_en_tete():
    t = rendre()
    assert re.search(r"^## tour : injoignable", t, re.M)
    assert "Pièces maison qui tournent encore : 5 (vps 4, portable 1)" in t
    assert "Fichiers maison que rien ne lance : 4" in t


def test_famille_lue_dans_docs_pieces_maison():
    t = rendre()
    assert "Gatus + ntfy" in _ligne(t, "~/empire-ia/scripts/alarme.py")[0]
    assert "aucun : l'historique git" in _ligne(t, "~/empire-ia/scripts/vieux.py.bak2")[0]


def test_lisible_par_suivi_pieces(charger):
    suivi = charger("roles/ansible_pull/files/suivi_pieces.py")
    p = {(m, piece): (statut, faisait) for m, piece, statut, faisait in suivi.pieces(rendre())}
    assert p[("vps", "~/empire-ia/scripts/alarme.py")] == ("active", "alarmes")
    assert p[("portable", "C:\\empire-ia\\garde.ps1")][0] == "active"
    assert not any(m == "tour" for m, _ in p)


def test_play_et_role_branches():
    with open(os.path.join(RACINE, "site.yml"), encoding="utf-8") as f:
        plays = yaml.safe_load(f)
    play = [p for p in plays if any((r.get("role") if isinstance(r, dict) else r) == "inventaire_maison"
                                    for r in p.get("roles", []))]
    assert len(play) == 1 and play[0]["hosts"] == "vps:tour:portable" and play[0].get("ignore_unreachable") is True
    # Le rôle nomme docs/PIECES_MAISON.md : chaque lot qui retire une pièce (et met à jour ce document) le rejoue.
    with open(os.path.join(RACINE, "roles/inventaire_maison/tasks/main.yml"), encoding="utf-8") as f:
        assert "docs/PIECES_MAISON.md" in f.read()
