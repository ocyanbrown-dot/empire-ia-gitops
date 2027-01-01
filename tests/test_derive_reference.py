"""Module 48 — jumeau registre-coherence à la granularité RÉFÉRENCE : derive-reference SIGNALE la dérive de référence
silencieuse. Un sélecteur cité dans le champ « source » d'un bloc de preuve (docs/SLO_MODULES.json) qui ne matche plus
AUCUNE série live, alors que le module tient déjà le palier que ce bloc garde, est la classe de panne silencieuse du
découplage #1027/#348 (Prefect) : preuve illisible -> niveau gardé -> ni descente ni alerte -> invisible.

La logique de détection vit UNE seule fois, embarquée dans nomad/jobs/derive-reference.nomad.hcl (patron des jobs de
relevé : registre-coherence, derive-nomad). Ce test l'en extrait et exerce ses fonctions PURES (collecter, detecter)
avec des entrées synthétiques — aucun réseau. Invariant rouge-vert : ROUGE sur la base (le job n'existe pas encore),
VERT sur la tête. Le cas Prefect est le scénario qui DOIT être attrapé ; le cas « source vivante mais périmée à
l'instant T » (conftest-temoin, 01/01) est le faux positif qui NE doit PAS l'être (d'où la fenêtre, pas l'instant)."""
import re
import types

from conftest import RACINE

HCL = RACINE + "/nomad/jobs/derive-reference.nomad.hcl"


def _embed():
    """Charge le script embarqué du job (source unique de vérité) comme module, sans lancer son main()."""
    texte = open(HCL, encoding="utf-8").read()
    m = re.search(r"data\s*=\s*<<PYEOF\n(.*?)\nPYEOF", texte, re.S)
    assert m, "bloc python embarqué (<<PYEOF ... PYEOF) introuvable dans le HCL"
    mod = types.ModuleType("derive_reference_embed")  # __name__ != __main__ : main() ne s'exécute pas
    exec(compile(m.group(1), "<derive-reference-embed>", "exec"), mod.__dict__)
    return mod


def test_lit_le_clone_du_reconciliateur_pas_le_checkout_de_dev():
    # Même invariant verrouillé que registre-coherence : la vérité DÉPLOYÉE, jamais le checkout de dev divergent.
    src = open(HCL, encoding="utf-8").read()
    m = re.search(r'^\s*REGISTRE\s*=\s*"([^"]+)"', src, re.M)
    assert m and m.group(1) == "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"
    assert "/home/godadmin/empire-ia-gitops/docs/" not in src


def test_detection_sur_fenetre_pas_instantane():
    # La sonde de présence est évaluée sur une fenêtre (count_over_time) : une série réelle momentanément périmée ne
    # doit pas compter comme morte (faux positif mesuré le 01/01 : 313 en instantané contre 0 en fenêtre).
    src = open(HCL, encoding="utf-8").read()
    assert "count_over_time((%s)[%s:%s])" in src


def test_collecter_ne_garde_que_les_blocs_gates_avec_source():
    mod = _embed()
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
    items = mod.collecter(fiches)
    assert items == [("100", "installe", "count(up{job=\"a\"})"),
                     ("100", "repond", "count(up{job=\"a\"})")]


def test_detecter_attrape_la_derive_silencieuse_type_prefect():
    mod = _embed()
    # Module tenu à 4.5 (PROBATION) dont la source « répond » (palier 4) est MORTE sur la fenêtre = le bug Prefect #348.
    items = [("19", "repond", "count(probe_success{instance=\"http://127.0.0.1:4200/api/health\"})")]
    niveau = {"19": 4.5}
    vivante = {items[0][2]: False}  # morte sur toute la fenêtre
    assert mod.detecter(items, niveau, vivante) == [("19", "repond")]


def test_detecter_ignore_une_source_vivante_meme_perimee_a_linstant():
    mod = _embed()
    # conftest-temoin (01/01) : vivante sur la fenêtre même si vide à l'instant T -> jamais signalée.
    items = [("158", "canari", "count(gatus_results_endpoint_success{name=\"conftest-temoin\"})")]
    assert mod.detecter(items, {"158": 5.0}, {items[0][2]: True}) == []


def test_detecter_ignore_un_module_sous_le_palier_non_bati():
    mod = _embed()
    # Source morte mais module DÉCIDÉ (niveau 1) pas encore bâti : normal, pas une dérive (312 cas du 01/01).
    items = [("2", "installe", "count(gatus_results_endpoint_success{name=\"memoire-hermes\"})")]
    assert mod.detecter(items, {"2": 1.0}, {items[0][2]: False}) == []


def test_detecter_gate_canari_a_4_5():
    mod = _embed()
    # Le canari garde 5c : exigé dès 4.5 (preuve 4.5 = min(4.5t, 5c)). Un module à 4.5 avec canari mort = dérive.
    items = [("12", "canari", "count(gatus_results_endpoint_success{name=\"ansible-lint-temoin\"})")]
    assert mod.detecter(items, {"12": 4.5}, {items[0][2]: False}) == [("12", "canari")]
    # mais à 4.0 (répond, sous 4.5) le même canari mort n'est pas encore exigé :
    assert mod.detecter(items, {"12": 4.0}, {items[0][2]: False}) == []


def test_detecter_source_inconnue_ne_signale_rien():
    mod = _embed()
    # Prudence : sans preuve de mort (source jamais évaluée), aucun signal.
    items = [("50", "repond", "count(up{job=\"x\"})")]
    assert mod.detecter(items, {"50": 5.0}, {}) == []
