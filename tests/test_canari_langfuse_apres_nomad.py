"""Canari Langfuse une fois le compose arrêté (issue 706, alerte SondeSansMesure du 27/12).

Depuis la bascule de Langfuse en job Nomad, « docker ps » ne trouve plus de conteneur Compose : le dossier est vide, les
clés aussi, et verite retire le job canari-langfuse de prometheus.yml. L'adresse de secours visait aussi le port 3000,
qui n'est pas celui du job.
"""
import re
from pathlib import Path

import jinja2
import yaml

RACINE = Path(__file__).resolve().parents[1]


def _defauts(role):
    return yaml.safe_load((RACINE / "roles" / role / "defaults/main.yml").read_text(encoding="utf-8"))


def _tache_env():
    taches = yaml.safe_load((RACINE / "roles/langfuse_tour/tasks/decouverte.yml").read_text(encoding="utf-8"))
    return next(t for t in taches if t.get("register") == "langfuse_tour_env")


def _chemin(dossier):
    variables = {**_defauts("langfuse_tour"), "langfuse_tour_dossier": dossier}
    tache = _tache_env()
    condition = tache.get("when", "true")
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    if not env.compile_expression(str(condition))(**variables):
        return None
    return env.from_string(tache["ansible.builtin.slurp"]["src"]).render(**variables)


def test_cles_lues_meme_sans_conteneur_compose():
    assert _chemin("") == "/mnt/hdd/docker-volumes/langfuse/compose/.env"


def test_dossier_du_compose_garde_la_priorite():
    assert _chemin("/srv/langfuse") == "/srv/langfuse/.env"


def test_adresse_de_secours_sur_le_port_du_job_nomad():
    job = (RACINE / "nomad/jobs/langfuse.nomad.hcl").read_text(encoding="utf-8")
    ports = re.findall(r"^\s*static\s*=\s*(\d+)", job, re.M)
    port = _defauts("verite")["verite_langfuse_url"].rsplit(":", 1)[1]
    assert port == ports[0], f"adresse de secours sur {port}, job Nomad sur {ports[0]}"


def test_verite_decouvre_lui_meme_les_cles_absentes():
    taches = yaml.safe_load((RACINE / "roles/verite/tasks/main.yml").read_text(encoding="utf-8"))
    textes = [yaml.safe_dump(t, allow_unicode=True) for t in taches]
    decouverte = [i for i, t in enumerate(taches)
                  if (t.get("ansible.builtin.include_role") or {}).get("tasks_from") == "decouverte.yml"]
    assert decouverte, "verite joué seul écrit prometheus.yml sans le canari"
    tache = taches[decouverte[0]]
    assert tache["when"] == "langfuse_canari_cles is not defined"
    assert "verite" in tache["ansible.builtin.include_role"]["apply"]["tags"]
    premiere_pose = next(i for i, t in enumerate(textes) if "prometheus.yml" in t or "blackbox.yml" in t)
    assert decouverte[0] < premiere_pose
