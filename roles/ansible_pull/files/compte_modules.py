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
import datetime
import json
import os
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
GATUS = "http://127.0.0.1:8090/api/v1/endpoints/statuses?page=1&pageSize=1000"
# Sondes qui passent par Ghost : quand garde_ghost.py lit le quota hebdo vide (etat/ghost_quota.json, < 10 min),
# leur rouge porte ce message au lieu de « condition fausse » : un quota vide n'est pas une panne (ADR 0010).
SONDES_GHOST = ("transaction-glm", "repli-quota-glm", "garde-glm", "ghost-quota-semaine")
FRAIS_QUOTA = 600
NTFY_ENV = os.path.join(HOME, ".config/empire/ntfy.env")


def lire_gatus():
    with urllib.request.urlopen(GATUS, timeout=15) as r:
        return json.load(r)


def cause_quota(maintenant=None):
    """Message de garde_ghost.py si le quota Ghost est lu vide ou refusé depuis moins de 10 min, sinon None."""
    try:
        q = json.load(open(os.path.join(ETAT, "ghost_quota.json"), encoding="utf-8"))
        age = (maintenant or datetime.datetime.now().astimezone()) - datetime.datetime.fromisoformat(q["maj"])
        return q.get("message") if age.total_seconds() < FRAIS_QUOTA else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def classer(sondes, quota=None):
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
            conds = [c.get("condition") for c in dernier.get("conditionResults") or [] if not c.get("success")]
            cause = "; ".join(erreurs)[:140] if erreurs else ("aucun résultat encore" if not res else
                                                            "condition fausse" + (" : " + "; ".join(conds)[:120] if conds else ""))
            if quota and ligne[1] in SONDES_GHOST and not cause.startswith(quota):
                cause = (quota + " ; " + cause)[:200]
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
        oui, non = classer(lire_gatus(), cause_quota())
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


def niveau(m, vert):
    """Niveau d'un module selon la charte des statuts. vert : nom de sonde -> bool."""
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
    if slo and vert[slo[0]]:
        return "5 EN SERVICE", "%s : OUI en ce moment (SLO %s tenu, vérifié par %s)" % (m["mission"], slo[0], m["verificateur"])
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
    l = ["VRAI COMPTE DES MODULES (%s) selon la charte des statuts (docs/CHARTE_STATUTS.md) : EN SERVICE = fiche complète + SLO tenu, mesuré par un vérificateur indépendant + canari traité" % quand,
         "%d EN SERVICE sur %d modules décidés ; %d DÉGRADÉ ; %d RÉPOND ; %d DÉCIDÉ seulement ; %d hors échelle (non décidés, écartés, maison)" % (
             len(par["5 EN SERVICE"]), decides, len(par["DÉGRADÉ"]), len(par["4 RÉPOND"]), len(par["1 DÉCIDÉ"]), len(par["0 hors échelle"])),
         "Modules à fiche complète (charte) : %d sur %d (docs/SLO_MODULES.json)" % (sum(1 for m in slo["modules"] if not fiche_manquante(m)), len(slo["modules"])), ""]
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
    oui, non = classer(sondes)
    if len(oui) != 1 or len(non) != 2 or non[0][2] != "heartbeat manqué" or non[1][2] != "aucun résultat encore":
        ko.append("classement %r %r" % (oui, non))
    q = "quota Ghost hebdo épuisé (429, reset lun 21/12 06:00 ET)"
    oui2, non2 = classer([{"name": "transaction-glm", "results": [{"success": False, "conditionResults": [
        {"condition": "[STATUS] (429) == 200", "success": False}]}]}, {"name": "racine-vps", "results": [{"success": False}]}], q)
    if non2[1][2] != q + " ; condition fausse : [STATUS] (429) == 200" or non2[0][2] != "condition fausse":
        ko.append("cause quota Ghost %r" % non2)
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
    print("COMPTE_OK" if not ko else "COMPTE_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else releve())
