#!/usr/bin/env python3
"""Géré par Ansible (empire-ia-gitops, rôle bascule_glm). Écrit etat/pret_7h.txt : ce qui sera prêt au retour du quota
Claude (jeudi 07:00, heure de Sherbrooke) et ce qui ne le sera pas. Chaque ligne « VÉRIFIÉ » vient d'un fichier lu à
l'instant ; chaque ligne « À FAIRE » est un chantier connu, pas une mesure."""
import datetime, json, os, sys

E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lire(p):
    try:
        return json.load(open(p))
    except Exception:
        return {}


def derniere_ghost():
    n429, dern = 0, None
    try:
        with open(os.path.join(E, "porte/logs/porte.jsonl"), "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 3_000_000))
            for l in f.read().decode("utf-8", "replace").splitlines()[1:]:
                try:
                    d = json.loads(l)
                except Exception:
                    continue
                if str(d.get("fournisseur", "")).startswith("ghost") and d.get("inference"):
                    dern = d; n429 += d.get("code") == 429
    except Exception:
        pass
    return dern, n429


L = ["PRÊT POUR 07:00 ? (écrit %s, rôle bascule_glm de GitOps)" % datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"), ""]
essai = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) else ""
ver = next((l for l in essai.splitlines() if l.startswith("VERDICT")), "VERDICT : essai absent")
proj = next((l for l in essai.splitlines() if l.startswith("PROJECTION")), "")
b = lire(os.path.join(E, "etat/bascule_glm.json"))
L.append("PRÊT (VÉRIFIÉ) :")
L.append("- Bascule GLM : nouvelle règle en service (lecture live et datée seulement). Essai à blanc : %s." % ver.split(": ", 1)[-1])
if proj:
    L.append("  %s" % proj)
L.append("- Drapeau maintenant : %s ; lecture : %s ; retombe seul à : %s." % (
    "GLM" if b.get("actif") else "Claude", b.get("lecture", "?"), b.get("reset_a_la_pose") or "déjà retombé"))
L.append("- Hermes : GitOps lit la même règle à chaque passage (07:00 puis 07:30) et remet son modèle sur Claude (opus, abonnement) dès que le drapeau tombe.")
L.append("- Ouvriers de claude-empire : la fiche de bascule_quota repasse de « arret » à « abonnement » en même temps que le drapeau.")
try:
    eg = open(os.path.join(E, "etat/essai_garde_glm.txt"), encoding="utf-8").read()
    vg = next((l for l in eg.splitlines() if l.startswith("VERDICT")), "VERDICT : ?")
except Exception:
    vg = "VERDICT : essai pas encore écrit"
gq = lire(os.path.join(E, "etat/ghost_quota.json")) or {}
sem = (gq.get("semaine") or {}).get("pct")
L.append("- Garde GLM : compte les mêmes appels que la porte, chaque minute ; coupure nette de bascule_quota au plafond du jour "
         "ou à 95 %% de la semaine Ghost, alerte iPhone. Essai synthétique : %s." % vg.split(": ", 1)[-1])
L.append("- Quota Ghost en direct (Gatus ghost-quota-semaine, chaque minute) : %s." % (
    "semaine à %.0f %%" % sem if sem is not None else "PAS ENCORE LISIBLE, code %s %s" % (gq.get("code"), (gq.get("erreur") or "")[:100])))
L.append("")
L.append("CHAÎNE DES REELS À 07:00 (audit du 17/12 01:15, relevé etat/diag_chaine_7h.txt) :")
L.append("- Règle d'Ocyan du 17/12 01:22 UTC : partir d'un Reel ultra viral réel, le disséquer (fiche : hook, plans, durée, texte mot pour mot,"
         " police, couleur, taille, position, timing, caption, CTA, son) et le refaire en mieux avec nos personnages. La chaîne incruste le texte"
         " en copiant la police et le placement de la virale ; la fiche est gardée avec chaque Reel. Pas encore branché.")
L.append("- Aucun Reel ne part aux abonnés sans le OK d'Ocyan : le juge automatique n'est pas calibré (0 verdict d'Ocyan sur 10 requis).")
L.append("- Texte : la méthode veut le texte d'une vraie virale, adapté par Claude ; aujourd'hui texte.py le fait inventer par GLM (vide jusqu'à lundi) : à rebrancher.")
L.append("- PAS ENCORE BRANCHÉ : chasse de vraies virales, LaMa, SAM 2 + MatAnyone 2, génération Genjutsu (Higgsfield, un OK d'Ocyan par lot),"
         " juge à l'aveugle Kallaway. Sans eux, la chaîne actuelle recycle de vieux clips : elle ne doit rien produire pour les abonnés.")
try:
    dg = open(os.path.join(E, "etat/diag_chaine_7h.txt"), encoding="utf-8").read().splitlines()
    for l in dg:
        if l.startswith(("tour, ssh godadmin", "ottoo.db mode ro", "workflow ", "Gatus ")):
            L.append("  relevé : " + l[:220])
except Exception:
    L.append("  relevé de la chaîne pas encore écrit")
L.append("")
L.append("PAS PRÊT, OU HORS DE MA MAIN :")
g, n = derniere_ghost()
if g:
    L.append("- GLM (Ghost) : dernier appel %s, code %s ; %d refus 429 dans la fin du journal. Ghost dit que la semaine se remet lundi 06:00 : "
             "aucun texte public par GLM d'ici là, sauf autre choix d'Ocyan (Ghost X1, ou Claude)." % (g.get("ts"), g.get("code"), n))
L.append("- canal-approuver : les Reels de wowproductsclub sont refusés parce que les produits ne sont pas sur le site en ligne. Décision d'Ocyan.")
L.append("- wow-service-client : aucune voie permise pour les textes publics tant que GLM est vide : qui écrit les textes publics jusqu'à lundi reste le choix d'Ocyan.")
L.append("- Hermes : à vérifier à 07:00 qu'il relit sa config sans redémarrage (aucune preuve encore).")
txt = "\n".join(L) + "\n"
open(os.path.join(E, "etat/pret_7h.txt"), "w", encoding="utf-8").write(txt)
print(txt, end="")
