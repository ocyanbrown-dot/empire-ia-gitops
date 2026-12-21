"""Squelette (Ocyan 13:20 : « je veux plus d'appels, c'est du code maintenant ») : Hermes ne se réveille plus toutes les
30 min pour relire les sondes (heartbeat-ame, pièce maison #213). Une alerte NOUVELLE d'Alertmanager le réveille par la
route webhook officielle de Hermes ; une même alerte répétée ne réveille rien (regroupement d'Alertmanager, filtres et
regroupement natifs de la route). Modules officiels seulement : Prometheus (règle), Alertmanager (route, récepteur),
Hermes (plateforme webhook), sur le maillage Headscale déjà là : aucun processus ajouté.
"""
import os

import jinja2
import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def alertmanager(jeton="secret-essai"):
    t = jinja2.Template(lire("roles/verite/templates/alertmanager.yml.j2"))
    return yaml.safe_load(t.render(
        verite_ntfy={"url": "http://n", "topic": "t", "user": "", "mdp": ""}, verite_ntfy_tour="http://127.0.0.1:1",
        verite_hermes_webhook_url="http://100.64.0.1:8644/webhooks/alertes", verite_hermes_webhook_jeton=jeton,
        verite_issues_port=9096, verite_issues_depot="o/r"))


def test_alertes_nouvelles_vont_a_hermes_sans_repetition():
    am = alertmanager()
    recepteurs = {r["name"]: r for r in am["receivers"]}
    hermes = recepteurs["hermes"]["webhook_configs"][0]
    assert hermes["url"] == "http://100.64.0.1:8644/webhooks/alertes"
    assert hermes["send_resolved"] is False  # une alerte qui se tait ne réveille pas le modèle
    assert hermes["http_config"]["http_headers"]["X-Gitlab-Token"]["secrets"] == ["secret-essai"]
    routes = am["route"]["routes"]
    sondes = routes[0]
    assert sondes["matchers"] == ['alertname=~"SondeGatusRouge|SondeSansMesure"'] and sondes["receiver"] == "hermes"
    assert not sondes.get("continue")  # Gatus prévient déjà Ocyan sur ntfy pour ses sondes
    assert sondes["group_by"] == ["alertname"] and sondes["repeat_interval"] == "24h"
    # Règle 11 de la charte : les issues des modules sous EN SERVICE passent avant la route générale de Hermes.
    assert routes[1]["matchers"] == ['alertname="ModuleSousEnService"'] and not routes[1].get("continue")
    # Relayeur (issue #670) : ses avis vont sur ntfy seulement, avant la route générale de Hermes.
    assert routes[2]["matchers"] == ['alertname="RelaisSession"'] and routes[2]["receiver"] == "ntfy"
    assert not routes[2].get("continue")
    autres = routes[3]
    assert autres["matchers"] == ['alertname!="Watchdog"'] and autres["receiver"] == "hermes"
    assert autres["continue"] is True and autres["repeat_interval"] == "24h"
    # Un seul groupe pour toutes ces alertes : un réveil de Hermes, pas un par alerte (19/12 06:27Z, 11 groupes = 11
    # passages du modèle en même temps au premier envoi). verificateur est l'étiquette externe que Prometheus pose sur
    # chaque alerte (prometheus.yml.j2, external_labels).
    assert autres["group_by"] == ["verificateur"] and autres["group_interval"] == "15m"
    assert "external_labels: {verificateur: prometheus-tour}" in lire("roles/verite/templates/prometheus.yml.j2")
    assert routes[-1] == {"receiver": "ntfy"}  # tout le reste part encore sur ntfy, comme avant


def test_sans_jeton_aucun_recepteur_hermes_et_aucun_doublon_sur_ntfy():
    am = alertmanager(jeton="")
    assert "hermes" not in {r["name"] for r in am["receivers"]}
    assert all(r.get("receiver") != "hermes" for r in am["route"]["routes"])
    # Les sondes Gatus préviennent déjà Ocyan : leur alerte ne part pas une 2e fois sur ntfy.
    assert am["route"]["routes"][0]["receiver"] == "silence"
    assert {"name": "silence"} in am["receivers"]


def test_route_webhook_de_hermes():
    d = yaml.safe_load(lire("roles/hermes_config/defaults/main.yml"))
    w = d["hermes_reglages"]["platforms"]["webhook"]
    assert w["enabled"] is True
    # Adresse du maillage seulement, jamais l'adresse publique du VPS (aucun hôte vide = toutes les interfaces).
    assert w["extra"]["host"] == "{{ maillage_ip }}" and w["extra"]["port"] == 8644
    r = w["extra"]["routes"]["alertes"]
    assert r["signature"] == "gitlab" and r["secret"] == "${HERMES_WEBHOOK_ALERTES}"  # secret dans ~/.hermes/.env
    assert {"field": "status", "equals": "firing"} in r["filters"]
    assert r["coalesce"]["key"] == "groupKey"
    assert r["deliver"] == "log"
    assert "R-04" in r["prompt"]


def test_alertmanager_vise_le_maillage_du_vps():
    d = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    assert d["verite_hermes_webhook_url"] == "http://{{ verite_vps_maillage }}:8644/webhooks/alertes"
    assert d["verite_vps_maillage"] == yaml.safe_load(lire("host_vars/vps.yml"))["maillage_ip"]


def test_battements_remplaces_par_la_route_en_pause():
    """La route « alertes » fait le travail de heartbeat-ame (#213) et d'approfondissement (#214) : relire sondes et
    pannes, chercher la cause. Les deux tâches cron sont en pause (hermes cron pause, réversible), sinon le même
    travail part deux fois au modèle."""
    d = yaml.safe_load(lire("roles/production_flux/defaults/main.yml"))
    assert {"heartbeat-ame", "approfondissement"} <= set(d["production_flux_pauses"])


MAISON_RETIREES = ["roles/production_flux/files/hermes/gate_heartbeat.sh",
                   "roles/production_flux/files/hermes/approfondissement_sujet.sh",
                   "roles/production_flux/files/essai_gate_heartbeat.sh",
                   "roles/production_flux/files/essai_approfondissement_sujet.sh"]


def test_pieces_maison_remplacees_retirees():
    """Oui d'Ocyan 19/12 07:04Z : « tu peux retirer Gate Heartbeat et tu peux retirer Approfondissement Sujet. En autant
    qu'on a leur remplaçant ». Remplaçant prouvé : route « alertes » (heartbeat.jsonl 06:31Z, 06:32Z) ; 0 tâche cron de
    Hermes avec modèle depuis 06:47Z. Retirés du dépôt (Git les garde), de la liste des pièces et du VPS."""
    for f in MAISON_RETIREES:
        assert not os.path.exists(os.path.join(RACINE, f)), f
    assert not any(os.path.basename(f) in lire("ci/verifs.sh") for f in MAISON_RETIREES)
    assert not any(f in lire("ci/regles/pieces_depot.txt") for f in MAISON_RETIREES)
    t = lire("roles/production_flux/tasks/main.yml")
    assert "production_flux_approfondissement_monitor" not in t
    assert "production_flux_scripts_retires" in t  # copies du VPS retirées (state: absent)
    d = yaml.safe_load(lire("roles/production_flux/defaults/main.yml"))
    assert set(d["production_flux_scripts_retires"]) == {"gate_heartbeat.sh", "approfondissement_sujet.sh"}
