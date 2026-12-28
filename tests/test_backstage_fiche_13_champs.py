"""Le canari de Backstage vérifie les 13 champs de la fiche de la charte (issue #636, Ocyan 20/12 00:51Z « il faut
arranger les deux »). Rouge sur main : seul le contrôle entite_description de Tech Insights (la description) était lu,
aucun récupérateur officiel de Tech Insights ne lisant une annotation (TROU *fiche-empire*). Vert ici : plugin Scorecard
officiel (redhat-developer/rhdh-plugins) et son module catalog, une métrique par champ sur empire-ia/<champ>, lues
par Gatus sur la fiche canari (au moins un « missed ») et la fiche témoin module-110 (aucun)."""
import json
import os
import urllib.parse

import jinja2
import yaml

from conftest import RACINE

# Les 13 champs de la fiche obligatoire (docs/CHARTE_STATUTS.md), noms des annotations du job backstage.
CHAMPS = ["raison-d-etre", "mission", "question-live", "type", "objectif", "sli-requete", "slo-seuil", "fenetre",
          "verificateur", "canari", "sens-attendu", "proprietaire", "depend-de"]


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def test_paquets_officiels_du_plugin_scorecard_branches():
    backend = json.loads(lire("backstage/app/packages/backend/package.json"))["dependencies"]
    verrou = lire("backstage/app/yarn.lock")
    index = lire("backstage/app/packages/backend/src/index.ts")
    for dep in ("@red-hat-developer-hub/backstage-plugin-scorecard-backend",
                "@red-hat-developer-hub/backstage-plugin-scorecard-backend-module-catalog"):
        assert dep in backend and '"%s@npm:' % dep in verrou and "import('%s')" % dep in index.replace("\n", "").replace("  ", ""), dep


def test_treize_metriques_sur_les_annotations_de_la_fiche():
    cfg = yaml.safe_load(lire("backstage/app/app-config.yaml"))["scorecard"]["metricProviders"]["catalog"]["requiredAttributes"]
    metriques = cfg["options"]["metrics"]
    assert sorted(m["field"] for m in metriques.values()) == sorted("metadata.annotations.empire-ia/" + c for c in CHAMPS)
    for m in metriques.values():
        assert m["statusMapping"]["values"]["à définir"] == "missed"
    assert {cfg["options"]["statusMapping"][k] for k in ("empty", "emptyString", "emptyArray", "missed")} == {"missed"}
    assert cfg["schedule"]["frequency"] == {"minutes": 15}
    # Le job pose bien chacune de ces annotations sur chaque module.
    job = lire("nomad/jobs/backstage.nomad.hcl")
    for c in CHAMPS:
        assert "    empire-ia/%s: " % c in job, c


def test_sondes_canari_et_temoin_lisent_les_treize_metriques():
    defauts = yaml.safe_load(lire("roles/verite/defaults/main.yml"))
    defauts["verite_fiches"] = json.loads(lire("docs/SLO_MODULES.json"))["modules"]
    rendu = yaml.safe_load(jinja2.Environment(undefined=jinja2.DebugUndefined)
                           .from_string(lire("roles/verite/templates/57-verite.yaml.j2")).render(**defauts))
    sondes = {e["name"]: e for e in rendu["endpoints"]}
    cfg = yaml.safe_load(lire("backstage/app/app-config.yaml"))["scorecard"]["metricProviders"]["catalog"]
    ids = sorted("catalog." + k for k in cfg["requiredAttributes"]["options"]["metrics"])
    for nom, entite, op in (("backstage-canari", "fiche-canari", "=="), ("backstage-temoin", "module-110", "!=")):
        u = urllib.parse.urlparse(sondes[nom]["url"])
        assert u.path == "/api/scorecard/metrics/catalog/component/default/" + entite
        # Panne connue 43 : metricIds refusé au-dessus de 255 caractères ; sans lui, la route rend les 13 métriques.
        assert u.query == "" and len(ids) == 13
        assert '[BODY] %s pat(*"evaluation":"missed"*)' % op in sondes[nom]["conditions"]
        assert '[BODY] == pat(*"evaluation":*)' in sondes[nom]["conditions"]


def test_job_rend_la_configuration_de_scorecard_lisible():
    """Panne connue 42 (issue #711) : sans options.filter, ou avec la clé « à définir », Backstage ne démarre pas."""
    job = lire("nomad/jobs/backstage.nomad.hcl")
    bloc = job.split("\nscorecard:\n", 1)[1].split("\nEOT", 1)[0]
    options = yaml.safe_load("scorecard:\n" + bloc)["scorecard"]["metricProviders"]["catalog"]["requiredAttributes"]["options"]
    assert options["filter"] == {"kind": "Component"}
    image = yaml.safe_load(lire("backstage/app/app-config.yaml"))["scorecard"]["metricProviders"]["catalog"]
    assert set(options["metrics"]) == set(image["requiredAttributes"]["options"]["metrics"])
    assert all(m == {"statusMapping": {"values": None}} for m in options["metrics"].values())
    for c in CHAMPS:
        ligne = next(x for x in job.split("\n") if x.startswith("    empire-ia/%s: " % c))
        assert 'regexReplaceAll "^à définir$" ""' in ligne, c
