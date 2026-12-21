"""21/12 (issue #702) : 100 sondes Gatus rouges sur 241, dont 85 sans aucune donnée (64 battements muets, 21 requêtes
vides). « Bris », « arrêté exprès » et « aucune mesure » se confondaient. Quatre défauts, chacun rouge sur main :
1. Prometheus ne lit pas le chef de Nomad (portable Ubuntu), seul à publier job_summary, autopilot et raft_peers ;
2. une preuve Nomad vaut « fausse » dès qu'un agent répond, même quand la mesure du chef manque ;
3. les sondes slo-* ne lisent que la fenêtre de 5 min, vide pour un travail qui passe toutes les 10 à 60 min ;
4. le canari de Langfuse disparaît sans rien dire quand le rôle verite est joué seul.
Le calcul des états est joué par promtool : outils/tests_prometheus/etat_sondes.yml et niveaux.yml."""
import json
import os
import re

import jinja2
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _inventaire(groupe):
    return list(yaml.safe_load(lire("inventory/hosts.yml"))["all"]["children"][groupe]["hosts"])


def _regles():
    rendu = yaml.safe_load(jinja2.Template(lire("roles/verite/templates/regles_verite.yml.j2")).render())
    return [r for g in rendu["groups"] for r in g["rules"]]


def test_prometheus_lit_chaque_agent_nomad_dont_le_chef_quel_qu_il_soit():
    d = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    clients, serveurs = _inventaire("nomad_clients"), _inventaire("nomad_serveurs")
    hv = {m: yaml.safe_load(lire("host_vars/%s.yml" % m)) for m in clients
          if os.path.exists(os.path.join(RACINE, "host_vars/%s.yml" % m))}
    env = jinja2.Environment(undefined=jinja2.ChainableUndefined, trim_blocks=True)
    env.filters["regex_replace"] = lambda s, a, b: re.sub(a, b, s)
    env.filters["combine"] = lambda a, b: {**a, **b}
    propres = {k: env.from_string(v).render(hostvars=hv) for k, v in d["verite_nomad_agents_ports_propres"].items()}
    bloc = lire("roles/verite/templates/prometheus.yml.j2").split("  - job_name: nomad\n", 1)[1].split("  - job_name:", 1)[0]
    bloc = bloc.rsplit("  # Gatus (VPS)", 1)[0]
    rendu = yaml.safe_load(env.from_string("- job_name: nomad\n" + re.sub(r"(?m)^  ", "", bloc)).render(
        hostvars=hv, groups={"nomad_clients": clients, "nomad_serveurs": serveurs}, verite_nomad_port=d["verite_nomad_port"],
        verite_machines=d["verite_machines"], verite_machines_windows=d["verite_machines_windows"],
        verite_nomad_agents_ports_propres=propres))[0]["static_configs"]
    machines = [c["labels"]["machine"] for c in rendu]
    assert set(serveurs) | set(clients) <= set(machines), "agents Nomad non lus : %s" % (set(clients) - set(machines))
    assert len(machines) == len(set(machines)), "agent lu deux fois"
    cibles = {c["labels"]["machine"]: c["targets"][0] for c in rendu}
    for m in serveurs:
        assert m in ("vps", "tour") or cibles[m] == "%s:4646" % hv[m]["maillage_ip"]


def test_preuve_sur_une_mesure_du_chef_illisible_quand_le_chef_manque():
    for m in json.loads(lire("docs/SLO_MODULES.json"))["modules"]:
        for etape, p in (m.get("preuve") or {}).items():
            if isinstance(p, dict) and re.search(r"nomad_nomad_|nomad_raft_", p.get("promql", "")):
                assert re.search(r"nomad_nomad_|nomad_raft_", p["source"]), (m["numero"], etape, p["source"])


def test_sondes_slo_lisent_la_derniere_mesure_et_disent_quand_il_n_y_en_a_pas():
    rendu = jinja2.Environment().from_string(lire("roles/verite/templates/57-verite.yaml.j2")).render(
        verite_url_depuis_vps="http://p", verite_slo=["litellm"], verite_slo_alertes=[], verite_canaris_gatus=[],
        verite_sante_gatus=[])
    sonde = [e for e in yaml.safe_load(rendu)["endpoints"] if e["name"] == "slo-litellm"][0]
    assert "slo%3Asli_error%3Aratio_derniere_mesure" in sonde["url"]
    assert "len([BODY].data.result) > 0" in sonde["conditions"]
    assert "[BODY].data.result[0].value[1] == 1" in sonde["conditions"], "une sonde sans mesure reste rouge"
    mesure = [r for r in _regles() if r.get("record") == "slo:sli_error:ratio_derniere_mesure"][0]["expr"]
    assert re.findall(r"ratio_rate(\w+)", mesure) == ["5m", "30m", "1h", "2h", "6h"], "la plus courte d'abord"


def test_chaque_arret_voulu_cite_sa_decision_et_tombe_apres_un_passage_vert():
    regles = _regles()
    arrets = [r for r in regles if r.get("record") == "empire:sonde:arret_voulu"]
    assert arrets
    for r in arrets:
        assert re.match(r"\d\d/\d\d \d\d:\d\d", r["labels"]["decision"]), r["labels"]
        assert "[1d]" in r["expr"] or "slo-hermes-agent" in r["expr"], "un arrêt déclaré ne masque jamais un module revenu"
    etats = {r["labels"]["etat"] for r in regles if r.get("record") == "empire:sonde:etat"}
    assert etats == {"verte", "temoin", "arret_voulu", "sans_mesure", "brisee"}
    alertes = {r["alert"]: r["expr"] for r in regles if "alert" in r}
    assert 'etat="brisee"' in alertes["SondeGatusRouge"] and 'etat="sans_mesure"' in alertes["SondeSansMesure"]


def test_canari_langfuse_garde_ses_cles_quand_le_role_verite_est_joue_seul():
    taches = yaml.safe_load(lire("roles/verite/tasks/main.yml"))
    k = [i for i, t in enumerate(taches) if (t.get("ansible.builtin.include_role") or {}).get("name") == "langfuse_tour"]
    assert k, "clés du canari Langfuse jamais lues par le rôle verite lui-même"
    t = taches[k[0]]
    assert t["ansible.builtin.include_role"]["tasks_from"] == "decouverte.yml"
    assert t["ansible.builtin.include_role"]["apply"]["tags"] == ["verite"], "les tâches incluses suivraient sans étiquette"
    assert t["when"] == "langfuse_canari_cles is not defined"
    gabarits = [i for i, x in enumerate(taches) if "prometheus.yml" in str(x.get("loop", "")) + str(x.get("ansible.builtin.template", ""))]
    assert gabarits and k[0] < gabarits[0]
