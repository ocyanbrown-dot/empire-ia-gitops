#!/usr/bin/env python3
"""Options éteintes sans décision d'Ocyan : entrée de Conftest (module 158, policy/options).

Ocyan 16/12 21:45 « Je veux tout en service avec toutes les fonctionnalités en service », précisé 19/12 19:28 (heure de
Toronto) « tout est activé sauf les fonctionnalités que j'ai vraiment dit qu'on gardait à off ».

Trois sources lues, rien d'écrit à la main :
  1. la colonne « Options décidées OFF par Ocyan » de docs/REGISTRE_MODULES.md (seuls ses mots la remplissent)
     -> policy/options/decide_off.yaml (tiré de la colonne, jamais édité à la main : --verifier le compare) ;
  2. les cartes des fonctionnalités docs/fonctionnalites/*.md (règle R-17 : la liste des options de chaque module, tirée
     de sa config de référence officielle) : chaque ligne d'état OFF ;
  3. la config des modules (roles/*/defaults, group_vars, host_vars) : chaque interrupteur « actif / enabled » à false.
Une option OFF est acceptée si un de ses noms se lit dans la colonne de sa ligne du registre. Sinon Conftest rend la CI
rouge, sauf si elle est dans policy/options/dette_off.yaml, le cliquet choisi par Ocyan le 19/12 : la liste des OFF
trouvés à la pose de la règle, qui peut seulement rétrécir (--cliquet compare à main).

Usage :
  options_off.py --ecrire           réécrit policy/options/decide_off.yaml depuis la colonne
  options_off.py --verifier         rouge si decide_off.yaml diffère de la colonne
  options_off.py --entree FICHIER   écrit l'entrée JSON de Conftest (policy/options)
  options_off.py --temoin FICHIER   écrit une entrée fautive (une option OFF non décidée) : Conftest doit la refuser
  options_off.py --cliquet          rouge si dette_off.yaml contient une ligne absente de celle de main
  options_off.py --dette-initiale   écrit dette_off.yaml avec les OFF non décidés d'aujourd'hui (pose de la règle)
  options_off.py --tester           essai sans réseau
"""
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRE = "docs/REGISTRE_MODULES.md"
CARTES = "docs/fonctionnalites/*.md"
DECIDE = "policy/options/decide_off.yaml"
DETTE = "policy/options/dette_off.yaml"
COLONNE = "Options décidées OFF par Ocyan"
VIDES = {"", "aucune", "aucun", "s.o.", "sans objet"}
INTERRUPTEUR = re.compile(r"^\s*([A-Za-z0-9_]*(?:actif|active|enabled?|allume)[A-Za-z0-9_]*)\s*:\s*(false|no|False|off)\s*(?:#.*)?$")
DEPOT_BRUT = "https://raw.githubusercontent.com/ocyanbrown-dot/empire-ia-gitops/main/"


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def cellules(ligne):
    return [c.strip() for c in ligne.strip().strip("|").split("|")]


def colonne(texte):
    """{ligne du registre: mots d'Ocyan} pour chaque ligne du tableau des modules dont la colonne n'est pas vide."""
    decide, idx = {}, None
    for l in texte.splitlines():
        if not l.startswith("|"):
            idx = None
            continue
        c = cellules(l)
        if COLONNE in c:
            idx = c.index(COLONNE)
            continue
        if idx is None or set(l) <= set("|-: ") or len(c) <= idx:
            continue
        if re.fullmatch(r"\d+", c[0]) and c[idx].lower() not in VIDES:
            decide[c[0]] = c[idx]
    return decide


def yaml_decide(decide):
    lignes = ["# Généré par outils/options_off.py --ecrire depuis la colonne « %s » de %s." % (COLONNE, REGISTRE),
              "# Ne pas modifier à la main : seuls les mots d'Ocyan remplissent la colonne (CI rouge si ce fichier diffère).",
              "decide_off:"]
    for n in sorted(decide, key=int):
        lignes.append('  "%s": %s' % (n, json.dumps(decide[n], ensure_ascii=False)))
    return "\n".join(lignes) + "\n"


