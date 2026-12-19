"""19/12 00:52Z, lu dans etat/nomad_lecture.txt (nomad node meta read) : la tour n'a pas meta.prefect_file (le VPS et le
portable l'ont), donc la contrainte is_set du groupe linux du job prefect-worker l'écarte : 0 allocation voulue sur la
tour. Sa config Nomad est posée par le rôle nomad, joué seulement par le passage root. Les métadonnées lues par le job
sont posées sur chaque client Nomad par la fonction officielle de métadonnées dynamiques (nomad node meta apply), depuis
host_vars, dans le play « Jobs Nomad » (sans root), avant le plan des jobs."""
import yaml

from conftest import RACINE


def test_meta_dynamique_posee_avant_le_plan():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    noms = [t.get("name", "") for t in p.get("tasks") or []]
    meta = [i for i, n in enumerate(noms) if "métadonnées dynamiques" in n]
    plan = [i for i, n in enumerate(noms) if n.startswith("Plan (0 = rien")]
    assert meta and plan and meta[0] < plan[0]
    t = (p["tasks"])[meta[0]]
    texte = yaml.safe_dump(t, allow_unicode=True)
    assert "node meta apply" in texte and "prefect_file" in texte and "prefect_limite" in texte
    assert "nomad_clients" in str(t.get("loop"))
