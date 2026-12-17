#!/usr/bin/env python3
"""Chaque pièce maison retirée : remplacée par quel module officiel, à quel niveau de la charte, ou TROU.

Ocyan 17/12 15:41 UTC (docs/RAPPELS.md) : « il faudra éventuellement regarder chaque module homemade qui a été supprimé
pour voir si un module l'a bel et bien remplacé ou non ». Et 15:22 : « bien remplacer pour ne pas juste supprimer sans suite ».

Colle seulement. Lit à chaque passage d'ansible-pull (appelé par compte_modules.py) :
  - etat/pieces_maison.md : l'inventaire du lot zéro maison (une ligne par pièce, son statut avant retrait) ;
  - docs/PIECES_MAISON.md du clone : motif de la pièce -> module officiel -> sonde Gatus du remplaçant ;
  - Gatus et etat/slo_modules.json : le niveau du remplaçant selon la charte (fonction niveau() de compte_modules.py).
Écrit etat/pieces_maison_suivi.md et pieces_maison_suivi.json. Règle : une pièce qui tournait (statut « active »)
est REMPLACÉE seulement si son remplaçant est au niveau 5 EN SERVICE ; à 4 RÉPOND elle est « remplaçant RÉPOND,
pas EN SERVICE » ; en dessous, ou sans remplaçant désigné, c'est un TROU.
Deux verdicts de plus (17/12, lot remplacement) :
  - OBSOLÈTE : la pièce sert un procédé qu'Ocyan a déclaré obsolète, ses mots datés dans la section « Verdicts posés
    avec leur raison » de docs/PIECES_MAISON.md (une preuve, un fichier de etat/, peut être exigée : absente = ignoré) ;
  - SANS OBJET « livrée par le dépôt » : le nom de la pièce est un fichier de roles/*/files ou roles/*/templates du clone,
    ansible-pull la gère (l'inventaire du 17/12 en avait classé deux comme maison).
Et les pièces maison ENCORE ACTIVES dans Hermes (crochets de ~/.hermes/config.yaml, plugins « Empire IA » activés),
relues à chaque passage : listées à part avec le module qui doit les remplacer, jamais touchées par ce script.

  suivi_pieces.py --tester   essai sans réseau ; imprime SUIVI_OK
"""
import fnmatch
import json
import os
import re
import sys

HOME = os.path.expanduser("~")
ETAT = os.path.join(HOME, "empire-ia", "etat")
DOC = os.path.join(HOME, ".cache", "empire-ia-gitops", "docs", "PIECES_MAISON.md")


def lignes_tableau(texte):
    for l in texte.splitlines():
        l = l.strip()
        if l.startswith("|") and not re.match(r"^\|[-| ]+\|$", l):
            yield [c.strip() for c in l.strip("|").split("|")]


def motifs(texte_doc):
    """[(motif, module, sonde)] dans l'ordre : le premier motif qui correspond gagne."""
    out = []
    fin = [texte_doc.find(s) for s in SECTIONS_RETRAITS + ("## Verdicts posés avec leur raison",)]
    fin = min([f for f in fin if f >= 0] or [len(texte_doc)])
    for c in lignes_tableau(texte_doc[:fin]):
        if len(c) >= 4 and c[0].startswith("`"):
            out.append((c[0].strip("`"), c[2], c[3]))
    return out


SECTIONS_RETRAITS = ("## Retraits faits par le dépôt", "## Unités maison arrêtées dont le script est resté")


