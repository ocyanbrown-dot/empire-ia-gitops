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


def test_garde_derive_dit_ce_qui_retient_chaque_module():
    """Règle 11 : pousser un module, c'est d'abord lire ce qui le retient. Rouge sur main : 19/12 08:49Z, Alertmanager (358)
    restait à RÉPOND sans que garde_derive.txt dise quelle preuve était fausse ni le budget d'erreur restant."""
    import jinja2
    d = yaml.safe_load(lire("roles/verite/defaults/main.yml"))["verite_niveaux_requetes"]
    assert {"preuves_fausses", "budgets", "envois_rates", "envois_rates_1h", "appels_github", "reserve_github"} <= set(d)
    gabarit = lire("roles/verite/templates/garde_derive.txt.j2")
    bloc = gabarit[gabarit.index("Niveaux des modules (charte v2"):]
    bloc = bloc[:bloc.index("{% endif %}\n", bloc.index("sort(attribute='metric.numero')")) + len("{% endif %}\n")]

    def res(cle, items):
        return {"item": {"key": cle}, "status": 200, "json": {"data": {"result": items}}}
    lus = {"results": [
        res("niveaux", [{"metric": {"numero": "358", "module": "Alertmanager"}, "value": [1797000000, "4"]}]),
        res("preuves_fausses", [{"metric": {"numero": "358", "niveau": "5t"}, "value": [1797000000, "0"]}]),
        res("budgets", [{"metric": {"sloth_service": "alertmanager", "sloth_slo": "alertmanager-livraison"},
                         "value": [1797000000, "-0.25"]}]),
        # Alertmanager 0.35 (--enable-feature=receiver-name-in-metrics) nomme le récepteur receiver_name, et dit la
        # raison de l'échec (reason). Rouge le 19/12 09:16Z : garde_derive écrivait « récepteur ? » pour 129 échecs.
        res("envois_rates", [{"metric": {"receiver_name": "issues-github", "integration": "webhook",
                                         "reason": "clientError"},
                              "value": [1797000000, "42"]}]),
        res("appels_github", [{"metric": {"api": "search", "status": "403"}, "value": [1797000000, "40"]}]),
        # Rouge le 19/12 09:50Z : 127 erreurs serveur vers issues-github, mais alertmanager-to-github ne compte un appel
        # GitHub qu'en cas de succès (v0.3.2, Notify) ; sa réserve d'appels la plus basse dit si la limite a été touchée,
        # et les échecs de la dernière heure disent si la panne dure.
        res("reserve_github", [{"metric": {"api": "search"}, "value": [1797000000, "0"]}]),
        res("envois_rates_1h", [{"metric": {"receiver_name": "issues-github", "integration": "webhook",
                                            "reason": "serverError"}, "value": [1797000000, "12"]}]),
    ] + [res(c, []) for c in ("illisibles", "compte", "non_nommees", "cout", "gatus", "gatus_jauge")]}
    env = jinja2.Environment(trim_blocks=True)
    env.filters["strftime"] = lambda f, t, utc=True: "2026-12-19 08:49:31"
    texte = env.from_string(bloc).render(verite_niveaux_lus=lus, verite_url_depuis_vps="http://p")
    assert "preuve fausse (ce qui retient le module) : module 358, travail (objectif de Sloth)" in texte
    assert "budget d'erreur restant de alertmanager/alertmanager-livraison : -25.0 %" in texte
    assert "récepteur issues-github (webhook, clientError) : 42" in texte
    assert "receiver_name" in d["envois_rates"] and "reason" in d["envois_rates"]
    assert "search statut 403 : 40" in texte
    assert "réserve d'appels GitHub la plus basse en 6 h, api search : 0" in texte
    assert "envois ratés par Alertmanager en 1 h, récepteur issues-github (webhook, serverError) : 12" in texte


