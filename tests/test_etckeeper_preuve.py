#!/usr/bin/env python3
"""Preuve rouge-vert pour etckeeper (module 17, issue #460).

Rouge sur main (le bloc etckeeper n'existe nulle part), vert sur la tête. On vérifie que la preuve de TRAVAIL
d'etckeeper est câblée de bout en bout et de façon cohérente : les deux mêmes noms de sonde
(etckeeper-commit-vps, etckeeper-commit-tour) sont poussés par preuves.sh, déclarés une seule fois dans le group
battements (un doublon name+group fait paniquer Gatus), mesurés par slo/etckeeper.yaml, déclarés dans verite_slo et
attestés par la fiche 17. La preuve mesure le travail (etckeeper.service fini en « success » il y a moins de 26 h, lu
sans privilège par « systemctl show » car /etc/.git est en 0700 root), pas une liveness, et respecte la charte
(travail = objectif Sloth, jamais de =~, repond non « sans objet »)."""
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SONDES = {"etckeeper-commit-vps", "etckeeper-commit-tour"}
PREUVES = "roles/gatus_preuves/templates/preuves.sh.j2"
LOT9B = "roles/gatus_preuves/templates/50-lot9b.yaml.j2"
SLO = "slo/etckeeper.yaml"
FICHES = "docs/SLO_MODULES.json"
DEFAUTS = "roles/verite/defaults/main.yml"


def lire(rel):
    return (RACINE / rel).read_text(encoding="utf-8")


def test_preuves_sh_pousse_le_travail_des_deux_machines():
    t = lire(PREUVES)
    assert "P etckeeper-commit-vps" in t
    assert "P etckeeper-commit-tour" in t
    # le travail, pas une liveness : etckeeper.service fini en « success » il y a moins de 26 h (93600 s)
    assert "systemctl show etckeeper.service" in t
    assert "Result" in t and "success" in t
    assert "93600" in t


def test_50lot9b_declare_les_sondes_une_fois_en_battements():
    t = lire(LOT9B)
    for nom in SONDES:
        lignes = [l for l in t.splitlines() if re.search(r"name:\s*%s\b" % re.escape(nom), l)]
        assert len(lignes) == 1, "%s doit être déclarée une seule fois (doublon name+group = panique Gatus)" % nom
        assert "group: battements" in lignes[0], "%s doit être dans le group battements (gatus_pointer y poste)" % nom


def test_slo_etckeeper_mesure_le_min_des_deux():
    t = lire(SLO)
    assert "service: etckeeper" in t
    assert "name: etckeeper-travail" in t
    for nom in SONDES:
        assert nom in t
    assert "page_alert" in t


def test_verite_slo_contient_etckeeper():
    t = lire(DEFAUTS)
    bloc = t[t.index("verite_slo:"):]
    assert re.search(r"[,\s\[]etckeeper[,\s\]]", bloc), "etckeeper absent de verite_slo (Sloth ne chargerait pas l'objectif)"


def test_fiche17_preuve_de_travail_conforme_a_la_charte():
    fiche = next(m for m in json.loads(lire(FICHES))["modules"] if m.get("numero") == 17)
    p = fiche["preuve"]
    assert p["travail"] == {"sloth": [["etckeeper", "etckeeper-travail"]]}, "travail doit être l'objectif Sloth"
    assert p.get("copies") == 2
    txt = json.dumps(p, ensure_ascii=False)
    assert "=~" not in txt, "règle 9 : la preuve ne se trouve jamais par ressemblance de nom (=~)"
    for nom in SONDES:
        assert nom in txt
    assert "sans_objet" not in p["repond"], "repond doit mesurer, pas être « sans objet »"


def test_memes_noms_de_sonde_partout():
    def noms(rel):
        return {n for n in SONDES if n in lire(rel)}
    assert noms(PREUVES) == noms(LOT9B) == noms(SLO) == noms(FICHES) == SONDES, \
        "les quatre fichiers doivent citer exactement les deux mêmes noms de sonde (sinon la preuve est cassée)"
