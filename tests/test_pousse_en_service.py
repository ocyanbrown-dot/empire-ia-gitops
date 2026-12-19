"""Règle 11 de la charte des statuts (Ocyan 19/12 06:14Z « en service, c'est le seul moment où est-ce qu'on arrête de
pousser un module vers l'étape supérieure » ; « Il faut que ça se fasse automatiquement »). Rouge sur main : aucun
module sous EN SERVICE n'avait d'issue, personne n'était poussé, ansible-pull (module 16) n'avait aucune preuve nommée
et restait DÉCIDÉ par défaut de preuve."""
import json
import os
import re

import yaml

from conftest import RACINE


def lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


def test_regle_11_dans_le_calcul(charger):
    regles = charger("ci/regles/regles.py")
    assert regles.TESTS["charte_v2"](RACINE) == []
    fiches, rendu = regles.rendre_niveaux(RACINE)
    alertes = [r for g in rendu["groups"] for r in g["rules"] if r.get("alert") == "ModuleSousEnService"]
    assert len(alertes) == 1 and alertes[0]["for"] == "10m"


def test_job_alertmanager_to_github():
    job = lire("nomad/jobs/verite-issues.nomad.hcl")
    # Image officielle figée par empreinte, même port que le récepteur d'Alertmanager.
    assert re.search(r'atg_image = "v\d+\.\d+\.\d+@sha256:[0-9a-f]{64}"', job)
    assert "ghcr.io/pfnet-research/alertmanager-to-github:" in job
    port = yaml.safe_load(lire("roles/verite/defaults/main.yml"))["verite_issues_port"]
    assert "static = %d" % port in job
    # Une issue par module, retrouvée par son numéro, même si la route d'Alertmanager change.
    assert "--alert-id-template=module-{{ .Payload.GroupLabels.numero }}" in job
    assert "--labels=pousse-en-service" in job and "session:{{ . }}" in job
    # Dépôt public : le corps n'écrit ni l'alerte en JSON ni l'adresse interne de Prometheus (generatorURL).
    corps = job[job.find('destination     = "local/corps.tmpl"'):]
    corps = corps[:corps.find("EOT\n      }")]
    assert not re.search(r"\{\{-?\s*json", corps) and "GeneratorURL" not in corps
    # Jeton : variable Nomad seulement, posée par coordination_github depuis le fichier d'Ocyan.
    assert 'nomadVar "nomad/jobs/verite-issues"' in job and "ATG_GITHUB_TOKEN" in job
    assert "/v1/var/nomad/jobs/verite-issues" in lire("roles/coordination_github/tasks/main.yml")


def test_fiches_582_et_ansible_pull():
    fiches = {m["numero"]: m for m in json.loads(lire("docs/SLO_MODULES.json"))["modules"]}
    m = fiches[582]
    assert m["decision"] == "décidé" and m["preuve"]["installe"] == {"nomad": "verite-issues"}
    # ansible-pull : sa preuve est nommée (R9), EN SERVICE par son objectif de Sloth seulement (R2).
    p = fiches[16]["preuve"]
    assert p["travail"] == {"sloth": [["ansible-pull", "ansible-pull-passage"]]}
    assert "empire_gitops_passage_code_sortie" in p["repond"]["promql"]


def test_preuves_nommees_depuis_les_sondes_de_la_fiche():
    """Règle 11 : un module sans preuve nommée commence par sa preuve. Rouge sur main : 191 modules décidés sans preuve.
    Chaque preuve écrite ici ne lit que les sondes Gatus que la fiche nomme elle-même (R9)."""
    fiches = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    decides = [m for m in fiches if m["decision"] == "décidé" and "retire" not in m]
    sans = sorted(m["numero"] for m in decides if "preuve" not in m)
    # Restent sans preuve : ceux dont la fiche ne nomme aucune sonde (78, 151, 365, 366, 367), à écrire à la main.
    assert sans == [78, 151, 365, 366, 367]
    for m in decides:
        texte = json.dumps(m.get("preuve", {}), ensure_ascii=False)
        for nom in re.findall(r'gatus_results_endpoint_success\{name=\\"([^"\\]+)\\"\}', texte):
            nomme = " ".join(str(m.get(k, "")) for k in ("verificateur", "sonde_sante", "sonde_slo", "sonde_canari"))
            assert nom in nomme, "module %s : sonde %s absente de sa fiche (preuve par ressemblance)" % (m["numero"], nom)
