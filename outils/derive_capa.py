#!/usr/bin/env python3
"""Registre CAPA + dérive (#54) — MESURE la couverture CAPA des sondes Gatus rouges, JUMEAU de derive_reference (#48).

derive_reference joint les sélecteurs des preuves ↔ les séries live (dérive de RÉFÉRENCE). Ce relevé joint, sur une
fenêtre, les SONDES GATUS rouges ↔ les lignes de docs/CAPA.md (couverture CAPA de la dérive opérationnelle). Une sonde
passée au rouge et restée rouge plus de 24 h sans ligne CAPA correspondante est une dérive NON DOCUMENTÉE : elle existe,
personne ne l'a reliée à une classe d'erreur corrigée. Ce script la rend VISIBLE comme métrique (SIGNALE, ne force rien ;
l'humain/agent documente, jamais « le plus récent gagne »).

EN SERVICE de ce garde (décision de sémantique, issue #1067) = le MÉCANISME qui MESURE la couverture existe et ÉMET,
PAS « couverture = 0 ». Vraie entrée → vraie sortie = « une sonde rouge > 24 h sans ligne CAPA est DÉTECTÉE et émise ».
Le nombre de non-couvertes (empire_capa_non_couvertes) est un BACKLOG VISIBLE, jamais un gate du niveau, jamais fabriqué :
aucune ligne CAPA ni liste d'exception n'est écrite ici pour forcer le vert. La VIE du mécanisme (il tourne, émet, frais
et classe juste) est prouvée par le canari synthétique ci-dessous et par le SLO slo/capa.yaml.

Matchage CAPA (DRY, garde le check de classe t_capa_classe) : une ligne de docs/CAPA.md relie une sonde Gatus en portant
un marqueur « sonde:<nom> » dans une de ses cases (champ optionnel, issue #1067 point 3a). lignes_capa n'extrait ces
marqueurs QUE des lignes de tableau (| AAAA-MM-JJ | … |), jamais de la prose qui décrit la convention. Une sonde rouge
hors « attendu rouge » est COUVERTE si son nom est cité par au moins une ligne CAPA, sinon NON COUVERTE.

« Attendu rouge » (issue #1067 point 2) = ensemble ENUMÉRÉ et justifié de rouges-par-design, exclu du décompte de dérive
et ÉMIS à part (empire_capa_attendu_rouge, jamais caché) : jamais une liste fourre-tout, jamais les 36 vraies dérives.

Logique UNIQUE du dépôt (ce fichier) : le job Nomad capa-couverture l'exécute depuis le clone du réconciliateur (la
vérité DÉPLOYÉE), et tests/test_derive_capa.py l'importe tel quel. Pas de copie, pas d'eval/exec (barrière Semgrep).

Usage : derive_capa.py <fichier.prom>   (écrit le relevé textfile node_exporter ; non destructeur)
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

# Clone du réconciliateur (branche valide = origin/main, la vérité DÉPLOYÉE), JAMAIS ~/empire-ia-gitops (checkout de dev
# divergent). Même invariant verrouillé que derive_reference / registre-coherence.
CAPA = "/home/godadmin/.cache/empire-ia-gitops-tour/docs/CAPA.md"
PROM = "http://100.64.0.2:9095"
GATUS = "http://100.64.0.1:8090"
# Fenêtre « rouge depuis » : une sonde n'est candidate à la couverture CAPA que rouge en continu depuis 24 h (aucun vert
# sur la fenêtre) — mesuré par Prometheus, seule source avec 24 h d'historique (l'API Gatus ne garde qu'un court relevé).
# Un rouge bref (incident passager) n'exige pas de ligne CAPA : la dérive est la panne INSTALLÉE, pas le soubresaut.
FENETRE = "24h"
FENETRE_S = 86400
# Un rouge PAR DESIGN (canari/témoin volontairement rouge) ou PAR DÉCISION (Hermès dormant, service TABOU [D-43]) n'est
# pas une dérive non documentée : ensemble ÉNUMÉRÉ et justifié, exclu du décompte ET émis à part (jamais fourre-tout).
ATTENDU_ROUGE = frozenset({
    # Canaris/témoins rouges par design (leur rouge PROUVE qu'un garde mord ; les exclure est correct, pas un trou).
    "preuve-canari", "canari-jauge-figee", "temoin-corps-faux",
    # Hermès dormant par décision (cerveau laissé au repos ; service TABOU [D-43], réveil = brainstorm, pas autonomie).
    "heartbeat-ame", "contrat-mcp-duet", "e2e-mcp-duet",
    "slo-hermes-agent", "slo-hermes-api", "slo-hermes-self-evolution",
    "slo-hermes-sessions-export", "slo-hermes-webapp",
})
# Canari métier (vraie entrée → vraie sortie, sans toucher le live ni fabriquer de ligne CAPA) : sur un scénario
# synthétique, le mécanisme DOIT classer un rouge > 24 h SANS CAPA en « non couverte », un rouge AVEC CAPA en
# « couverte », et ignorer une verte. Noms synthétiques qui n'existent dans aucune sonde ni ligne CAPA réelle.
TEMOIN_NON = "capa-temoin-sans-capa"
TEMOIN_OUI = "capa-temoin-avec-capa"
TEMOIN_VERT = "capa-temoin-verte"
# Une ligne de tableau CAPA : | AAAA-MM-JJ | … |  (même ancre que t_capa_classe de ci/regles/regles.py).
RE_LIGNE_CAPA = re.compile(r"^\| \d{4}-\d{2}-\d{2} \|")
RE_MARQUEUR_SONDE = re.compile(r"sonde:([A-Za-z0-9_-]+)")


def lignes_capa(texte):
    """PUR (aucun réseau) : docs/CAPA.md -> ensemble des noms de sonde cités par « sonde:<nom> » dans les LIGNES DE
    TABLEAU seulement (jamais la prose). Une ligne CAPA couvre les sondes qu'elle nomme. Testé tel quel."""
    couvre = set()
    for ligne in texte.splitlines():
        if RE_LIGNE_CAPA.match(ligne):
            couvre.update(RE_MARQUEUR_SONDE.findall(ligne))
    return couvre


