"""Le passage TruffleHog ne lit pas les venvs de ~/empire-ia, mais lit toujours les vrais fichiers (#890, #17).

Le 01/01, 18 des 26 Go de ~/empire-ia sur le VPS étaient des venvs (vole/_venvs) : le CPU est monté à 93 % pour un plafond
de 55 %, et le passage a été évincé avant sa fin.
"""
import os
import re

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def motifs():
    with open(os.path.join(RACINE, "nomad/jobs/trufflehog.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r'destination = "local/exclusions\.txt".*?<<-EOT\n(.*?)\n\s*EOT', job, re.S).group(1)
    return [ligne.strip() for ligne in bloc.splitlines() if ligne.strip()]


def exclu(chemin):
    return any(re.search(m, chemin) for m in motifs())


def test_les_venvs_sont_ecartes():
    assert exclu("/home/godadmin/empire-ia/vole/_venvs/outil/lib/python3.12/site-packages/paquet/module.py")


def test_la_surface_de_fuite_reste_lue():
    for chemin in (
        "/etc/environment",
        "/home/godadmin/empire-ia/config/reglages.yaml",
        "/home/godadmin/empire-ia/vole/outil/.env",
        "/home/godadmin/.config/empire/reglages",
    ):
        assert not exclu(chemin), chemin
