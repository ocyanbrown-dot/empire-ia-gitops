"""Charte, niveau 5 condition b (règle du 19/12 03:19Z) : « Une preuve vérifie le travail, pas seulement la réponse ».
La sonde slo-prometheus restait verte alors que le portable n'avait aucune mesure de CPU : sa preuve ne comptait que les
collectes (up), et une machine qui n'est pas une cible n'y entre pas. Une preuve qui vérifie seulement que le module
répond (statut 200, up, ready, health) prouve RÉPOND, jamais EN SERVICE. Ce test garde : la phrase dans la charte, la
liste figée des fiches dont la preuve ne vérifie que la réponse (elle ne peut que descendre), le 2e objectif de
Prometheus (mesure des machines), la sonde Gatus slo-<service> qui juge le pire objectif (min) au lieu du premier rendu,
et la ligne d'eau_mesure.py dans docs/PIECES_MAISON.md (issue #232). Rouge sur main : rien de cela n'existait."""
import fnmatch
import json
import os
import re
import shutil
import subprocess
import urllib.parse

import jinja2
import pytest
import yaml

from conftest import RACINE


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def test_charte_porte_la_regle_au_niveau_5_condition_b():
    charte = re.sub(r"\s+", " ", lire("docs", "CHARTE_STATUTS.md"))
    b = charte[charte.index("b. un vérificateur indépendant"):charte.index("c. le résultat atteint")]
    assert "Une preuve vérifie le travail, pas seulement la réponse" in b
    assert "(statut 200, up, ready, health) prouve RÉPOND, jamais EN SERVICE" in b


def test_regle_verte_sur_le_depot(charger):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["preuve_travail"](RACINE) == []


def test_liste_figee_ne_peut_que_descendre(charger):
    regles = charger("ci/regles/regles.py")
    figees = [x for x in lire("ci", "regles", "preuves_reponse_seule.txt").splitlines() if x.strip() and not x.startswith("#")]
    assert regles.PREUVES_REPONSE_SEULE_MAX == len(figees) == 3
    assert set(figees) == regles.preuves_reponse_seule(RACINE) == {"21 autossh", "332 node-exporter", "362 prefect-exporter"}
    # Prometheus en est sorti : sa preuve mesure maintenant le travail (machines mesurées).
    assert not any(x.startswith("357 ") for x in figees)


