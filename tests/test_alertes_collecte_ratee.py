"""Socle point 6 (les alertes), issue #614 : une seule collecte de Gatus ratée (30 s, 19/12 18:33:30Z et 19:55:00Z)
faisait tomber Gatus (28) et ntfy (74) de EN SERVICE à DÉCIDÉ, parce que leurs preuves lisaient la mesure de l'instant.
Alertmanager (358) avait les mêmes sources instantanées. Rouge sur main : preuves sur up, gatus_results_endpoint_success
ou probe_success sans fenêtre. Le calcul lui-même est testé par promtool (outils/tests_prometheus/niveaux.yml)."""
import json
import re

from conftest import RACINE

INSTANTANEES = ("up{", "gatus_results_endpoint_success{", "probe_success{")
FENETRE = re.compile(r"(max|last)_over_time\(([a-z_]+\{[^}]*\})\[(90s|6m)\]\)")


def _fiches():
    with open(RACINE + "/docs/SLO_MODULES.json", encoding="utf-8") as f:
        return {m["numero"]: m for m in json.load(f)["modules"]}


def test_une_collecte_ratee_ne_fait_pas_descendre_les_alertes():
    fiches = _fiches()
    for n in (28, 74, 358):
        preuve = fiches[n]["preuve"]
        for etape in ("installe", "demarre", "repond", "canari"):
            for champ in ("promql", "source"):
                expr = preuve[etape].get(champ)
                if not expr:
                    continue
                reste = FENETRE.sub("", expr)
                for m in INSTANTANEES:
                    if etape == "canari" and champ == "promql" and m == "probe_success{":
                        continue  # déjà lu sur 1 h (max_over_time[1h])
                    assert m not in reste, "fiche %s, %s.%s lit %s à l'instant : %s" % (n, etape, champ, m, expr)


def test_canari_ntfy_lu_sur_plus_que_sa_cadence_de_collecte():
    """Issue #627 (régression de #617) : le job canari-ntfy est collecté toutes les 5 min ; une source lue sur 90 s
    n'existe que 90 s sur 5 min, la preuve 5c devient absente et ntfy reste sous EN SERVICE. Fenêtre > 5 min exigée."""
    source = _fiches()[74]["preuve"]["canari"]["source"]
    m = re.search(r'_over_time\(probe_success\{job="canari-ntfy"\}\[(\d+)([sm])\]\)', source)
    assert m, source
    secondes = int(m.group(1)) * (60 if m.group(2) == "m" else 1)
    assert secondes > 300, "fenêtre de %d s pour une collecte de 5 min : %s" % (secondes, source)
