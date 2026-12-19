"""19/12 08:04Z : portable_linux (Ubuntu de WSL2, issue #237) est un client Nomad du même portable que l'agent Windows,
plafond 85 % d'Ocyan (18/12 19:23Z, eau_plafonds_pct). Absent de la liste et de classe calcul, il recevait le plafond le
plus strict (30 %), donc une réservation de 70 % de sa puissance. Ce test évalue nomad_plafond_machine avec ses
host_vars, comme Ansible (variable absente = erreur)."""
import jinja2
import yaml

from conftest import RACINE


def _plafond(hote, extra=None):
    defauts = open(RACINE + "/roles/nomad/defaults/main.yml", encoding="utf-8").read()
    expr = yaml.safe_load(defauts)["nomad_plafond_machine"]
    plafonds = yaml.safe_load(open(RACINE + "/roles/eau/defaults/main.yml", encoding="utf-8"))["eau_plafonds_pct"]
    try:
        hv = yaml.safe_load(open(RACINE + "/host_vars/%s.yml" % hote, encoding="utf-8")) or {}
    except FileNotFoundError:
        hv = {}
    hv.update(extra or {})
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    ctx = dict(hv, inventory_hostname=hote, nomad_plafonds_cpu=plafonds)
    return int(env.from_string(expr).render(ctx).strip()), plafonds


def test_portable_linux_prend_le_plafond_du_portable():
    p, plafonds = _plafond("portable_linux")
    assert p == plafonds["portable"]


def test_autres_machines_inchangees():
    _, plafonds = _plafond("vps")
    assert _plafond("vps", {"nomad_classe": "leger"})[0] == plafonds["vps"]
    assert _plafond("tour", {"nomad_classe": "calcul"})[0] == plafonds["tour"]
    assert _plafond("pere1", {"nomad_classe": "portable"})[0] == plafonds["portable"]
    assert _plafond("inconnu", {"nomad_classe": "calcul"})[0] == min(plafonds.values())
