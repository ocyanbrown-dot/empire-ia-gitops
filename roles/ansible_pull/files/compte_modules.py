#!/usr/bin/env python3
"""Compte des modules en service, écrit après chaque passage d'ansible-pull (Ocyan 17/12 13:20 UTC : « l'installation
complète de tous les modules AU COMPLET », compte à chaque passage).

Colle seulement : la vérité vient de Gatus (TwiN/gatus, une sonde par module, « vivant ET a produit »). Écrit
~/empire-ia/etat/compte_modules.txt (EN SERVICE / PAS EN SERVICE, une ligne par sonde, groupées) et compte_modules.json ;
envoie le compte sur ntfy quand il change (même configuration que la garde GLM : ~/.config/empire/ntfy.env).

  compte_modules.py            un relevé
  compte_modules.py --tester   essai sans réseau ; imprime COMPTE_OK
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
GATUS = "http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000"
NTFY_ENV = os.path.join(HOME, ".config/empire/ntfy.env")


def lire_gatus():
    with urllib.request.urlopen(GATUS, timeout=15) as r:
        return json.load(r)


def lire_quota():
    """Phrase du quota Ghost écrite chaque minute par garde_ghost.py (etat/ghost_quota.json) ; {} si absente."""
    try:
        return json.load(open(os.path.join(ETAT, "ghost_quota.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def cause_429(quota):
    """Un 429 renvoyé par la passerelle (agentgateway, 5798) vient de Ghost : quota, pas panne (FOCUS, 17/12 16:09)."""
    if quota.get("epuise") and quota.get("message"):
        return quota["message"]
    pct = (quota.get("semaine") or {}).get("pct")
    return "429 de Ghost, quota hebdo %s : pas épuisé, autre limite (débit ?)" % ("à %.0f %%" % pct if pct is not None else "illisible")


def classer(sondes, quota=None):
    """Rend (en_service, pas_en_service) : listes de (groupe, nom, cause)."""
    oui, non = [], []
    quota = lire_quota() if quota is None else quota
    for e in sondes:
        res = e.get("results") or []
        dernier = res[-1] if res else {}
        ligne = (e.get("group") or "-", e.get("name") or e.get("key"), "")
        if dernier.get("success"):
            oui.append(ligne)
        else:
            erreurs = dernier.get("errors") or []
            cause = "; ".join(erreurs)[:140] if erreurs else ("aucun résultat encore" if not res else "condition fausse")
            if dernier.get("status") == 429:
                cause = cause_429(quota)
            non.append(ligne[:2] + (cause,))
    return sorted(oui), sorted(non)


def texte(quand, oui, non):
    # 17/12 14:15 : une sonde verte veut dire RÉPOND (niveau 4), pas EN SERVICE (niveau 5, voir vrai_compte.txt).
    lignes = ["SONDES GATUS (relevé %s après le passage d'ansible-pull). Vert = RÉPOND, pas EN SERVICE : voir vrai_compte.txt" % quand,
              "%d sondes vertes sur %d ; %d rouges" % (len(oui), len(oui) + len(non), len(non)), ""]
    for g, n, c in non:
        lignes.append("ROUGE  %-12s %-34s %s" % (g, n, c))
    lignes.append("")
    for g, n, _ in oui:
        lignes.append("VERTE  %-12s %s" % (g, n))
    return "\n".join(lignes) + "\n"


def env(p):
    out = {}
    try:
        for ligne in open(p, encoding="utf-8"):
            if "=" in ligne and not ligne.lstrip().startswith("#"):
                k, v = ligne.strip().split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return out


def ntfy(titre, corps):
    e = env(NTFY_ENV)
    url = (e.get("NTFY_LOCAL") or e.get("NTFY_URL") or "").rstrip("/")
    if not url or not e.get("NTFY_TOPIC"):
        return "ntfy non configuré"
    rq = urllib.request.Request("%s/%s" % (url, e["NTFY_TOPIC"]), data=corps.encode(), method="POST",
                                headers={"Title": titre.encode("utf-8").decode("latin-1", "replace"), "Tags": "bar_chart"})
    if e.get("NTFY_USER"):
        rq.add_header("Authorization", "Basic " + base64.b64encode(("%s:%s" % (e["NTFY_USER"], e.get("NTFY_PASS", ""))).encode()).decode())
    try:
        urllib.request.urlopen(rq, timeout=10).read()
        return "envoyée"
    except Exception as x:
        return "échec %s" % type(x).__name__


def releve():
    quand = time.strftime("%d/%m %H:%M")
    os.makedirs(ETAT, exist_ok=True)
    try:
        oui, non = classer(lire_gatus())
    except Exception as e:
        with open(os.path.join(ETAT, "compte_modules.txt"), "w", encoding="utf-8") as f:
            f.write("COMPTE DES MODULES : Gatus illisible à %s (%s)\n" % (quand, type(e).__name__))
        print("COMPTE Gatus illisible : %s" % e)
        return 1
    chemin_j = os.path.join(ETAT, "compte_modules.json")
    avant = None
    try:
        avant = json.load(open(chemin_j, encoding="utf-8")).get("pas_en_service")
    except (OSError, ValueError):
        pass
    for nom, contenu in (("compte_modules.txt", texte(quand, oui, non)),
                         ("compte_modules.json", json.dumps({"quand": quand, "en_service": len(oui), "total": len(oui) + len(non),
                                                             "pas_en_service": [n for _, n, _ in non]}, ensure_ascii=False) + "\n")):
        with open(os.path.join(ETAT, nom + ".tmp"), "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(os.path.join(ETAT, nom + ".tmp"), os.path.join(ETAT, nom))
    envoi = "inchangé"
    if avant is None or sorted(avant) != sorted(n for _, n, _ in non):
        envoi = ntfy("Sondes : %d vertes sur %d" % (len(oui), len(oui) + len(non)),
                     "Rouges : " + (", ".join(n for _, n, _ in non) or "aucune"))
    print("COMPTE %d/%d sondes vertes ; ntfy %s" % (len(oui), len(oui) + len(non), envoi))
    try:
        # Charte v2 : recopie de Prometheus, plus aucun niveau calculé ici (Ocyan 19/12 17:44Z, [R-22]).
        vc = vrai_compte_prometheus()
        with open(os.path.join(ETAT, "vrai_compte.txt.tmp"), "w", encoding="utf-8") as f:
            f.write(vc)
        os.replace(os.path.join(ETAT, "vrai_compte.txt.tmp"), os.path.join(ETAT, "vrai_compte.txt"))
        print(vc.splitlines()[1])
    except (OSError, ValueError) as x:
        print("VRAI COMPTE impossible : %s" % x)
    # Pièces maison retirées : remplacées ou TROU (docs/RAPPELS.md, Ocyan 17/12 15:41), même relevé Gatus.
    try:
        import suivi_pieces
        sondes = lire_gatus()
        vert = {(e.get("name") or e.get("key")): bool((e.get("results") or [{}])[-1].get("success")) for e in sondes}
        slo = json.load(open(os.path.join(ETAT, "slo_modules.json"), encoding="utf-8"))
        print(suivi_pieces.ecrire(vert, slo, niveau, quand))
    except Exception as x:  # noqa: BLE001 (le compte reste écrit même si le suivi échoue)
        print("SUIVI DES PIÈCES impossible : %s" % x)
    return 0


NIVEAUX = ["0 hors échelle", "1 DÉCIDÉ", "2 INSTALLÉ", "3 DÉMARRÉ", "4 RÉPOND", "5 EN SERVICE", "DÉGRADÉ"]


# Charte des statuts (docs/CHARTE_STATUTS.md, Ocyan 17/12 14:34 UTC) : la fiche complète de chaque module.
CHAMPS_CHARTE = ("raison_d_etre", "mission", "question_live", "type", "objectif", "sli_requete", "slo_seuil",
                 "fenetre", "verificateur", "canari", "sens_attendu", "proprietaire", "depend_de")
TYPES_CHARTE = ("cadencé", "événementiel", "garde", "secours")


def fiche_manquante(m):
    """Champs de la charte encore vides ou « à définir » (canari exigé sauf pour un module cadencé)."""
    manque = [c for c in CHAMPS_CHARTE if (str(m.get(c) or "à définir").strip().lower() in ("", "à définir"))
              and not (c == "canari" and m.get("type") == "cadencé")]
    if m.get("type") not in TYPES_CHARTE and "type" not in manque:
        manque.append("type")
    v = str(m.get("verificateur") or "").strip().lower()
    if v and (v.startswith("hermes") or v.startswith(str(m.get("module") or "?").strip().lower())):
        manque.append("verificateur (le module ou Hermes, interdit)")
    return manque


# osquery (osquery/osquery) mesure les niveaux 2 INSTALLÉ et 3 DÉMARRÉ (charte : « Preuve : ansible / osquery »).
# Chaque module décidé porte « osquery » : {"machines": ["vps", "tour"], "installe": SQL, "demarre": SQL} ; une
# requête qui rend au moins une ligne = vrai. Une seule exécution d'osqueryi par machine (la tour par l'alias SSH
# « tour » du VPS, comme preuves.sh), la requête passe par l'entrée standard (jamais dans la ligne de commande).
OSQUERY_CMD = {"vps": ["osqueryi", "--json"],
               "tour": ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "tour", "osqueryi --json"]}


def _osqueryi(machine, sql, executer):
    sortie = executer(OSQUERY_CMD[machine], sql.strip().rstrip(";") + ";\n")
    return json.loads(sortie or "[]")


def executer_osquery(cmd, entree):
    r = subprocess.run(cmd, input=entree, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or "code %d" % r.returncode).strip()[:200])
    return r.stdout


def lire_osquery(slo, executer=executer_osquery):
    """Rend {numéro: {"installe": machines où vrai, "demarre": machines où vrai, "erreur": texte}}.
    Une requête groupée par machine ; si elle échoue (table absente, docker fermé), chaque contrôle seul."""
    res, par_machine = {}, {}
    for m in slo["modules"]:
        o = m.get("osquery") or {}
        if m.get("decision") != "décidé" or not o:
            continue
        res[m["numero"]] = {"installe": [], "demarre": [], "erreur": ""}
        for machine in o.get("machines") or ["vps"]:
            for etape in ("installe", "demarre"):
                if o.get(etape) and machine in OSQUERY_CMD:
                    par_machine.setdefault(machine, []).append((m["numero"], etape, o[etape]))
    for machine, controles in par_machine.items():
        groupe = " UNION ALL ".join("SELECT '%d:%s' AS k WHERE EXISTS (%s)" % (n, e, q) for n, e, q in controles)
        try:
            vrais = {r["k"] for r in _osqueryi(machine, groupe, executer)}
        except Exception:  # noqa: BLE001 (on retombe sur un contrôle à la fois)
            vrais = set()
            for n, e, q in controles:
                try:
                    if _osqueryi(machine, "SELECT 1 AS k WHERE EXISTS (%s)" % q, executer):
                        vrais.add("%d:%s" % (n, e))
                except Exception as x:  # noqa: BLE001
                    res[n]["erreur"] = "osquery %s illisible (%s)" % (machine, str(x)[:80])
        for n, e, _ in controles:
            if "%d:%s" % (n, e) in vrais:
                res[n][e].append(machine)
    return res


# Le chiffre mesuré de la charte (« module : NIVEAU (chiffre, heure) ») : l'erreur du SLI lue dans Prometheus de la
# tour (vérificateur indépendant, verite_url_depuis_vps du rôle verite), règles compilées par Sloth (slok/sloth).
PROMETHEUS = os.environ.get("EMPIRE_PROMETHEUS", "http://100.64.0.2:9095")


def lire_mesures_slo(lire=None):
    """Rend {service Sloth: {"erreur_5m", "erreur_30j", "objectif"}} ; {} si Prometheus est illisible."""
    def defaut(q):
        url = "%s/api/v1/query?query=%s" % (PROMETHEUS, urllib.request.quote(q))
        with urllib.request.urlopen(url, timeout=10) as r:
            return json.load(r)["data"]["result"]
    lire = lire or defaut
    out = {}
    for cle, q in (("erreur_5m", "slo:sli_error:ratio_rate5m"), ("erreur_30j", "slo:sli_error:ratio_rate30d"),
                   ("objectif", "slo:objective:ratio")):
        try:
            for r in lire(q):
                v = float(r["value"][1])
                out.setdefault(r["metric"].get("sloth_service", "?"), {})[cle] = v
        except Exception:  # noqa: BLE001 (le compte s'écrit sans le chiffre plutôt que pas du tout)
            pass
    return out


def _lire_prometheus(q):
    url = "%s/api/v1/query?query=%s" % (PROMETHEUS, urllib.request.quote(q))
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.load(r)["data"]["result"]


NOMS_NIVEAUX = {1: "DÉCIDÉ", 2: "INSTALLÉ", 3: "DÉMARRÉ", 4: "RÉPOND", 5: "EN SERVICE"}


def vrai_compte_prometheus(lire=None):
    """Charte v2 ([R-22], [R-24]) : recopie empire:module:niveau de Prometheus (règle de 30 s du rôle verite), sans
    calculer aucun niveau. Prometheus illisible = ILLISIBLE, jamais un niveau calculé à côté (charte, règle 3)."""
    lire = lire or _lire_prometheus
    try:
        niveaux = lire("empire:module:niveau")
        degrade = {r["metric"].get("numero") for r in lire("empire:module:degrade == 1")}
        illisible = {r["metric"].get("numero"): int(float(r["value"][1])) for r in lire("empire:module:illisible > 0")}
    except Exception as x:  # noqa: BLE001 (le fichier dit la panne au lieu d'inventer un chiffre)
        return ("VRAI COMPTE DES MODULES : ILLISIBLE, Prometheus (%s) ne répond pas (%s). Aucun niveau n'est calculé "
                "ailleurs (charte v2, règle 3).\n" % (PROMETHEUS, type(x).__name__))
    if not niveaux:
        return "VRAI COMPTE DES MODULES : ILLISIBLE, Prometheus (%s) ne rend aucune série empire:module:niveau.\n" % PROMETHEUS
    heure = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(max(float(r["value"][0]) for r in niveaux)))
    par = {k: [] for k in ("EN SERVICE", "DÉGRADÉ", "RÉPOND", "DÉMARRÉ", "INSTALLÉ", "DÉCIDÉ")}
    for r in niveaux:
        n = r["metric"].get("numero", "?")
        nom = NOMS_NIVEAUX.get(int(float(r["value"][1])), "DÉCIDÉ")
        if n in degrade:
            nom = "DÉGRADÉ"
        note = (", preuve de %s ILLISIBLE" % NOMS_NIVEAUX.get(illisible[n], "?")) if n in illisible else ""
        par[nom].append((int(n) if n.isdigit() else 0, r["metric"].get("module", "?"), note))
    l = ["VRAI COMPTE DES MODULES, lu dans Prometheus (%s, empire:module:niveau, recalculé toutes les 30 s), mesure de %s"
         % (PROMETHEUS, heure),
         " ; ".join("%d %s" % (len(v), k) for k, v in par.items()),
         "Ce fichier ne calcule rien : il recopie Prometheus (docs/CHARTE_STATUTS.md, règle 7). Source unique : Prometheus.", ""]
    for k, v in par.items():
        if not v:
            continue
        l.append("== %s : %d ==" % (k, len(v)))
        l += ["  %3d « %s : %s (%s%s) »" % (n, nom, k, heure, note) for n, nom, note in sorted(v)]
        l.append("")
    return "\n".join(l) + "\n"


def chiffre_slo(m, mesures):
    """« erreur 5 min 0,40 % pour un budget de 1 % ; 30 j 0,10 % » lu dans Prometheus ; "" si absent."""
    s = (mesures or {}).get(str(m.get("sonde_slo") or "")[4:]) or {}

    def pc(v):
        if v is None:
            return "illisible"
        if v != v:  # NaN : aucun événement à mesurer dans la fenêtre
            return "aucun événement"
        return ("%.2f %%" % (100 * v)).replace(".", ",")
    if not s:
        return ""
    budget = 1 - s["objectif"] if "objectif" in s else None
    return "erreur 5 min %s pour un budget de %s ; 30 j %s" % (pc(s.get("erreur_5m")), pc(budget), pc(s.get("erreur_30j")))


def niveau_osquery(o):
    """Niveau 3, 2 ou 1 lu par osquery pour un module qui ne RÉPOND pas encore ; None si non mesuré."""
    if not o:
        return None
    if o["demarre"]:
        return "3 DÉMARRÉ", "osquery : processus ou unité actif sur %s ; aucune sonde de santé verte" % ", ".join(o["demarre"])
    if o["installe"]:
        return "2 INSTALLÉ", "osquery : présent sur %s, pas démarré" % ", ".join(o["installe"])
    if o["erreur"]:
        return None
    return "1 DÉCIDÉ", "osquery : absent des machines mesurées"


def niveau(m, vert, osq=None, mesures=None):
    """Niveau d'un module selon la charte des statuts. vert : nom de sonde -> bool ; osq : lire_osquery() ;
    mesures : lire_mesures_slo() (le chiffre mesuré cité dans la ligne)."""
    if m["decision"] != "décidé":
        return "0 hors échelle", m["decision"]
    sante = [n for n in vert if m.get("sonde_sante") and m["sonde_sante"] in n]
    par_nom = False
    if not sante and len(m.get("cle_sonde") or "") >= 4:
        sante = [n for n in vert if m["cle_sonde"] in n]
        par_nom = bool(sante)
    slo = [n for n in vert if m.get("sonde_slo") and m["sonde_slo"] == n]
    repond = bool(sante) and any(vert[n] for n in sante)
    manque = fiche_manquante(m)
    canari = m.get("sonde_canari") or ""
    canari_ok = m.get("type") == "cadencé" or (canari in vert and vert[canari])
    if slo and vert[slo[0]] and manque:
        return "4 RÉPOND", "SLO tenu (%s) mais fiche incomplète (%s) : pas EN SERVICE (charte, condition a)" % (slo[0], ", ".join(manque))
    if slo and vert[slo[0]] and not canari_ok:
        return "4 RÉPOND", "SLO tenu (%s) mais aucun canari traité dans la fenêtre (charte, condition d)" % slo[0]
    chiffre = chiffre_slo(m, mesures)
    if slo and vert[slo[0]]:
        return "5 EN SERVICE", "%s : OUI en ce moment (SLO %s tenu%s, vérifié par %s)" % (
            m["mission"], slo[0], ", " + chiffre if chiffre else "", m["verificateur"])
    if slo and repond:
        return "DÉGRADÉ", "répond mais SLO raté (%s%s)" % (slo[0], ", " + chiffre if chiffre else "")
    if slo and chiffre:
        sante = sante + ["%s (%s)" % (slo[0], chiffre)]
    if repond:
        return "4 RÉPOND", "sonde verte %s%s ; aucune sonde de SLO" % (", ".join(n for n in sante if vert[n]), " (trouvée par le nom)" if par_nom else "")
    lu = niveau_osquery((osq or {}).get(m["numero"]))
    if lu:
        nv, pourquoi = lu
        return nv, ("sonde rouge %s ; " % ", ".join(sante) if sante else "") + pourquoi
    if sante:
        return "1 DÉCIDÉ", "sonde rouge %s : installé ou démarré non mesuré (aucune requête osquery dans sa fiche)" % ", ".join(sante)
    return "1 DÉCIDÉ", "aucune sonde ; installé ou démarré non mesuré (aucune requête osquery dans sa fiche)"


def vrai_compte(sondes, slo, quand, osq=None, mesures=None):
    vert = {}
    for e in sondes:
        res = e.get("results") or []
        vert[e.get("name") or e.get("key")] = bool(res and res[-1].get("success"))
    par = {k: [] for k in NIVEAUX}
    for m in slo["modules"]:
        nv, pourquoi = niveau(m, vert, osq, mesures)
        par[nv].append((m["numero"], m["module"], pourquoi))
    decides = sum(len(v) for k, v in par.items() if k != "0 hors échelle")
    l = ["VRAI COMPTE DES MODULES (%s) selon la charte des statuts (docs/CHARTE_STATUTS.md) : EN SERVICE = fiche complète + SLO tenu, mesuré par un vérificateur indépendant + canari traité" % quand,
         "%d EN SERVICE sur %d modules décidés ; %d DÉGRADÉ ; %d RÉPOND ; %d DÉMARRÉ ; %d INSTALLÉ ; %d DÉCIDÉ seulement ; %d hors échelle (non décidés, écartés, maison)" % (
             len(par["5 EN SERVICE"]), decides, len(par["DÉGRADÉ"]), len(par["4 RÉPOND"]), len(par["3 DÉMARRÉ"]), len(par["2 INSTALLÉ"]),
             len(par["1 DÉCIDÉ"]), len(par["0 hors échelle"])),
         "Modules décidés à fiche complète (charte) : %d sur %d ; tous modules : %d sur %d (docs/SLO_MODULES.json)" % (
             sum(1 for m in slo["modules"] if str(m.get("decision", "")).startswith("décidé") and not fiche_manquante(m)),
             sum(1 for m in slo["modules"] if str(m.get("decision", "")).startswith("décidé")),
             sum(1 for m in slo["modules"] if not fiche_manquante(m)), len(slo["modules"])),
         "Niveaux 2 et 3 mesurés par osquery pour %d modules décidés (champ osquery de docs/SLO_MODULES.json)" % len(osq or {}), ""]
    for k in NIVEAUX:
        if k == "0 hors échelle" or not par[k]:
            continue
        l.append("== %s : %d ==" % (k, len(par[k])))
        # Format de parole imposé par la charte : « module : NIVEAU (preuve, heure de la mesure) »
        l += ["  %3d « %s : %s (%s, %s) »" % (n, nom, k.split(" ", 1)[-1], p, quand) for n, nom, p in sorted(par[k])]
        l.append("")
    return "\n".join(l) + "\n"


def tester():
    ko = []
    sondes = [{"group": "eau", "name": "eau-ecart", "results": [{"success": True}]},
              {"group": "gitops", "name": "racine-vps", "results": [{"success": False, "errors": ["heartbeat manqué"]}]},
              {"group": "x", "name": "neuve", "results": []}]
    oui, non = classer(sondes, quota={})
    q = {"epuise": True, "message": "quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET)"}
    _, n429 = classer([{"group": "hermes", "name": "transaction-glm", "results": [{"success": False, "status": 429}]}], quota=q)
    if n429[0][2] != q["message"]:
        ko.append("429 lu comme panne : %r" % n429)
    _, n429b = classer([{"group": "hermes", "name": "transaction-glm", "results": [{"success": False, "status": 429}]}],
                       quota={"epuise": False, "semaine": {"pct": 40}})
    if "pas épuisé" not in n429b[0][2]:
        ko.append("429 sans quota épuisé : %r" % n429b)
    if len(oui) != 1 or len(non) != 2 or non[0][2] != "heartbeat manqué" or non[1][2] != "aucun résultat encore":
        ko.append("classement %r %r" % (oui, non))
    t = texte("maintenant", oui, non)
    if "1 sondes vertes sur 3" not in t or "ROUGE  gitops" not in t:
        ko.append("texte")
    slo = {"modules": [{"numero": 1, "module": "Gatus", "decision": "décidé", "cle_sonde": "gatus", "sonde_sante": "", "sonde_slo": "", "type": "garde"},
                       {"numero": 2, "module": "Eau", "decision": "décidé", "cle_sonde": "eau", "sonde_sante": "eau-ecart", "sonde_slo": "", "type": "à définir"},
                       {"numero": 3, "module": "X", "decision": "écarté", "cle_sonde": "x", "sonde_sante": "", "sonde_slo": "", "type": "à définir"}]}
    vc = vrai_compte(sondes, slo, "maintenant")
    if "0 EN SERVICE sur 2 modules décidés" not in vc or "1 RÉPOND" not in vc:
        ko.append("vrai compte : " + vc.splitlines()[1])
    sondes2 = [{"name": "slo-eau", "results": [{"success": True}]}]
    sans = {"modules": [{"numero": 4, "module": "Eau", "decision": "décidé", "cle_sonde": "", "sonde_sante": "", "sonde_slo": "slo-eau"}]}
    fiche = dict(raison_d_etre="Répartir la charge.", mission="L'eau fait X = écart sous 30 points.", question_live="Écart sous 30 ?",
                 type="cadencé", objectif="écart < 30", sli_requete="écart", slo_seuil="30", fenetre="30 j", verificateur="Prometheus",
                 canari="aucun", sens_attendu="plus bas = mieux", proprietaire="Ocyan", depend_de="node_exporter")
    avec = {"modules": [dict(sans["modules"][0], **fiche)]}
    mi = {"modules": [dict(avec["modules"][0], proprietaire="à définir")]}
    garde = {"modules": [dict(avec["modules"][0], type="garde", canari="requête test", sonde_canari="canari-eau")]}
    herm = {"modules": [dict(avec["modules"][0], verificateur="Hermes")]}
    if "0 EN SERVICE" not in vrai_compte(sondes2, sans, "m") or "1 EN SERVICE" not in vrai_compte(sondes2, avec, "m"):
        ko.append("fiche complète exigée pour EN SERVICE")
    if "0 EN SERVICE" not in vrai_compte(sondes2, mi, "m") or "0 EN SERVICE" not in vrai_compte(sondes2, herm, "m"):
        ko.append("un champ manquant ou Hermes vérificateur doit bloquer EN SERVICE")
    if "0 EN SERVICE" not in vrai_compte(sondes2, garde, "m") or \
            "1 EN SERVICE" not in vrai_compte(sondes2 + [{"name": "canari-eau", "results": [{"success": True}]}], garde, "m"):
        ko.append("canari exigé pour un module de garde")
    if "« Eau : EN SERVICE (" not in vrai_compte(sondes2, avec, "m"):
        ko.append("format de parole de la charte")
    # osquery : niveaux 2 et 3, requête groupée par machine, repli contrôle par contrôle si elle échoue.
    osl = {"modules": [
        {"numero": 10, "module": "Docker", "decision": "décidé", "osquery": {"machines": ["vps"], "installe": "SELECT 1 FROM deb_packages WHERE name='docker-ce'", "demarre": "SELECT 1 FROM processes WHERE name='dockerd'"}},
        {"numero": 11, "module": "uv", "decision": "décidé", "osquery": {"machines": ["vps", "tour"], "installe": "SELECT 1 FROM file WHERE path LIKE '/home/%/.local/bin/uv'"}},
        {"numero": 12, "module": "Absent", "decision": "décidé", "osquery": {"machines": ["tour"], "installe": "SELECT 1 FROM deb_packages WHERE name='absent'"}},
        {"numero": 13, "module": "Écarté", "decision": "écarté", "osquery": {"machines": ["vps"], "installe": "SELECT 1"}}]}
    appels = []

    def faux(cmd, entree):
        appels.append((cmd[0], entree))
        if "docker_containers" in entree:
            raise RuntimeError("no such table")
        vrais = {"osqueryi": ["10:installe", "10:demarre", "11:installe"], "ssh": []}[cmd[0]]
        if entree.startswith("SELECT 1 AS k"):
            return "[]"
        return json.dumps([{"k": k} for k in vrais if "'%s'" % k in entree])
    o = lire_osquery(osl, faux)
    if len(appels) != 2 or not all(e.count("UNION ALL") >= 1 or "12:" in e for _, e in appels) or "osqueryi" in appels[1][1]:
        ko.append("osquery : une requête par machine, par l'entrée standard : %r" % appels)
    if o[10]["demarre"] != ["vps"] or o[11]["installe"] != ["vps"] or o[12]["installe"] or 13 in o:
        ko.append("osquery lu : %r" % o)
    vc = vrai_compte([], osl, "m", o)
    if "« Docker : DÉMARRÉ (" not in vc or "« uv : INSTALLÉ (" not in vc or "« Absent : DÉCIDÉ (osquery : absent" not in vc \
            or "1 DÉMARRÉ ; 1 INSTALLÉ ; 1 DÉCIDÉ" not in vc:
        ko.append("niveaux osquery : " + vc.splitlines()[1])
    osl2 = {"modules": [{"numero": 20, "module": "Redis", "decision": "décidé", "osquery": {"machines": ["vps"],
            "installe": "SELECT 1 FROM docker_containers WHERE name='redis-cache'", "demarre": "SELECT 1 FROM processes WHERE name='redis-server'"}},
                        {"numero": 21, "module": "Docker", "decision": "décidé", "osquery": {"machines": ["vps"], "installe": "SELECT 1 FROM deb_packages WHERE name='docker-ce'"}}]}
    o2 = lire_osquery(osl2, lambda c, e: (_ for _ in ()).throw(RuntimeError("no such table")) if "docker_containers" in e
                      else ("[{\"k\": 1}]" if e.startswith("SELECT 1 AS k") and "docker-ce" in e else "[]"))
    if o2[21]["installe"] != ["vps"] or "illisible" not in o2[20]["erreur"] or niveau_osquery(o2[20]) is not None:
        ko.append("repli osquery contrôle par contrôle : %r" % o2)
    # Chiffre mesuré lu dans Prometheus, cité dans la ligne (format de la charte).
    rep = {"slo:sli_error:ratio_rate5m": [{"metric": {"sloth_service": "eau"}, "value": [0, "0.004"]}],
           "slo:sli_error:ratio_rate30d": [{"metric": {"sloth_service": "eau"}, "value": [0, "NaN"]}],
           "slo:objective:ratio": [{"metric": {"sloth_service": "eau"}, "value": [0, "0.99"]}]}
    mes = lire_mesures_slo(lambda q: rep[q])
    if "erreur 5 min 0,40 % pour un budget de 1,00 % ; 30 j aucun événement" not in vrai_compte(sondes2, avec, "m", mesures=mes):
        ko.append("chiffre SLO : " + vrai_compte(sondes2, avec, "m", mesures=mes))
    if "1 DÉGRADÉ" not in vrai_compte([{"name": "slo-eau", "results": [{"success": False}]}, {"name": "eau-ecart", "results": [{"success": True}]}],
                                      {"modules": [dict(avec["modules"][0], sonde_sante="eau-ecart")]}, "m", mesures=mes):
        ko.append("DÉGRADÉ : SLO rouge, santé verte")
    if lire_mesures_slo(lambda q: (_ for _ in ()).throw(OSError("injoignable"))) != {}:
        ko.append("Prometheus illisible doit rendre {}")
    print("COMPTE_OK" if not ko else "COMPTE_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else releve())