def test_definition_attrape_une_preuve_de_vie_et_laisse_une_preuve_de_travail(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    for vie in ("HTTP 200 sur /api/health", "sum_over_time(up{job=\"x\"}) sur count_over_time(up{job=\"x\"})",
                "GET /-/ready", "systemctl is-active x.service", "sonde Gatus x (vivant)"):
        assert regles.RE_SIGNAL_VIE.search(vie) and not regles.RE_SIGNAL_TRAVAIL.search(vie), vie
    for travail in ("HTTP 200 sur /health et la réponse contient PONG", "compte des appels servis dans le journal",
                    "battement poussé seulement si le canari est relu", "part des runs Completed"):
        assert regles.RE_SIGNAL_TRAVAIL.search(travail), travail
    copie = tmp_path / "depot"
    for d in ("docs", "ci", "slo", "roles/verite/templates"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    p = copie / "docs" / "SLO_MODULES.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    m = [x for x in d["modules"] if x["numero"] == 19][0]
    m["sli_requete"] = "HTTP 200 sur /api/health du serveur Prefect"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    assert any("fiche 19 " in f and "RÉPOND" in f for f in regles.TESTS["preuve_travail"](str(copie)))


def test_prometheus_a_un_objectif_de_mesure_des_machines():
    slo = yaml.safe_load(lire("slo", "prometheus.yaml"))
    noms = [o["name"] for o in slo["slos"]]
    assert noms == ["prometheus-collecte", "prometheus-mesure-des-machines"]
    o = slo["slos"][1]
    q = o["sli"]["raw"]["error_ratio_query"]
    assert "machine:plafond_cpu:pourcent unless on(machine) machine:cpu_travail:pourcent" in q
    assert "[{{.window}}:1m]" in q and "vector(0)" not in q
    assert o["objective"] == 99.0 and "page_alert" in o["alerting"] and "ticket_alert" in o["alerting"]
    # Trois machines du système, une série de plafond chacune (règles de l'eau).
    regles = lire("roles", "verite", "templates", "regles_verite.yml.j2")
    assert len(re.findall(r"record: machine:plafond_cpu:pourcent", regles)) == 3
    assert "prometheus-mesure-des-machines" in lire("outils", "tests_prometheus", "sloth_prometheus.yml")
    fiche = [m for m in json.loads(lire("docs", "SLO_MODULES.json"))["modules"] if m["numero"] == 357][0]
    assert "machine:cpu_travail:pourcent" in fiche["sli_requete"] and "3 machines" in fiche["question_live"]


def test_sonde_gatus_juge_le_pire_objectif():
    texte = lire("roles", "verite", "templates", "57-verite.yaml.j2")
    env = jinja2.Environment()
    rendu = env.from_string(texte).render(
        verite_url_depuis_vps="http://100.64.0.2:9095", verite_slo=["prometheus"], verite_slo_alertes=[],
        verite_canaris_gatus=[], verite_sante_gatus=[])
    sonde = [e for e in yaml.safe_load(rendu)["endpoints"] if e["name"] == "slo-prometheus"][0]
    requete = urllib.parse.parse_qs(urllib.parse.urlsplit(sonde["url"]).query)["query"][0]
    assert requete == ('min(1 - (slo:sli_error:ratio_derniere_mesure{sloth_service="prometheus"} > bool on(sloth_id) '
                       '(1 - slo:objective:ratio{sloth_service="prometheus"})))')
    assert "[BODY].data.result[0].value[1] == 1" in sonde["conditions"]


@pytest.mark.skipif(not (os.environ.get("SLOTH_BIN") or shutil.which("sloth")), reason="binaire sloth absent")
def test_sloth_compile_le_nouvel_objectif(tmp_path):
    sloth = os.environ.get("SLOTH_BIN") or shutil.which("sloth")
    subprocess.run([sloth, "validate", "--no-log", "-i", os.path.join(RACINE, "slo", "prometheus.yaml")], check=True)
    subprocess.run([sloth, "generate", "--no-log", "-i", os.path.join(RACINE, "slo", "prometheus.yaml"),
                    "-o", str(tmp_path / "prometheus.yaml")], check=True)
    gen = (tmp_path / "prometheus.yaml").read_text(encoding="utf-8")
    assert "sloth_slo: prometheus-mesure-des-machines" in gen and "SloBudgetPrometheusMesureDesMachines" in gen


def test_eau_mesure_inscrite_aux_pieces_maison(charger):
    doc = lire("docs", "PIECES_MAISON.md")
    suivi = charger("roles/ansible_pull/files/suivi_pieces.py")
    premier = [m for m in suivi.motifs(doc) if fnmatch.fnmatch("eau_mesure.py", m[0])][0]
    assert premier[0] == "eau_mesure*" and premier[2] == "slo-eau-alertes"
    for mot in ("Backstage", "plugin Prometheus", "slo/eau.yaml", "Alertmanager", "ntfy", "#232", "etat/eau.txt"):
        assert mot in premier[1] or mot in doc.split("`eau_mesure*`")[1].splitlines()[0], mot
    inventaire = charger("amorcage/pieces_maison.py")
    chemin = os.path.join(RACINE, "docs", "PIECES_MAISON.md")
    assert inventaire.famille("eau_mesure.py", inventaire.tableau(chemin))["sonde"] == "slo-eau-alertes"
    assert "roles/eau/files/eau_mesure.py" in lire("ci", "regles", "pieces_depot.txt")
