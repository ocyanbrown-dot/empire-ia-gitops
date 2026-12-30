"""Registre 584 (FOCUS point 2) : les flux du worker linux ne sont plus tués à 300 Mo.

Défaut (20/12 02:13Z) : bertopic-groupes Crashed par SIGKILL ; noyau : « Memory cgroup out of memory »,
oom_memcg=/nomad.slice/share.slice/<alloc>.prefect.scope. Les flux de type process héritent du cgroup de la tâche
raw_exec du worker, limitée à 300 Mo.
"""
import os
import re

from conftest import RACINE


def _bloc_groupe(texte, nom):
    debut = texte.index('group "%s"' % nom)
    suite = texte.find('\n  group "', debut + 1)
    return texte[debut:suite if suite != -1 else len(texte)]


def test_groupe_linux_a_un_plafond_dur_pour_ses_flux():
    job = open(os.path.join(RACINE, "nomad/jobs/prefect-worker.nomad.hcl"), encoding="utf-8").read()
    linux = _bloc_groupe(job, "linux")
    res = linux[linux.index("resources {"):]
    res = res[:res.index("}")]
    assert re.search(r"memory\s*=\s*300\b", res)  # réserve inchangée : placement du job system inchangé
    m = re.search(r"memory_max\s*=\s*(\d+)", res)
    assert m and int(m.group(1)) >= 3072


def test_groupe_vps_a_un_plafond_dur_pour_ses_flux():
    """Issue #763, 30/12 00:15Z : appels-repetes tué par le noyau à 300 Mo sur le VPS, 3,6 Go disponibles."""
    job = open(os.path.join(RACINE, "nomad/jobs/prefect-worker.nomad.hcl"), encoding="utf-8").read()
    vps = _bloc_groupe(job, "vps")
    res = vps[vps.index("resources {"):]
    res = res[:res.index("}")]
    assert re.search(r"memory\s*=\s*300\b", res)  # réserve inchangée : placement inchangé
    m = re.search(r"memory_max\s*=\s*(\d+)", res)
    assert m and int(m.group(1)) >= 1024