def noms(option):
    """Noms sous lesquels une option peut être citée dans la colonne : entre accents graves, sinon sa liste."""
    graves = re.findall(r"`([^`]+)`", option)
    if graves:
        return [g.strip() for g in graves if g.strip()]
    return [p.strip() for p in re.split(r",| et ", option) if len(p.strip()) >= 3]


def cartes(fichiers=None):
    out = []
    for f in sorted(fichiers if fichiers is not None else glob.glob(os.path.join(RACINE, CARTES))):
        nom = os.path.relpath(f, RACINE)
        if nom.endswith("MODELE.md"):
            continue
        t = open(f, encoding="utf-8").read()
        m = re.search(r"ligne du\s+registre\s*\**\s*(\d+)", t)
        ligne = m.group(1) if m else ""
        for l in t.splitlines():
            c = cellules(l) if l.startswith("|") else []
            if len(c) >= 4 and c[3].upper().startswith("OFF"):
                out.append({"cle": "%s:%s" % (nom, c[0]), "ligne": ligne, "option": c[0], "noms": noms(c[0]),
                            "source": nom})
    return out


def config(fichiers=None):
    if fichiers is None:
        fichiers = [p for motif in ("roles/*/defaults/*.yml", "group_vars/**/*.yml", "host_vars/**/*.yml")
                    for p in glob.glob(os.path.join(RACINE, motif), recursive=True)]
    out = []
    for f in sorted(fichiers):
        nom = os.path.relpath(f, RACINE)
        t = open(f, encoding="utf-8").read()
        m = re.search(r"^#\s*(\d+)\s", t, re.M)
        for l in t.splitlines():
            x = INTERRUPTEUR.match(l)
            if x:
                out.append({"cle": "%s:%s" % (nom, x.group(1)), "ligne": m.group(1) if m else "", "option": x.group(1),
                            "noms": [x.group(1)], "source": nom})
    return out


def decidee(o, decide):
    texte = decide.get(o["ligne"], "").lower()
    return bool(texte) and any(n.lower() in texte for n in o["noms"])


def lire_dette(texte):
    return [json.loads(x) for x in re.findall(r'^\s*-\s*(".*")\s*$', texte or "", re.M)]


def yaml_dette(cles):
    lignes = ["# Cliquet d'Ocyan (19/12) : options OFF sans sa décision trouvées à la pose de la règle Conftest (module 158).",
              "# Cette liste peut seulement rétrécir : une ligne ajoutée rend la CI rouge (outils/options_off.py --cliquet).",
              "# Une ligne sort quand son option est allumée par son module, ou quand Ocyan la décide OFF dans la colonne.",
              "dette:"]
    lignes += ["  - %s" % json.dumps(c, ensure_ascii=False) for c in sorted(cles)]
    return "\n".join(lignes) + "\n"


def a_la_base(chemin):
    r = subprocess.run(["git", "-C", RACINE, "show", "%s:%s" % (os.environ.get("BASE") or "HEAD^1", chemin)],
                       capture_output=True, text=True, check=True)
    return r.stdout


def entree(touches=None):
    """Entrée de Conftest. touches = fichiers changés ([R-28]) : seulement leurs options, et celles dont la décision
    d'Ocyan ou la ligne de dette a changé ; None = toutes (fin de chapitre)."""
    decide = colonne(lire(REGISTRE))
    dette = lire_dette(lire(DETTE)) if os.path.exists(os.path.join(RACINE, DETTE)) else []
    options = cartes() + config()
    if touches is not None:
        avant = colonne(a_la_base(REGISTRE)) if REGISTRE in touches else decide
        lignes = {n for n in set(avant) | set(decide) if avant.get(n) != decide.get(n)}
        cles = set(dette) ^ set(lire_dette(a_la_base(DETTE))) if DETTE in touches else set()
        options = [o for o in options if o["source"] in touches or o["ligne"] in lignes or o["cle"] in cles]
        gardees = {o["cle"] for o in options} | cles
        dette = [c for c in dette if c in gardees or c.split(":", 1)[0] in touches]
    return {"decide_off": decide, "options_off": options, "dette": dette}


