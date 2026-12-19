"""Ocyan 19/12 17:56Z : « Pour la chaîne Reel, je t'ai jamais interdit d'y toucher [...] Tout ce qui était maison pour le
remplacer le plus vite possible. » Lot Reel 1 : la chaîne était lancée chaque jour par une tâche cron de Hermes
(chaine_reel_lancer.sh, systemd-run du flux) et ses déploiements posés par un script maison (deployer_flux.py).
Remplaçant officiel : un fichier prefect.yaml (format de PrefectHQ/prefect) avec l'horaire du déploiement « reel »
(schedules, cron 30 5 * * *, America/Toronto), posé par la commande officielle « prefect deploy --all ».
Rouge sur main : ni prefect.yaml, ni prefect deploy ; le lanceur et le déployeur maison sont encore là."""
import json
import os

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROLE = os.path.join(RACINE, "roles/production_flux")


def _gabarit():
    from jinja2 import Environment
    texte = open(os.path.join(ROLE, "templates/prefect.yaml.j2"), encoding="utf-8").read()
    env = Environment()
    env.filters["to_json"] = json.dumps  # filtre d'Ansible (json.dumps), absent de Jinja seul
    return env.from_string(texte)


def test_horaire_du_reel_dans_prefect_yaml_sur_le_vps():
    y = yaml.safe_load(_gabarit().render(production_flux_dossier="/d", prefect_pool="eau", prefect_file="vps",
                                         prefect_file_commune="commun", production_flux_heure="30 5 * * *"))
    noms = {(d["entrypoint"], d["name"]) for d in y["deployments"]}
    assert ("flux_reel.py:reel", "quotidien") in noms and ("flux_reel.py:etape", "vps") in noms
    reel = [d for d in y["deployments"] if d["entrypoint"] == "flux_reel.py:reel"][0]
    assert reel["schedules"] == [{"cron": "30 5 * * *", "timezone": "America/Toronto"}]
    assert reel["work_pool"]["name"] == "eau"
    assert y["pull"][0]["prefect.deployments.steps.set_working_directory"]["directory"] == "/d"


def test_la_tour_pose_seulement_ses_files():
    y = yaml.safe_load(_gabarit().render(production_flux_dossier="/d", prefect_pool="eau", prefect_file="tour",
                                         prefect_file_commune="commun", production_flux_heure="30 5 * * *"))
    assert {d["name"] for d in y["deployments"]} == {"tour", "commun"}


def test_deploiement_par_la_commande_officielle_et_lanceur_maison_retire():
    taches = open(os.path.join(ROLE, "tasks/main.yml"), encoding="utf-8").read()
    assert "--prefect-file" in taches and "deploy" in taches
    # Plus aucune tâche ne pose ni ne lance le déployeur ou le lanceur maison : seules restent celles qui les retirent.
    def toutes(t):
        for x in t:
            yield x
            yield from toutes(x.get("block") or [])
    for t in toutes(yaml.safe_load(taches)):
        texte = str(t)
        if "block" not in t and ("deployer_flux.py" in texte or "chaine_reel_lancer.sh" in texte):
            assert t.get("ansible.builtin.file", {}).get("state") == "absent", t.get("name")
    assert not os.path.exists(os.path.join(ROLE, "files/deployer_flux.py"))
    assert not os.path.exists(os.path.join(ROLE, "files/hermes/chaine_reel_lancer.sh"))
    d = yaml.safe_load(open(os.path.join(ROLE, "defaults/main.yml"), encoding="utf-8"))
    assert "chaine-reel-lancer" in d["production_flux_retirees"]


def test_dossier_windows_du_portable_reste_un_yaml_lisible():
    """Chemin Windows (portable) : « directory: "{{ dossier }}" » donnait « while scanning a double-quoted scalar »
    (\\U, \\e lus comme échappements YAML). Le dossier passe par to_json : chaîne JSON, donc YAML valide, intacte."""
    dossier = "C:\\Users\\empire\\empire-ia\\prefect"
    y = yaml.safe_load(_gabarit().render(production_flux_dossier=dossier, prefect_pool="eau", prefect_file="portable",
                                         prefect_file_commune="commun", production_flux_heure="30 5 * * *"))
    assert y["pull"][0]["prefect.deployments.steps.set_working_directory"]["directory"] == dossier
