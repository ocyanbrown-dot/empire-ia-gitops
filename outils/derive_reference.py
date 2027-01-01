#!/usr/bin/env python3
"""Détecteur de dérive de RÉFÉRENCE — jumeau de registre-coherence (#48) à la granularité sélecteur.

Principe : la seule vérité est le système lui-même. Le registre (docs/SLO_MODULES.json) cite, dans le champ « source »
de chaque bloc de preuve, une sonde de présence PromQL. Quand une adresse/série change (découplage #1027) et qu'une
fiche garde l'ancienne, la source ne matche plus aucune série live : la preuve devient ILLISIBLE (charte règle 3 :
série absente ne monte ni ne tombe), le module GARDE son niveau, ModuleDescend ne part PAS, aucune alerte — la classe
de panne SILENCIEUSE du bug Prefect #19/#348. Ce script la rend visible : il SIGNALE (l'humain/agent tranche le sens,
jamais « le plus récent gagne »), il ne force rien.

Logique unique du dépôt (ce fichier) : le job Nomad derive-reference l'exécute depuis le clone du réconciliateur
(la vérité DÉPLOYÉE), et tests/test_derive_reference.py l'importe tel quel. Pas de copie embarquée, donc pas de dérive
de référence sur le détecteur lui-même.

Usage : derive_reference.py <fichier.prom>   (écrit le relevé textfile node_exporter ; non destructeur)
"""
import json
import sys
import time
import urllib.parse
import urllib.request

# Clone du réconciliateur (branche valide = origin/main, la vérité DÉPLOYÉE), JAMAIS ~/empire-ia-gitops (checkout de
# dev divergent). Même invariant verrouillé que registre-coherence (tests/test_registre_coherence_source.py).
REGISTRE = "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"
PROM = "http://100.64.0.2:9095"
# Fenêtre de repli : une source est MORTE seulement si elle ne matche AUCUNE série à AUCUN pas de la fenêtre (vraie
# dérive structurelle), jamais sur un simple « vide à l'instant T » (série réelle momentanément périmée : canari à
# faible cadence, gatus VPS stale). Mesuré le 01/01 : instantané = 313 faux positifs.
# Pas de 1 min : un rechargement de Gatus efface les battements poussés ; conftest-temoin n'a été lisible que 4 min le
# 01/01 à 18:42Z, et un pas de 10 min l'a manqué (fausse ReferenceMorte, module 158). Fenêtre de 7 h : l'écart de 6 h
# entre deux canaris, plus une marge. Testé par tests/test_derive_reference_battement_court.py.
FENETRE = "7h"
PAS = "1m"
FENETRE_S = 25200
# Palier gardé par chaque bloc de preuve (charte regles_niveaux) : la source n'est exigée lisible que si le module tient
# déjà ce palier. Sous le palier (module DÉCIDÉ=1 pas encore bâti) une source morte est NORMALE, pas une dérive.
GATE = {"installe": 2.0, "demarre": 3.0, "repond": 4.0, "canari": 4.5}


def collecter(mods):
    """PUR (aucun réseau) : fiches -> [(numero, bloc, source)] des blocs de preuve gatés citant une source."""
    items = []
    for m in mods:
        if m.get("decision") != "décidé" or "retire" in m:
            continue
        for bloc, v in (m.get("preuve") or {}).items():
            if bloc in GATE and isinstance(v, dict) and "source" in v:
                items.append((str(m["numero"]), bloc, v["source"]))
    return items


def detecter(items, niveau, vivante):
    """PUR (aucun réseau) : items, niveau {numero: float}, vivante {source: bool} -> [(numero, bloc)] des dérives :
    source morte sur la fenêtre ET module tenu au palier du bloc ou au-dessus. Source inconnue -> supposée vivante
    (prudence : jamais de signal sans preuve de mort). Testé tel quel."""
    drift = []
    for num, bloc, src in items:
        if vivante.get(src, True):
            continue
        nv = niveau.get(num)
        if nv is not None and nv >= GATE[bloc]:
            drift.append((num, bloc))
    return drift


def relever(items, niveau, vivante, ts):
    """PUR (aucun réseau) : rend les lignes du relevé textfile (exposition Prometheus). Testé tel quel."""
    drift = detecter(items, niveau, vivante)
    lignes = [
        "# HELP empire_reference_rc Code du dernier calcul de derive de reference (0 = registre et live lus).",
        "# TYPE empire_reference_rc gauge",
        "empire_reference_rc 0",
        "# HELP empire_reference_dernier_calcul_horodatage Heure du dernier calcul (secondes Unix).",
        "# TYPE empire_reference_dernier_calcul_horodatage gauge",
        "empire_reference_dernier_calcul_horodatage %d" % ts,
        "# HELP empire_reference_fenetre_secondes Fenetre de repli de la sonde de presence (secondes).",
        "# TYPE empire_reference_fenetre_secondes gauge",
        "empire_reference_fenetre_secondes %d" % FENETRE_S,
        "# HELP empire_reference_sources Sources distinctes evaluees (champ source des blocs de preuve gates).",
        "# TYPE empire_reference_sources gauge",
        "empire_reference_sources %d" % len(set(s for _, _, s in items)),
        "# HELP empire_reference_blocs Blocs de preuve gates citant une source.",
        "# TYPE empire_reference_blocs gauge",
        "empire_reference_blocs %d" % len(items),
        "# HELP empire_reference_mortes References mortes silencieuses (source morte sur la fenetre ET palier tenu).",
        "# TYPE empire_reference_mortes gauge",
        "empire_reference_mortes %d" % len(drift),
        "# HELP empire_reference_morte 1 = la source de ce bloc de preuve ne matche aucune serie live sur la fenetre, le module gardant ce palier (derive de reference silencieuse, classe #348).",
        "# TYPE empire_reference_morte gauge",
    ]
    for num, bloc in sorted(drift, key=lambda t: (int(t[0]) if t[0].isdigit() else 1 << 30, t[1])):
        lignes.append('empire_reference_morte{numero="%s",niveau="%s"} 1' % (num, bloc))
    return lignes


def q(expr):
    """Interroge Prometheus et rend la liste `result` (effet de bord réseau, non testé)."""
    url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": expr})
    with urllib.request.urlopen(url, timeout=25) as r:
        return json.load(r)["data"]["result"]


def main(sortie):
    try:
        mods = json.load(open(REGISTRE, encoding="utf-8"))["modules"]
    except Exception:
        sys.exit(0)  # registre illisible : garder le dernier bon releve (non destructeur, patron Trivy #114)
    items = collecter(mods)
    try:
        niveau = {s["metric"].get("numero"): float(s["value"][1]) for s in q("empire:module:niveau")}
    except Exception:
        sys.exit(0)  # Prometheus illisible : garder le dernier bon releve
    if not items or not niveau:
        sys.exit(0)  # reponse vide (scrape rate / clone en cours de pull) : garder le dernier bon releve
    vivante = {}
    try:
        for src in sorted(set(s for _, _, s in items)):
            vivante[src] = len(q("count_over_time((%s)[%s:%s])" % (src, FENETRE, PAS))) > 0
    except Exception:
        sys.exit(0)  # une evaluation a echoue (Prometheus) : ne pas ecrire un releve partiel
    lignes = relever(items, niveau, vivante, int(time.time()))
    open(sortie, "w", encoding="utf-8").write("\n".join(lignes) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