def touches_ci():
    t = os.environ.get("TOUCHES")
    if not t or os.environ.get("COMPLET") == "true":
        return None
    with open(t, encoding="utf-8") as f:
        return {l.strip() for l in f if l.strip()}


def dette_main():
    try:
        subprocess.run(["git", "-C", RACINE, "fetch", "-q", "--depth", "1", "origin", "main"], check=True,
                       capture_output=True, timeout=120)
        r = subprocess.run(["git", "-C", RACINE, "show", "FETCH_HEAD:" + DETTE], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        try:
            with urllib.request.urlopen(DEPOT_BRUT + DETTE, timeout=30) as r:
                return r.read().decode("utf-8")
        except Exception as e:  # 404 : fichier absent de main (pose de la règle)
            return None if "404" in str(e) else ""


def cliquet(ici, base):
    """Lignes de la dette d'ici absentes de celle de main (base None = fichier absent de main : pose, tout passe)."""
    if base is None:
        return []
    return sorted(set(lire_dette(ici)) - set(lire_dette(base)))


def tester():
    reg = ("| # | Module | " + COLONNE + " | x |\n|---|---|---|---|\n"
           "| 278 | Scrapling | mode anti-robot (`stealth`) éteint, Ocyan « OUI » | a |\n| 12 | X | aucune | b |\n")
    d = colonne(reg)
    assert d == {"278": "mode anti-robot (`stealth`) éteint, Ocyan « OUI »"}, d
    assert "decide_off:" in yaml_decide(d) and '"278"' in yaml_decide(d)
    assert noms("snapshot, delete_series, clean_tombstones") == ["snapshot", "delete_series", "clean_tombstones"]
    assert noms("représentation `OpenAI`") == ["OpenAI"]
    assert decidee({"ligne": "278", "noms": ["stealth"]}, d)
    assert not decidee({"ligne": "278", "noms": ["proxy"]}, d)
    assert not decidee({"ligne": "12", "noms": ["x"]}, d)
    assert INTERRUPTEUR.match("ccr_actif: false") and not INTERRUPTEUR.match("ccr_actif: true")
    assert INTERRUPTEUR.match("  cache_enabled: false  # raison")
    dt = yaml_dette(["a:b", "c:d"])
    assert lire_dette(dt) == ["a:b", "c:d"]
    assert cliquet(yaml_dette(["a:b", "e:f"]), dt) == ["e:f"]
    assert cliquet(yaml_dette(["a:b"]), dt) == []
    assert cliquet(dt, None) == []
    print("OPTIONS_OFF_TEST_OK")


def main(a):
    if not a or a[0] == "--tester":
        return tester()
    if a[0] == "--ecrire":
        open(os.path.join(RACINE, DECIDE), "w", encoding="utf-8").write(yaml_decide(colonne(lire(REGISTRE))))
    elif a[0] == "--verifier":
        attendu = yaml_decide(colonne(lire(REGISTRE)))
        if lire(DECIDE) != attendu:
            sys.exit("FAUX %s ne reprend pas la colonne « %s » : python3 outils/options_off.py --ecrire" % (DECIDE, COLONNE))
        print("DECIDE_OFF_OK")
    elif a[0] == "--entree":
        json.dump(entree(touches_ci()), open(a[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elif a[0] == "--temoin":
        json.dump({"decide_off": {"278": "mode anti-robot éteint"}, "dette": [],
                   "options_off": [{"cle": "temoin:option-eteinte", "ligne": "278", "option": "option-eteinte",
                                    "noms": ["option-eteinte"], "source": "témoin"}]},
                  open(a[1], "w", encoding="utf-8"), ensure_ascii=False)
    elif a[0] == "--cliquet":
        neuves = cliquet(lire(DETTE), dette_main())
        if neuves:
            sys.exit("FAUX cliquet : %s gagne des lignes (la dette ne peut que rétrécir) : %s" % (DETTE, neuves))
        print("CLIQUET_OK")
    elif a[0] == "--dette-initiale":
        e = entree()
        open(os.path.join(RACINE, DETTE), "w", encoding="utf-8").write(
            yaml_dette([o["cle"] for o in e["options_off"] if not decidee(o, e["decide_off"])]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
