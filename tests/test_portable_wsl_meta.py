"""19/12 07:59Z, relevé etat/portable_wsl_etat.txt : portable_linux (Ubuntu de WSL2, issue #237) est client Nomad ready,
sans allocation. Le job system node-exporter demande meta.maillage_ip (is_set) ; la tâche du play « Jobs Nomad » qui
pose les métadonnées dynamiques sautait tout client sans prefect_file dans host_vars, donc portable_linux ne recevait
jamais maillage_ip. Ce test évalue la condition et rend le script pour chaque client, comme Ansible (variable absente
= erreur, StrictUndefined)."""
import jinja2
import yaml

from conftest import RACINE


def _tache():
    plays = yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))
    p = [p for p in plays if str(p.get("name", "")).startswith("Jobs Nomad")][0]
    return [t for t in p["tasks"] if "métadonnées dynamiques" in t.get("name", "")][0]


def _clients():
    inv = yaml.safe_load(open(RACINE + "/inventory/hosts.yml", encoding="utf-8"))
    hotes = list(inv["all"]["children"]["nomad_clients"]["hosts"]) + ["portable"]
    return {h: yaml.safe_load(open(RACINE + "/host_vars/%s.yml" % h, encoding="utf-8")) or {} for h in hotes}


def test_maillage_ip_pose_sur_chaque_client_qui_l_a():
    t = _tache()
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    clients = _clients()
    assert "portable_linux" in clients
    for h, v in clients.items():
        if "maillage_ip" not in v:
            continue
        ctx = {"hostvars": clients, "item": h, "ansible_check_mode": False, "nomad_serveur_adresse": "100.64.0.2"}
        conditions = t["when"] if isinstance(t["when"], list) else [t["when"]]
        assert all(env.from_string("{{ %s }}" % c).render(ctx) == "True" for c in conditions), h
        script = env.from_string(t["ansible.builtin.shell"]).render(ctx)
        assert "maillage_ip=" + v["maillage_ip"] in script, h
        if "prefect_file" in v:
            assert "prefect_file=" + v["prefect_file"] in script, h
        else:
            assert "prefect_file=" not in script, h
