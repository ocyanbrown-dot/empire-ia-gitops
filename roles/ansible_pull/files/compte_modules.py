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
    lignes = ["COMPTE DES MODULES (sondes Gatus, relevé %s après le passage d'ansible-pull)" % quand,
              "%d EN SERVICE sur %d ; %d PAS EN SERVICE" % (len(oui), len(oui) + len(non), len(non)), ""]
    for g, n, c in non:
        lignes.append("PAS EN SERVICE  %-12s %-34s %s" % (g, n, c))
    lignes.append("")
    for g, n, _ in oui:
        lignes.append("EN SERVICE      %-12s %s" % (g, n))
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
        envoi = ntfy("Modules : %d en service sur %d" % (len(oui), len(oui) + len(non)),
                     "Pas en service : " + (", ".join(n for _, n, _ in non) or "aucun"))
    print("COMPTE %d/%d en service ; ntfy %s" % (len(oui), len(oui) + len(non), envoi))
    return 0


def tester():
    ko = []
    sondes = [{"group": "eau", "name": "eau-ecart", "results": [{"success": True}]},
              {"group": "gitops", "name": "racine-vps", "results": [{"success": False, "errors": ["heartbeat manqué"]}]},
              {"group": "x", "name": "neuve", "results": []}]
    oui, non = classer(sondes)
    if len(oui) != 1 or len(non) != 2 or non[0][2] != "heartbeat manqué" or non[1][2] != "aucun résultat encore":
        ko.append("classement %r %r" % (oui, non))
    t = texte("maintenant", oui, non)
    if "1 EN SERVICE sur 3" not in t or "PAS EN SERVICE  gitops" not in t:
        ko.append("texte")
    print("COMPTE_OK" if not ko else "COMPTE_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else releve())