def test_installe_veut_une_sonde_verte_dans_le_jour():
    """Pas de faux INSTALLÉ (charte, règle 3). Rouge sur main, 19/12 09:16Z : la preuve installe tirée d'une sonde Gatus
    tenait dès que la série existait ; or Gatus crée la série dès que la sonde est écrite, même si le module n'est pas
    là (connexion refusée). INSTALLÉ demande maintenant que la sonde ait été verte au moins une fois dans le jour."""
    import re
    fiches = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    vues = 0
    for f in fiches:
        installe = (f.get("preuve") or {}).get("installe")
        if not isinstance(installe, dict) or "gatus_results_endpoint_success" not in installe.get("promql", ""):
            continue
        vues += 1
        q = installe["promql"]
        noms = re.findall(r'gatus_results_endpoint_success\{name="([^"]+)"\}', q)
        assert noms, f["numero"]
        for nom in noms:
            # Une sonde verte en ce moment (« == 1 ») prouve déjà davantage ; sinon verte au moins une fois dans le jour.
            assert (f'(max_over_time(gatus_results_endpoint_success{{name="{nom}"}}[1d]) == 1)' in q
                    or f'gatus_results_endpoint_success{{name="{nom}"}} == 1' in q), (f["numero"], nom)
        assert installe["source"].startswith("count(gatus_results_endpoint_success{"), f["numero"]
    assert vues >= 190


def test_garde_derive_dit_pourquoi_alertmanager_rate_ses_envois():
    """Règle 2 de [R-16] : cause vérifiée seulement. Rouge sur main, 19/12 10:17Z : 10 envois refusés par ntfy en 1 h
    (clientError), mais rien ne disait quel statut ntfy renvoyait. Alertmanager l'écrit dans son journal (err=...) ;
    garde_derive lit ce journal dans l'API de Nomad (client/fs/logs) et compte chaque erreur, adresses masquées."""
    import jinja2
    taches = yaml.safe_load(lire("roles/verite/tasks/garde_derive.yml"))
    urls = [t.get("ansible.builtin.uri", {}).get("url", "") for t in taches]
    assert any("/v1/job/verite-alertmanager/allocations" in u for u in urls)
    journal = [t for t in taches if "/v1/client/fs/logs/" in t.get("ansible.builtin.uri", {}).get("url", "")]
    assert journal and "task=alertmanager" in journal[0]["vars"]["parametres"]
    assert "type=stderr" in journal[0]["vars"]["parametres"]
    gabarit = lire("roles/verite/templates/garde_derive.txt.j2")
    debut = gabarit.index("{# Envois ratés d'Alertmanager, lus dans son journal #}")
    bloc = gabarit[debut:gabarit.index("{# fin du journal d'Alertmanager #}") + len("{# fin du journal d'Alertmanager #}")]
    journal = "\n".join([
        'time=2026-12-19T10:01:00Z level=WARN source=notify.go:866 msg="Notify attempt failed, will retry later"'
        ' receiver=ntfy integration=webhook[0] aggrGroup="{}:{alertname=\\"ModuleDescend\\"}" attempts=1'
        ' err="unexpected status code 413: http://127.0.0.1:18081/sujet-secret: {\\"code\\":41301}"',
        'time=2026-12-19T10:02:00Z level=WARN source=notify.go:866 msg="Notify attempt failed, will retry later"'
        ' receiver=ntfy integration=webhook[0] attempts=2'
        ' err="unexpected status code 413: http://127.0.0.1:18081/sujet-secret: {\\"code\\":41301}"',
        'time=2026-12-19T10:03:00Z level=INFO msg="Completed loading of configuration file"',
    ])
    env = jinja2.Environment(trim_blocks=True)
    texte = env.from_string(bloc).render(
        verite_am_allocs={"status": 200, "json": [{"ID": "abc", "ClientStatus": "running"}]},
        verite_am_journal={"status": 200, "content": journal})
    assert "erreurs d'envoi dans le journal d'Alertmanager, récepteur ntfy : 2 × unexpected status code 413 (code ntfy 41301)" in texte
    assert "sujet-secret" not in texte and "127.0.0.1" not in texte
