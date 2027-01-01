"""Module 48 — jumeau registre-coherence à la granularité RÉFÉRENCE : derive-reference SIGNALE la dérive de référence
silencieuse. Un sélecteur cité dans le champ « source » d'un bloc de preuve (docs/SLO_MODULES.json) qui ne matche plus
AUCUNE série live, alors que le module tient déjà le palier que ce bloc garde, est la classe de panne silencieuse du
découplage #1027/#348 (Prefect) : preuve illisible -> niveau gardé -> ni descente ni alerte -> invisible.

La logique de détection vit UNE seule fois dans outils/derive_reference.py (le job Nomad derive-reference l'exécute
depuis le clone du réconciliateur ; ce test l'importe tel quel — pas de copie, pas d'eval/exec). Fonctions PURES
(collecter, detecter, relever) exercées avec des entrées synthétiques, aucun réseau. Invariant rouge-vert : ROUGE sur
la base (le module n'existe pas encore), VERT sur la tête. Le cas Prefect est le scénario qui DOIT être attrapé ; le cas
« source vivante mais périmée à l'instant T » (conftest-temoin, 01/01) est le faux positif qui NE doit PAS l'être (d'où
la fenêtre, pas l'instant)."""
import re

from conftest import RACINE

MODULE = "outils/derive_reference.py"
HCL = RACINE + "/nomad/jobs/derive-reference.nomad.hcl"


def test_module_lit_le_clone_du_reconciliateur_pas_le_checkout_de_dev(charger):
    # Même invariant verrouillé que registre-coherence : la vérité DÉPLOYÉE, jamais le checkout de dev divergent.
    mod = charger(MODULE)
    assert mod.REGISTRE == "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"


def test_detection_sur_fenetre_pas_instantane(charger):
    # La sonde de présence est évaluée sur une fenêtre (count_over_time) : une série réelle momentanément périmée ne
    # doit pas compter comme morte (faux positif mesuré le 01/01 : 313 en instantané contre 0 en fenêtre).
    src = open(RACINE + "/" + MODULE, encoding="utf-8").read()
    assert "count_over_time((%s)[%s:%s])" in src
    mod = charger(MODULE)
    assert mod.FENETRE and mod.PAS and mod.FENETRE_S > 0


def test_job_execute_le_module_sans_copie_ni_eval_exec():
    # Le job n'embarque pas la logique (pas de copie -> pas de dérive du détecteur sur lui-même) : il importe le module
    # canonique depuis le clone. Aucun eval/exec (barrière Semgrep py-eval-exec-dynamique).
    hcl = open(HCL, encoding="utf-8").read()
    assert "/home/godadmin/.cache/empire-ia-gitops-tour/outils" in hcl
    assert "import derive_reference" in hcl
    assert "derive_reference.main(" in hcl
    for builtin in ("eval", "exec"):  # construit à l'exécution : aucune sous-chaîne d'appel dans ce fichier
        assert builtin + "(" not in hcl, "le job ne doit contenir aucun " + builtin + "() dynamique"


def test_collecter_ne_garde_que_les_blocs_gates_avec_source(charger):
    mod = charger(MODULE)
    fiches = [
        {"numero": 100, "decision": "décidé", "preuve": {
            "installe": {"source": "count(up{job=\"a\"})"},
            "repond": {"source": "count(up{job=\"a\"})"},
            "travail": {"sloth": [["svc", "slo"]]},            # pas de source -> ignoré
            "canari": {"sans_objet": "module cadencé"},          # pas de source -> ignoré
            "remontee": "1h",                                    # pas un dict -> ignoré
        }},
        {"numero": 101, "decision": "décidé", "retire": "…", "preuve": {  # retiré -> ignoré en entier
            "installe": {"source": "count(up{job=\"b\"})"}}},
        {"numero": 102, "decision": "proposé", "preuve": {               # non « décidé » -> ignoré
            "installe": {"source": "count(up{job=\"c\"})"}}},
    ]
    assert mod.collecter(fiches) == [("100", "installe", "count(up{job=\"a\"})"),
                                     ("100", "repond", "count(up{job=\"a\"})")]


def test_detecter_attrape_la_derive_silencieuse_type_prefect(charger):
    mod = charger(MODULE)
    # Module tenu à 4.5 (PROBATION) dont la source « répond » (palier 4) est MORTE sur la fenêtre = le bug Prefect #348.
    items = [("19", "repond", "count(probe_success{instance=\"http://127.0.0.1:4200/api/health\"})")]
    assert mod.detecter(items, {"19": 4.5}, {items[0][2]: False}) == [("19", "repond")]


def test_detecter_ignore_une_source_vivante_meme_perimee_a_linstant(charger):
    mod = charger(MODULE)
    # conftest-temoin (01/01) : vivante sur la fenêtre même si vide à l'instant T -> jamais signalée.
    items = [("158", "canari", "count(gatus_results_endpoint_success{name=\"conftest-temoin\"})")]
    assert mod.detecter(items, {"158": 5.0}, {items[0][2]: True}) == []


def test_detecter_ignore_un_module_sous_le_palier_non_bati(charger):
    mod = charger(MODULE)
    # Source morte mais module DÉCIDÉ (niveau 1) pas encore bâti : normal, pas une dérive (312 cas du 01/01).
    items = [("2", "installe", "count(gatus_results_endpoint_success{name=\"memoire-hermes\"})")]
    assert mod.detecter(items, {"2": 1.0}, {items[0][2]: False}) == []


def test_detecter_gate_canari_a_4_5(charger):
    mod = charger(MODULE)
    # Le canari garde 5c : exigé dès 4.5 (preuve 4.5 = min(4.5t, 5c)). Un module à 4.5 avec canari mort = dérive.
    items = [("12", "canari", "count(gatus_results_endpoint_success{name=\"ansible-lint-temoin\"})")]
    assert mod.detecter(items, {"12": 4.5}, {items[0][2]: False}) == [("12", "canari")]
    # mais à 4.0 (répond, sous 4.5) le même canari mort n'est pas encore exigé :
    assert mod.detecter(items, {"12": 4.0}, {items[0][2]: False}) == []


def test_detecter_source_inconnue_ne_signale_rien(charger):
    mod = charger(MODULE)
    # Prudence : sans preuve de mort (source jamais évaluée), aucun signal.
    assert mod.detecter([("50", "repond", "count(up{job=\"x\"})")], {"50": 5.0}, {}) == []


def test_relever_sain_zero_morte_et_signale_une_derive(charger):
    mod = charger(MODULE)
    sains = "\n".join(mod.relever([("5", "repond", "count(up{job=\"ok\"})")], {"5": 5.0},
                                  {"count(up{job=\"ok\"})": True}, 1700000000))
    assert "empire_reference_mortes 0" in sains
    assert "empire_reference_morte{" not in sains  # aucune série quand tout va bien
    drift = "\n".join(mod.relever([("19", "repond", "count(probe_success{instance=\"x\"})")], {"19": 4.5},
                                  {"count(probe_success{instance=\"x\"})": False}, 1700000000))
    assert "empire_reference_mortes 1" in drift
    assert 'empire_reference_morte{numero="19",niveau="repond"} 1' in drift
