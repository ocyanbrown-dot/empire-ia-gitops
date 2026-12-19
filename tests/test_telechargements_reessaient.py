"""19/12 01:00Z : l'essai complet de main (Molecule) est tombé sur « The handshake operation timed out » en téléchargeant
gitleaks (molecule/default/converge.yml, get_url sans nouvel essai) ; 19:12 ET, même classe avec l'API de GitHub. Une
panne réseau d'un instant ne doit jamais rougir un essai ni un passage : tout get_url ou uri vers l'extérieur, dans les
rôles et dans les scénarios Molecule, réessaie (until + retries), sauf une lecture qui ne peut pas échouer
(failed_when: false)."""
import glob
import os

import yaml

from conftest import RACINE

MODULES = ("ansible.builtin.get_url", "get_url", "ansible.windows.win_get_url", "ansible.builtin.uri", "uri")


def _taches(ts):
    for t in ts or []:
        if not isinstance(t, dict):
            continue
        yield t
        for k in ("block", "rescue", "always", "tasks", "pre_tasks", "post_tasks"):
            yield from _taches(t.get(k))


def _fichiers():
    yield from glob.glob(os.path.join(RACINE, "roles/*/tasks/*.yml"))
    yield from glob.glob(os.path.join(RACINE, "molecule/*/*.yml"))


def test_tout_telechargement_externe_reessaie():
    fautes = []
    for f in _fichiers():
        d = yaml.safe_load(open(f, encoding="utf-8")) or []
        for t in _taches(d):
            for m in MODULES:
                if m in t and isinstance(t[m], dict) and str(t[m].get("url", "")).startswith("https://"):
                    if t.get("failed_when") is not False and not (t.get("retries") and t.get("until")):
                        fautes.append("%s : %s" % (os.path.relpath(f, RACINE), t.get("name")))
    assert not fautes, fautes