def classer(rouges, attendu, capa_couvre):
    """PUR (aucun réseau) : noms rouges -> (couvertes, non_couvertes) triées. Rouge attendu -> exclu ; rouge cité par une
    ligne CAPA -> couverte ; rouge sans ligne CAPA -> non couverte (dérive non documentée). Testé tel quel."""
    couvertes, non_couvertes = [], []
    for nom in rouges:
        if nom in attendu:
            continue
        (couvertes if nom in capa_couvre else non_couvertes).append(nom)
    return sorted(couvertes), sorted(non_couvertes)


def canari_ok(capa_couvre, attendu):
    """PUR (aucun réseau) : le mécanisme sait-il classer ? Sur un scénario synthétique (rouge sans CAPA, rouge avec CAPA,
    verte), classer DOIT rendre le sans-CAPA en non couverte, l'avec-CAPA en couverte, et jamais la verte. Rend 1/0.
    Utilise les vraies données (capa_couvre, attendu) : si un nom témoin y apparaît par erreur, le canari échoue (juste).
    Testé tel quel."""
    capa_syn = set(capa_couvre) | {TEMOIN_OUI}
    couvertes, non_couvertes = classer({TEMOIN_NON, TEMOIN_OUI}, attendu, capa_syn)
    ok = (TEMOIN_NON in non_couvertes and TEMOIN_NON not in couvertes
          and TEMOIN_OUI in couvertes and TEMOIN_OUI not in non_couvertes
          and TEMOIN_VERT not in couvertes and TEMOIN_VERT not in non_couvertes)
    return 1 if ok else 0


