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


def classer(sondes):
    """Rend (en_service, pas_en_service) : listes de (groupe, nom, cause)."""
    oui, non = [], []
    for e in sondes:
        res = e.get("results") or []
        dernier = res[-1] if res else {}
        ligne = (e.get("group") or "-", e.get("name") or e.get("key"), "")
        if dernier.get("success"):
            oui.append(ligne)
        else:
            erreurs = dernier.get("errors") or []
            cause = "; ".join(erreurs)[:140] if erreurs else ("aucun résultat encore" if not res else "condition fausse")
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
        vc = vrai_compte(lire_gatus(), json.load(open(os.path.join(ETAT, "slo_modules.json"), encoding="utf-8")), quand)
        with open(os.path.join(ETAT, "vrai_compte.txt.tmp"), "w", encoding="utf-8") as f:
            f.write(vc)
        os.replace(os.path.join(ETAT, "vrai_compte.txt.tmp"), os.path.join(ETAT, "vrai_compte.txt"))
        print(vc.splitlines()[1])
    except (OSError, ValueError) as x:
        print("VRAI COMPTE impossible : %s" % x)
    return 0


NIVEAUX = ["0 hors échelle", "1 DÉCIDÉ", "2 INSTALLÉ", "3 DÉMARRÉ", "4 RÉPOND", "5 EN SERVICE", "DÉGRADÉ"]


def niveau(m, vert):
    """Niveau d'un module selon la définition d'Ocyan (docs/REGLES_PRODUCTION.md). vert : nom de sonde -> bool."""
    if m["decision"] != "décidé":
        return "0 hors échelle", m["decision"]
    sante = [n for n in vert if m.get("sonde_sante") and m["sonde_sante"] in n]
    par_nom = False
    if not sante and len(m.get("cle_sonde") or "") >= 4:
        sante = [n for n in vert if m["cle_sonde"] in n]
        par_nom = bool(sante)
    slo = [n for n in vert if m.get("sonde_slo") and m["sonde_slo"] == n]
    repond = bool(sante) and any(vert[n] for n in sante)
    mission_claire = all((m.get(c) or "à définir") != "à définir" for c in ("raison_d_etre", "mission"))
    if slo and vert[slo[0]] and not mission_claire:
        return "4 RÉPOND", "SLO tenu (%s) mais raison d'être ou mission non écrite : pas EN SERVICE (règle 17/12 14:20)" % slo[0]
    if slo and vert[slo[0]]:
        return "5 EN SERVICE", "%s : OUI en ce moment (SLO %s tenu)" % (m["mission"], slo[0])
    if slo and repond:
        return "DÉGRADÉ", "répond mais SLO raté (%s)" % slo[0]
    if repond:
        return "4 RÉPOND", "sonde verte %s%s ; aucune sonde de SLO" % (", ".join(n for n in sante if vert[n]), " (trouvée par le nom)" if par_nom else "")
    if sante:
        return "1 DÉCIDÉ", "sonde rouge %s : installé ou démarré non mesuré" % ", ".join(sante)
    return "1 DÉCIDÉ", "aucune sonde ; installé ou démarré non mesuré (osquery pas encore branché)"


def vrai_compte(sondes, slo, quand):
    vert = {}
    for e in sondes:
        res = e.get("results") or []
        vert[e.get("name") or e.get("key")] = bool(res and res[-1].get("success"))
    par = {k: [] for k in NIVEAUX}
    for m in slo["modules"]:
        nv, pourquoi = niveau(m, vert)
        par[nv].append((m["numero"], m["module"], pourquoi))
    decides = sum(len(v) for k, v in par.items() if k != "0 hors échelle")
    l = ["VRAI COMPTE DES MODULES (%s) selon la définition d'Ocyan du 17/12 : EN SERVICE = SLO tenu, mesuré par un vérificateur indépendant" % quand,
         "%d EN SERVICE sur %d modules décidés ; %d DÉGRADÉ ; %d RÉPOND ; %d DÉCIDÉ seulement ; %d hors échelle (non décidés, écartés, maison)" % (
             len(par["5 EN SERVICE"]), decides, len(par["DÉGRADÉ"]), len(par["4 RÉPOND"]), len(par["1 DÉCIDÉ"]), len(par["0 hors échelle"])),
         "Modules avec SLO écrit : %d sur %d (docs/SLO_MODULES.json)" % (sum(1 for m in slo["modules"] if m.get("type") != "à définir"), len(slo["modules"])), ""]
    for k in NIVEAUX:
        if k == "0 hors échelle" or not par[k]:
            continue
        l.append("== %s : %d ==" % (k, len(par[k])))
        l += ["  %3d %-48s %s" % (n, nom[:48], p) for n, nom, p in sorted(par[k])]
        l.append("")
    return "\n".join(l) + "\n"


def tester():
    ko = []
    sondes = [{"group": "eau", "name": "eau-ecart", "results": [{"success": True}]},
              {"group": "gitops", "name": "racine-vps", "results": [{"success": False, "errors": ["heartbeat manqué"]}]},
              {"group": "x", "name": "neuve", "results": []}]
    oui, non = classer(sondes)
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
    avec = {"modules": [dict(sans["modules"][0], raison_d_etre="Répartir la charge.", mission="L'eau fait X = écart sous 30 points.")]}
    if "0 EN SERVICE" not in vrai_compte(sondes2, sans, "m") or "1 EN SERVICE" not in vrai_compte(sondes2, avec, "m"):
        ko.append("mission claire exigée pour EN SERVICE")
    print("COMPTE_OK" if not ko else "COMPTE_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else releve())
