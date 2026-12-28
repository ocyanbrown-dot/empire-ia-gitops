"""[R-24] Charte v2 (Ocyan 19/12 03:51Z « les valeurs EN SERVICE ne doivent pas être écrite par personne… la mention doit
changer en un clin d'oeil ») : le niveau de chaque module est une règle d'enregistrement de Prometheus calculée depuis la
preuve nommée dans sa fiche. Rouge sur main : aucune règle de niveau, vrai_compte.txt écrit à chaque passage (module 20
noté EN SERVICE alors qu'arrêté, module 290 noté RÉPOND par des sondes trouvées par le nom)."""
import json
import os
import shutil

from conftest import RACINE


def test_charte_v2(charger):
    regles = charger("ci/regles/regles.py")
    assert "charte_v2" in regles.TESTS
    assert regles.TESTS["charte_v2"](RACINE) == []


def test_modules_20_et_290_ont_une_preuve_nommee(charger):
    regles = charger("ci/regles/regles.py")
    fiches, rendu = regles.rendre_niveaux(RACINE)
    m = {f["numero"]: f for f in fiches}
    # Module 20 : sa santé était lue sur le worker du VPS ; démarré = copies en cours dans Nomad, pas une sonde de vie.
    assert m[20]["sonde_sante"] == "prefect-worker-tour"
    assert m[20]["preuve"]["demarre"] == {"nomad": "prefect-worker", "groupe": "linux"}
    # Module 290 : trois votants Raft, lus dans Nomad (nomad_raft_peers), trois copies.
    assert m[290]["preuve"]["copies"] == 3 and "nomad_raft_appliedIndex" in m[290]["preuve"]["installe"]["promql"]
    exprs = {(r["labels"]["numero"], r["labels"].get("niveau")): r["expr"] for g in rendu["groups"] for r in g["rules"]
             if r.get("record") == "empire:preuve:ok"}
    assert ">= bool 3" in exprs[("290", "2")]
    # 19/12 18:04Z (Ocyan « Répare!!! ») : le travail de 290 est l'objectif Sloth nomad-quorum (slo/nomad.yaml).
    assert 'sloth_slo="nomad-quorum"' in exprs[("290", "5t")]


def test_refuse_les_fautes(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    for nom, _, modif in [f for f in regles.FIXTURES_PY if f[0] == "charte_v2"]:
        copie = tmp_path / nom.replace(" ", "_") / str(id(modif))
        for d in ("docs", "roles"):
            shutil.copytree(os.path.join(RACINE, d), copie / d)
        modif(str(copie))
        assert regles.TESTS["charte_v2"](str(copie)), "faute non vue"


def test_module_retire_sort_du_calcul(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    copie = tmp_path / "r"
    for d in ("docs", "roles"):
        shutil.copytree(os.path.join(RACINE, d), copie / d)
    p = copie / "docs/SLO_MODULES.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    for f in d["modules"]:
        if f["numero"] == 20:
            f["retire"] = "Ocyan JJ/MM : « ses mots »"
    p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    _, rendu = regles.rendre_niveaux(str(copie))
    numeros = {r["labels"].get("numero") for g in rendu["groups"] for r in g["rules"] if "labels" in r}
    assert "20" not in numeros


def test_heures_des_niveaux_en_utc():
    """19/12 05:13Z : garde_derive.txt disait « 00:13:57 UTC » (heure locale de la tour) ; l'heure dite UTC l'est."""
    t = open(RACINE + "/roles/verite/templates/garde_derive.txt.j2", encoding="utf-8").read()
    bloc = t[t.index("Niveaux des modules (charte v2"):]
    assert "strftime(r.value[0] | int)" not in bloc and bloc.count("utc=true") >= 2


def test_preuves_gatus_lues_dans_le_dernier_resultat():
    """19/12 05:35Z : les sondes Gatus à battement (restic 26 h, garde kanban 2 h) n'ont pas de compteur qui bouge en
    10 min ; la preuve lisait gatus_results_total et restait illisible ou fausse. Prometheus reçoit
    gatus_results_endpoint_success (127 séries lues à 05:35:40Z), le dernier résultat de chaque sonde. Langfuse : la sonde
    s'appelle langfuse-web, pas langfuse."""
    fiches = json.load(open(RACINE + "/docs/SLO_MODULES.json", encoding="utf-8"))["modules"]
    vie = json.dumps([[f["preuve"].get(k) for k in ("installe", "demarre", "repond")] for f in fiches if f.get("preuve")])
    assert "gatus_results_total" not in vie
    m = {f["numero"]: f for f in fiches}
    assert 'gatus_results_endpoint_success{name=\"langfuse-web\"}' in m[34]["preuve"]["repond"]["promql"]