def retraits_depot(texte_doc):
    """[(machine, pièce, 'active', ce qu'elle faisait)] des sections SECTIONS_RETRAITS du document."""
    out, dedans = [], False
    for l in texte_doc.splitlines():
        if l.startswith("## "):
            dedans = l.strip() in SECTIONS_RETRAITS
            continue
        if dedans and l.startswith("| ") and not l.startswith("| pièce"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 3 and not set(c[0]) <= set("-"):
                out.append((c[1], c[0], "active", c[2]))
    return out


VERDICTS_POSES = ("OBSOLÈTE", "SANS OBJET")


def verdicts_poses(texte_doc):
    """[(motif, verdict, pourquoi, preuve)] de la section « Verdicts posés avec leur raison »."""
    out, dedans = [], False
    for l in texte_doc.splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Verdicts posés avec leur raison"
            continue
        if dedans and l.startswith("| `"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 4 and c[1] in VERDICTS_POSES:
                out.append((c[0].strip("`"), c[1], c[2], c[3]))
    return out


def noms_depot(racine_clone):
    """Noms des fichiers que le dépôt livre (roles/*/files, roles/*/templates sans .j2)."""
    noms = set()
    for d, _, fs in os.walk(os.path.join(racine_clone, "roles")):
        if os.path.basename(d) in ("files", "templates"):
            noms.update(f[:-3] if f.endswith(".j2") else f for f in fs)
    return noms


PREFIXES_HERMES_MAISON = ("empire-ia/", ".config/empire/", ".local/libexec/empire-ia/", ".hermes/scripts/",
                          ".hermes/agent-hooks/")


def est_maison(chemin, home):
    rel = os.path.relpath(chemin, home)
    if rel.startswith(PREFIXES_HERMES_MAISON):
        return True
    if rel.startswith(".local/bin/"):
        try:
            return "empire" in open(chemin, errors="replace").read(4000).lower()
        except OSError:
            return False
    return False


def pieces_hermes(home):
    """[(pièce, ce qu'elle fait)] : pièces maison qui tournent dans Hermes en ce moment (lecture seule).
    Crochets de ~/.hermes/config.yaml (et les fichiers voisins qu'ils importent), plugins activés écrits par « Empire IA »."""
    cfg = os.path.join(home, ".hermes", "config.yaml")
    try:
        texte = open(cfg, encoding="utf-8").read()
    except OSError:
        return []
    out, vus = [], set()
    try:
        import yaml
        c = yaml.safe_load(texte) or {}
        crochets = [(ev, h.get("command", "")) for ev, hs in (c.get("hooks") or {}).items() for h in (hs or [])]
        actives = list(((c.get("plugins") or {}).get("enabled")) or [])
    except Exception:
        crochets = [("crochet", m) for m in re.findall(r"^\s*-?\s*command:\s*(.+)$", texte, re.M)]
        actives = []
    for ev, cmd in crochets:
        for mot in str(cmd).split():
            ch = home + mot[1:] if mot.startswith("~/") else mot
            if os.path.isabs(ch) and os.path.isfile(ch) and not ch.startswith("/usr/") and est_maison(ch, home):
                if ch in vus:
                    continue
                vus.add(ch)
                out.append((ch.replace(home, "~"), "crochet %s de Hermes" % ev))
                try:
                    src = open(ch, errors="replace").read()
                except OSError:
                    src = ""
                for m in sorted(set(re.findall(r"^\s*(?:from|import)\s+(\w+)", src, re.M))):
                    voisin = os.path.join(os.path.dirname(ch), m + ".py")
                    if os.path.isfile(voisin) and voisin not in vus and est_maison(voisin, home):
                        vus.add(voisin)
                        out.append((voisin.replace(home, "~"), "importée par le crochet " + os.path.basename(ch)))
    for nom in actives:
        meta = os.path.join(home, ".hermes", "plugins", nom, "plugin.yaml")
        try:
            m = open(meta, encoding="utf-8").read()
        except OSError:
            continue
        if re.search(r"^author:\s*\"?Empire IA", m, re.M):
            out.append(("~/.hermes/plugins/%s (plugin activé)" % nom, "plugin Hermes écrit par Empire IA"))
    return out


def pieces(texte_etat):
    """[(machine, pièce, statut, ce qu'elle faisait)] de etat/pieces_maison.md."""
    out, machine = [], "?"
    for l in texte_etat.splitlines():
        m = re.match(r"##\s+(\S+)", l)
        if m:
            machine = m.group(1)
        if l.startswith("| ") and not l.startswith("| pièce"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 4 and not set(c[0]) <= set("-"):
                out.append((machine, c[0], c[1], c[3]))
    return out


def niveau_remplacant(sonde, vert, slo, niveau):
    """Niveau charte du module qui porte cette sonde ; sinon niveau déduit de la sonde seule."""
    if not sonde or sonde == "-":
        return None, "aucune sonde désignée"
    # Nom exact d'abord : « sauvegarde-restic » contient « garde » (clé de GARDE CoVe), qui gagnait avant restic.
    for exact in (True, False):
        for m in slo.get("modules", []):
            cles = [m.get("sonde_sante") or "", m.get("sonde_slo") or "", m.get("cle_sonde") or ""]
            if any(c and len(c) >= 4 and (c == sonde if exact else (c in sonde or sonde in c)) for c in cles):
                nv, pourquoi = niveau(m, vert)
                return nv, "%s : %s" % (m["module"], pourquoi)
    trouvees = [n for n in vert if sonde in n]
    if not trouvees:
        return "1 DÉCIDÉ", "sonde %s absente de Gatus" % sonde
    if any(vert[n] for n in trouvees):
        return "4 RÉPOND", "sonde %s verte, aucune fiche de la charte" % sonde
    return "1 DÉCIDÉ", "sonde %s rouge" % sonde


def designation(nom, regles):
    for motif, mod, sd in regles:
        if fnmatch.fnmatch(nom, motif):
            return mod, sd
    return "à désigner", "-"


def suivre(texte_etat, texte_doc, vert, slo, niveau, quand, depot=(), hermes=(), preuves=None):
    regles = motifs(texte_doc)
    poses = verdicts_poses(texte_doc)
    preuves = preuves or (lambda f: os.path.exists(os.path.join(ETAT, f)))
    rangs, detail = {"REMPLACÉE": 0, "RÉPOND": 0, "TROU": 0, "OBSOLÈTE": 0, "SANS OBJET": 0}, []
    declares = retraits_depot(texte_doc)
    cles = {(m, os.path.basename(p.split(" ")[0])) for m, p, _, _ in declares}
    liste = [x for x in pieces(texte_etat) if (x[0], os.path.basename(x[1].split(" ")[0])) not in cles] + declares
    for machine, piece, statut, faisait in liste:
        nom = os.path.basename(piece.split(" ")[0])
        module, sonde = designation(nom, regles)
        pose = next((p for p in poses if fnmatch.fnmatch(nom, p[0]) and (p[3] in ("", "-") or preuves(p[3]))), None)
        if statut != "active":
            verdict, raison = "SANS OBJET", "ne tournait pas (%s)" % statut
        elif nom in depot:
            verdict, raison = "SANS OBJET", "livrée par le dépôt GitOps (roles/*/files ou templates), ansible-pull la gère"
        elif pose:
            verdict, raison = pose[1], pose[2] + ("" if pose[3] in ("", "-") else " ; preuve etat/" + pose[3])
        elif module.startswith("aucun"):
            verdict, raison = "SANS OBJET", module
        elif module == "à désigner":
            verdict, raison = "TROU", "aucun module officiel désigné"
        else:
            nv, raison = niveau_remplacant(sonde, vert, slo, niveau)
            if nv == "5 EN SERVICE":
                verdict = "REMPLACÉE"
            elif nv in ("4 RÉPOND", "DÉGRADÉ"):
                verdict = "RÉPOND"
            else:
                verdict = "TROU"
            raison = "%s (%s)" % (nv or "aucun niveau", raison)
        rangs[verdict] += 1
        detail.append((verdict, machine, piece, faisait, module, raison))
    ordre = {"TROU": 0, "RÉPOND": 1, "REMPLACÉE": 2, "OBSOLÈTE": 3, "SANS OBJET": 4}
    detail.sort(key=lambda d: (ordre[d[0]], d[1], d[2]))
    actives = []
    for piece, quoi in hermes:
        module, sonde = designation(os.path.basename(piece.split(" ")[0]), regles)
        if module == "à désigner":
            nv = "aucun module officiel désigné"
        else:
            nv, pourquoi = niveau_remplacant(sonde, vert, slo, niveau)
            nv = "%s (%s)" % (nv or "aucun niveau", pourquoi)
        actives.append((piece, quoi, module, nv))
    l = ["SUIVI DES PIÈCES MAISON RETIRÉES (%s) : remplacée par un module officiel EN SERVICE, ou TROU" % quand,
         "%d TROU ; %d remplaçant RÉPOND sans être EN SERVICE ; %d REMPLACÉE (remplaçant EN SERVICE) ; %d obsolète ; "
         "%d sans objet ; %d encore actives dans Hermes" % (
             rangs["TROU"], rangs["RÉPOND"], rangs["REMPLACÉE"], rangs["OBSOLÈTE"], rangs["SANS OBJET"], len(actives)),
         "Règle (docs/RAPPELS.md, Ocyan 17/12) : rien n'est retiré sans suite ; chaque TROU devient un lot.", "",
         "| verdict | machine | pièce | ce qu'elle faisait | module officiel | niveau du remplaçant (charte) |",
         "|---|---|---|---|---|---|"]
    l += ["| %s | %s | %s | %s | %s | %s |" % d for d in detail if d[0] != "SANS OBJET"]
    l += ["", "Sans objet (copies, pièces qui ne tournaient pas, livrées par le dépôt, historique git) : %d lignes, "
          "détail dans pieces_maison.md." % rangs["SANS OBJET"]]
    l += ["", "## Pièces maison encore actives dans Hermes (pas retirées, relues dans ~/.hermes à chaque passage)", "",
          "| pièce | ce qu'elle fait | module officiel qui doit la remplacer | niveau du remplaçant (charte) |",
          "|---|---|---|---|"]
    l += ["| %s | %s | %s | %s |" % a for a in actives] or ["| aucune | - | - | - |"]
    return "\n".join(l) + "\n", dict(rangs, ENCORE_ACTIVES_HERMES=len(actives), quand=quand)


def ecrire(sondes_vert, slo, niveau, quand):
    try:
        etat = open(os.path.join(ETAT, "pieces_maison.md"), encoding="utf-8").read()
        doc = open(DOC, encoding="utf-8").read()
    except OSError as e:
        return "SUIVI impossible : %s" % e
    clone = os.path.dirname(os.path.dirname(DOC))
    texte, compte = suivre(etat, doc, sondes_vert, slo, niveau, quand, depot=noms_depot(clone), hermes=pieces_hermes(HOME))
    for nom, contenu in (("pieces_maison_suivi.md", texte), ("pieces_maison_suivi.json", json.dumps(compte, ensure_ascii=False) + "\n")):
        with open(os.path.join(ETAT, nom + ".tmp"), "w", encoding="utf-8") as f:
            f.write(contenu)
        os.replace(os.path.join(ETAT, nom + ".tmp"), os.path.join(ETAT, nom))
    return texte.splitlines()[1]


def tester():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from compte_modules import niveau
    doc = "| motif | x | y | z |\n|---|---|---|---|\n| `*.bak*` | copie | aucun : l'historique git | - |\n" \
          "| `backup*` | sauvegarde | restic | restic |\n| `publier*` | publication | flux Prefect reel | flux-reel |\n" \
          "| `alarme*` | alarmes | Gatus + ntfy | gatus |\n| `evolution*` | auto | DSPy + GEPA (pas installés) | - |\n" \
          "| `*` | ? | à désigner | - |\n\n## Retraits faits par le dépôt\n\n| pièce retirée | machine | ce qu'elle faisait | unités | décision |\n" \
          "|---|---|---|---|---|\n| ~/e/scripts/evolution.py | vps | auto-amélioration | evolution-traits.timer | ADR |\n"
    etat = "## vps : 5\n\n| pièce | statut | pourquoi | ce qu'elle faisait | module | remplaçant |\n|---|---|---|---|---|---|\n" \
           "| ~/s/backup-mirror.sh | active | x | sauvegarde | restic | ? |\n| ~/s/publier_approuves.py | active | x | publication | p | ? |\n" \
           "| ~/s/alarme.py | active | x | alarmes | g | ? |\n| ~/s/truc.py | active | x | ? | ? | ? |\n" \
           "| ~/s/a.py.bak1 | fichier | x | copie | - | - |\n| ~/e/scripts/evolution.py | fichier | x | auto | - | - |\n"
    vert = {"flux-reel": False, "gatus-sante": True}
    slo = {"modules": [{"numero": 1, "module": "Gatus", "decision": "décidé", "cle_sonde": "gatus", "sonde_sante": "gatus-sante", "sonde_slo": ""}]}
    texte, c = suivre(etat, doc, vert, slo, niveau, "m")
    ko = []
    if (c["TROU"], c["RÉPOND"], c["REMPLACÉE"], c["SANS OBJET"]) != (4, 1, 0, 1):
        ko.append("compte %r" % c)
    if "| TROU | vps | ~/s/truc.py |" not in texte or "| RÉPOND | vps | ~/s/alarme.py |" not in texte \
            or "| TROU | vps | ~/e/scripts/evolution.py |" not in texte:
        ko.append("lignes")
    # 17/12 : verdict OBSOLÈTE avec preuve, pièce livrée par le dépôt, unités arrêtées, pièces actives de Hermes.
    doc2 = doc.replace("| `*` | ? |", "| `meta_jetons.py` | jetons Meta | Jetons de page Meta | jetons-page-meta |\n| `*` | ? |") + \
        "\n## Unités maison arrêtées dont le script est resté\n\n| pièce retirée | machine | ce qu'elle faisait | unités | décision |\n" \
        "|---|---|---|---|---|\n| ~/s/meta_jetons.py | vps | renouvelait les jetons Meta | meta-renouvellement.timer | lot |\n" \
        "\n## Verdicts posés avec leur raison\n\n| motif | verdict | pourquoi | preuve |\n|---|---|---|---|\n" \
        "| `publier_*` | OBSOLÈTE | Ocyan 17/12 16:21 : procédé Reel obsolète | - |\n" \
        "| `alarme*` | OBSOLÈTE | sans preuve, doit être ignoré | fichier_absent.txt |\n"
    etat2 = etat + "| ~/s/preuves.sh | active | x | preuves | - | - |\n"
    slo2 = {"modules": slo["modules"] + [{"numero": 361, "module": "Jetons", "decision": "décidé", "cle_sonde": "jetons-page-meta",
                                          "sonde_sante": "jetons-page-meta", "sonde_slo": "jetons-page-meta"}]}
    hermes = [("~/.hermes/agent-hooks/jev_pre_llm.py", "crochet pre_llm_call de Hermes")]
    texte2, c2 = suivre(etat2, doc2, vert, slo2, niveau, "m", depot={"preuves.sh"}, hermes=hermes,
                        preuves=lambda f: f != "fichier_absent.txt")
    if (c2["TROU"], c2["RÉPOND"], c2["OBSOLÈTE"], c2["SANS OBJET"], c2["ENCORE_ACTIVES_HERMES"]) != (4, 1, 1, 2, 1):
        ko.append("compte2 %r" % c2)
    if "| OBSOLÈTE | vps | ~/s/publier_approuves.py |" not in texte2 or "| TROU | vps | ~/s/meta_jetons.py |" not in texte2 \
            or "| RÉPOND | vps | ~/s/alarme.py |" not in texte2 or "| ~/.hermes/agent-hooks/jev_pre_llm.py |" not in texte2:
        ko.append("lignes2")
    print("SUIVI_OK" if not ko else "SUIVI_KO " + " ; ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    sys.exit(tester() if sys.argv[1:] == ["--tester"] else 0)