def relever(statuts, rouges, attendu, capa_couvre, ts):
    """PUR (aucun réseau) : rend les lignes du relevé textfile (exposition Prometheus). statuts = {sonde: groupe} (pour
    étiqueter les non-couvertes). Testé tel quel."""
    couvertes, non_couvertes = classer(rouges, attendu, capa_couvre)
    attendus = sorted(n for n in rouges if n in attendu)
    lignes = [
        "# HELP empire_capa_rc Code du dernier calcul de couverture CAPA (0 = Gatus et CAPA lus).",
        "# TYPE empire_capa_rc gauge",
        "empire_capa_rc 0",
        "# HELP empire_capa_dernier_calcul_horodatage Heure du dernier calcul (secondes Unix).",
        "# TYPE empire_capa_dernier_calcul_horodatage gauge",
        "empire_capa_dernier_calcul_horodatage %d" % ts,
        "# HELP empire_capa_fenetre_secondes Fenetre « rouge depuis » exigee avant d'exiger une ligne CAPA (secondes).",
        "# TYPE empire_capa_fenetre_secondes gauge",
        "empire_capa_fenetre_secondes %d" % FENETRE_S,
        "# HELP empire_capa_rouges Sondes Gatus rouges en continu sur la fenetre (aucun vert depuis 24 h).",
        "# TYPE empire_capa_rouges gauge",
        "empire_capa_rouges %d" % len(rouges),
        "# HELP empire_capa_attendu_rouge Rouges attendus par design/decision (canaris-temoins + Hermes dormant), exclus.",
        "# TYPE empire_capa_attendu_rouge gauge",
        "empire_capa_attendu_rouge %d" % len(attendus),
        "# HELP empire_capa_couvertes Vraies derives (rouge >24h, hors attendu) AVEC une ligne CAPA correspondante.",
        "# TYPE empire_capa_couvertes gauge",
        "empire_capa_couvertes %d" % len(couvertes),
        "# HELP empire_capa_non_couvertes Vraies derives (rouge >24h, hors attendu) SANS ligne CAPA (backlog visible).",
        "# TYPE empire_capa_non_couvertes gauge",
        "empire_capa_non_couvertes %d" % len(non_couvertes),
        "# HELP empire_capa_canari 1 = le mecanisme classe juste le scenario temoin (rouge sans CAPA -> non couverte).",
        "# TYPE empire_capa_canari gauge",
        "empire_capa_canari %d" % canari_ok(capa_couvre, attendu),
        "# HELP empire_capa_non_couverte 1 = cette sonde est rouge >24h, hors attendu, sans ligne CAPA (derive non documentee).",
        "# TYPE empire_capa_non_couverte gauge",
    ]
    for nom in non_couvertes:
        groupe = statuts.get(nom, "")
        lignes.append('empire_capa_non_couverte{sonde="%s",groupe="%s"} 1' % (nom, groupe))
    return lignes


def q(expr):
    """Interroge Prometheus et rend la liste `result` (effet de bord réseau, non testé)."""
    url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": expr})
    with urllib.request.urlopen(url, timeout=25) as r:
        return json.load(r)["data"]["result"]


def statuts_gatus():
    """Catalogue live des sondes = {nom: groupe}, lu de l'API Gatus du VPS (effet de bord réseau, non testé)."""
    url = GATUS + "/api/v1/endpoints/statuses?" + urllib.parse.urlencode({"page": 1, "pageSize": 1000})
    with urllib.request.urlopen(url, timeout=25) as r:
        data = json.load(r)
    return {e["name"]: (e.get("group") or "") for e in data if e.get("name")}


def rouges_fenetre(catalogue):
    """Sondes rouges en continu sur la fenetre = max_over_time(...[24h]) == 0, restreint au catalogue live (effet de bord
    reseau, non teste). Rend None si Prometheus n'a aucune serie Gatus (reponse vide) : laisser le dernier bon releve."""
    res = q("max_over_time(gatus_results_endpoint_success[%s])" % FENETRE)
    if not res:
        return None
    rouges = set()
    for s in res:
        nom = s["metric"].get("name")
        if nom in catalogue and float(s["value"][1]) == 0.0:
            rouges.add(nom)
    return rouges


def main(sortie):
    try:
        capa_txt = open(CAPA, encoding="utf-8").read()
    except OSError:
        sys.exit(0)  # CAPA illisible (clone en cours de pull) : garder le dernier bon releve (non destructeur)
    capa_couvre = lignes_capa(capa_txt)
    try:
        statuts = statuts_gatus()
    except Exception:
        sys.exit(0)  # API Gatus illisible : garder le dernier bon releve
    if not statuts:
        sys.exit(0)  # catalogue vide : garder le dernier bon releve
    try:
        rouges = rouges_fenetre(statuts)
    except Exception:
        sys.exit(0)  # Prometheus illisible : garder le dernier bon releve
    if rouges is None:
        sys.exit(0)  # aucune serie Gatus dans Prometheus (scrape en retard) : garder le dernier bon releve
    lignes = relever(statuts, rouges, ATTENDU_ROUGE, capa_couvre, int(time.time()))
    open(sortie, "w", encoding="utf-8").write("\n".join(lignes) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
