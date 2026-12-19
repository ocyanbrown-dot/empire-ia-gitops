"""19/12 00:52Z, lu dans etat/nomad_lecture.txt (nomad node meta read) : la tour n'a pas meta.prefect_file (le VPS et le
portable l'ont), donc la contrainte is_set du groupe linux du job prefect-worker l'écarte. Cette meta venait de la config
du rôle nomad, joué seulement en root. Une seule source désormais : les métadonnées dynamiques officielles de Nomad
(nomad node meta apply), posées depuis host_vars par le play « Jobs Nomad » sur chaque client, portable compris ; la
config de chaque agent ne les écrit plus (deux sources pouvaient diverger, même classe que la PR 190)."""
import re

import yaml

from conftest import RACINE


def test_meta_dynamique_posee_avant_le_plan():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    noms = [t.get("name", "") for t in p.get("tasks") or []]
    meta = [i for i, n in enumerate(noms) if "métadonnées dynamiques" in n]
    plan = [i for i, n in enumerate(noms) if n.startswith("Plan (0 = rien")]
    assert meta and plan and meta[0] < plan[0]
    t = p["tasks"][meta[0]]
    texte = str(t["ansible.builtin.shell"])
    assert "node meta apply" in texte and "prefect_file" in texte and "prefect_limite" in texte
    assert "nomad_clients" in str(t.get("loop")) and "portable" in str(t.get("loop"))


def test_une_seule_source_pour_la_meta():
    for g in ("roles/nomad/templates/nomad.hcl.j2", "roles/portable_windows/templates/nomad.hcl.j2"):
        texte = re.sub(r"(?m)^\s*#.*$", "", open(RACINE + "/" + g, encoding="utf-8").read())
        assert "prefect_file" not in texte and "prefect_limite" not in texte, g
    for h in ("tour", "vps", "portable"):
        v = yaml.safe_load(open(RACINE + "/host_vars/%s.yml" % h, encoding="utf-8"))
        assert v.get("prefect_file") and v.get("prefect_limite"), h
