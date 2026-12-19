"""Alertmanager (module 358) à EN SERVICE : deux causes vérifiées le 19/12 qui font brûler son objectif.

1. 10:46Z, journal d'Alertmanager lu par garde_derive : 28 envois refusés par ntfy, code 40041 (« message or title is
   too large after replacing template »). Le modèle « alertmanager » de ntfy écrit chaque alerte du groupe ; un groupe
   de ModuleDescend dépasse 4096 octets, limite de ntfy calée sur celle de FCM et APNS (server/config.go). Réglage
   officiel d'Alertmanager : max_alerts sur le récepteur ntfy.
2. 10:17Z : budget d'erreur restant « nan % » pour alertmanager, langfuse, prefect et prefect-worker-tour. Une fenêtre de
   5 min sans aucun envoi divise 0 par 0 ; Sloth fait la moyenne sur 30 j de ces fenêtres, et un seul NaN rend le
   budget NaN pendant 30 j (slok/sloth #231 et #657). Correctif cité en #657 : « > 0 » sur le total, la fenêtre vide
   n'a pas de mesure au lieu d'un NaN. Les objectifs déjà empoisonnés prennent un nom neuf (nouvelle série).

Rouge sur main : pas de max_alerts, aucun « > 0 », anciens noms."""
import os

import jinja2
import yaml

from conftest import RACINE

NOMS = {"alertmanager": "alertmanager-envois", "langfuse": "langfuse-ingestions", "prefect": "prefect-flux-finis",
        "prefect-worker-tour": "prefect-worker-tour-flux-finis"}


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_ntfy_recoit_des_messages_qui_tiennent_dans_sa_limite():
    am = yaml.safe_load(jinja2.Template(lire("roles/verite/templates/alertmanager.yml.j2")).render(
        verite_ntfy={"url": "http://n", "topic": "t", "user": "u", "mdp": "m"}, verite_ntfy_tour="http://127.0.0.1:1",
        verite_hermes_webhook_url="http://h", verite_hermes_webhook_jeton="", verite_issues_port=9096,
        verite_issues_depot="o/r", verite_ntfy_max_alertes=4))
    ntfy = {r["name"]: r for r in am["receivers"]}["ntfy"]["webhook_configs"]
    assert ntfy and all(1 <= w["max_alerts"] <= 5 for w in ntfy)
    d = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    assert 1 <= d["verite_ntfy_max_alertes"] <= 5


def test_aucun_objectif_ne_divise_zero_par_zero():
    for fichier in sorted(f for f in os.listdir(os.path.join(RACINE, "slo")) if f.endswith(".yaml")):
        spec = yaml.safe_load(lire("slo", fichier))
        for slo in spec["slos"]:
            total = (slo["sli"].get("events") or {}).get("total_query", "")
            if "increase(" in total or "rate(" in total:
                assert total.strip().endswith("> 0"), (fichier, slo["name"])
    import json
    texte = lire("docs/SLO_MODULES.json")
    for service, nom in NOMS.items():
        assert [s["name"] for s in yaml.safe_load(lire("slo", service + ".yaml"))["slos"]] == [nom]
    paires = [tuple(p) for f in json.loads(texte)["modules"]
              for p in ((f.get("preuve") or {}).get("travail") or {}).get("sloth", [])]
    for service, nom in NOMS.items():
        assert (service, nom) in paires, (service, nom)
    for ancien in ("alertmanager-livraison", "langfuse-ingestion\"", "prefect-flux-termines",
                   "prefect-worker-tour-termine"):
        assert ancien not in texte, ancien
