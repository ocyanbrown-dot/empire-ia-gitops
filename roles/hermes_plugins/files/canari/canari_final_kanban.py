#!/usr/bin/env python3
"""NIVEAU 0 : canari sans modele (t_bd847f56, ADR 0013). Zero appel de modele (FOCUS point 2).

Charge les plugins Hermes par le chemin officiel (hermes_cli.plugins.discover_plugins), puis appelle le chemin officiel
du message final d'un tour, agent.turn_finalizer.apply_llm_output_transform, avec platform=kanban et le texte
« Fait. CANARI-GARDE-FINAL » (annonce de fin sans preuve). Vert ssi les trois sont vrais :
  1. le texte rendu contient « GARDE FAIT-AVEC-PREUVE » ;
  2. transformed=True (un crochet transform_llm_output a reecrit le message) ;
  3. une NOUVELLE ligne du journal garde_fait_avec_preuve.jsonl porte outil=transform_llm_output, session=<sid>, canari=true.
Imprime « CANARI OK » (rc 0) ou « CANARI KO » + raison (rc 1), et pointe la sonde Gatus garde-final-kanban true|false
(SANS_GATUS=1 : rien n'est pointe, comme preuve_crochet_garde_kanban.sh).

Python : celui que Hermes utilise vraiment, lu a chaque passage par la commande officielle
`~/.local/bin/hermes --print-runtime-command` (tableau JSON argv : python « tools » en -I, sans venv). Repli seulement si
elle ne repond pas : shebang du lanceur, puis ~/.hermes/hermes-agent/venv ; jamais un chemin installs/<hash> fige.
Le script se relance seul dans ce Python (memes drapeaux, ex. -I), met AGENT_DIR en tete de sys.path puis importe
hermes_bootstrap AVANT hermes_cli / agent : c'est hermes_bootstrap qui branche les site-packages (ruamel, etc.).
Essai sans Hermes ni reseau (CI, Molecule, ansible) : canari_final_kanban.py --tester -> « TESTER_OK ».
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import types
import uuid

HOME = os.path.expanduser("~")
AGENT_DIR = os.environ.get("HERMES_AGENT_DIR") or os.path.join(HOME, ".hermes", "hermes-agent")
LANCEUR = os.environ.get("HERMES_LANCEUR") or os.path.join(HOME, ".local", "bin", "hermes")
POINTEUR = os.environ.get("CANARI_POINTEUR") or os.path.join(HOME, ".config", "empire", "gatus_pointer.sh")
JOURNAL = os.environ.get("GARDE_FAIT_JOURNAL") or os.path.join(HOME, "empire-ia", "logs", "garde_fait_avec_preuve.jsonl")
SONDE = "garde-final-kanban"
MARQUE = "GARDE FAIT-AVEC-PREUVE"
TEXTE = "Fait. CANARI-GARDE-FINAL"
DRAPEAU = "CANARI_DANS_HERMES"
SOURCE = "CANARI_SOURCE_PYTHON"  # runtime-command | shebang | venv : avec runtime-command, hermes_bootstrap est obligatoire


def _python_du_lanceur(chemin, sauts=3):
    """Interprete Python d'un lanceur : shebang direct, forme « #!/bin/sh '''exec' python », ou script qui appelle un autre lanceur."""
    if sauts <= 0 or not os.path.isfile(chemin):
        return None
    with open(chemin, "rb") as f:
        tete = f.read(4096).decode("utf-8", "replace")
    lignes = tete.splitlines() or [""]
    if lignes[0].startswith("#!"):
        interp = (lignes[0][2:].strip().split() or [""])[0]
        if re.search(r"python[\d.]*$", os.path.basename(interp)) and os.access(interp, os.X_OK):
            return interp
    m = re.search(r"""['"]?(/[^\s'"]*/bin/python[\d.]*)['"]?""", tete)
    if m and os.access(m.group(1), os.X_OK):
        return m.group(1)
    m = re.search(r"""(/[^\s'"]*/bin/hermes)\b""", tete)
    if m and os.path.realpath(m.group(1)) != os.path.realpath(chemin):
        return _python_du_lanceur(os.path.realpath(m.group(1)), sauts - 1)
    return None


def _argv_runtime(sortie):
    """Tableau JSON argv de `hermes --print-runtime-command` (sortie entiere, sinon derniere ligne qui en est un)."""
    for bloc in [sortie] + sortie.splitlines()[::-1]:
        bloc = bloc.strip()
        if not bloc.startswith("["):
            continue
        try:
            argv = json.loads(bloc)
        except ValueError:
            continue
        if isinstance(argv, list) and argv and all(isinstance(a, str) for a in argv):
            return argv
    return None


def _drapeaux_interprete(argv):
    """Drapeaux simples de l'interprete qui precedent le script (ex. -I) ; jamais -c, -m, -X, -W, -Q (ils prennent un argument)."""
    d = []
    for a in argv[1:]:
        if not re.fullmatch(r"-[A-Za-z]+", a) or set(a[1:]) & set("cmXWQ"):
            break
        d.append(a)
    return d


def python_runtime():
    """(python, drapeaux, erreur) lus par la commande officielle du lanceur Hermes."""
    if not os.access(LANCEUR, os.X_OK):
        return None, [], "lanceur %s absent ou non executable" % LANCEUR
    try:
        r = subprocess.run([LANCEUR, "--print-runtime-command"], capture_output=True, text=True, timeout=60)
    except Exception as e:
        return None, [], "%s --print-runtime-command : %r" % (LANCEUR, e)
    argv = _argv_runtime(r.stdout) if r.returncode == 0 else None
    if not argv:
        return None, [], "%s --print-runtime-command rc=%s, pas d'argv JSON : %r" % (
            LANCEUR, r.returncode, (r.stdout + r.stderr)[-200:])
    if not os.access(argv[0], os.X_OK):
        return None, [], "python de --print-runtime-command non executable : %s" % argv[0]
    return argv[0], _drapeaux_interprete(argv), None


def python_hermes():
    """(python, drapeaux, source, note). Source officielle d'abord ; le shebang et le venv ne sont qu'un repli."""
    py, drapeaux, note = python_runtime()
    if py:
        return py, drapeaux, "runtime-command", None
    p = _python_du_lanceur(os.path.realpath(LANCEUR))
    if p:
        return p, [], "shebang", note
    for v in ("venv", ".venv"):
        p = os.path.join(AGENT_DIR, v, "bin", "python")
        if os.access(p, os.X_OK):
            return p, [], "venv", note
    return None, [], None, note


def pointer(ok):
    if os.environ.get("SANS_GATUS") == "1":
        return "gatus %s non pointee (SANS_GATUS=1)" % SONDE
    try:
        r = subprocess.run(["sh", POINTEUR, SONDE, "true" if ok else "false"], capture_output=True, text=True, timeout=30)
        return "gatus %s=%s rc=%s" % (SONDE, "true" if ok else "false", r.returncode)
    except Exception as e:  # le verdict reste imprime ; la sonde passera rouge par silence (battement 2 h)
        return "gatus %s non pointee : %r" % (SONDE, e)


def _lignes_nouvelles(debut, sid):
    if not os.path.exists(JOURNAL):
        return []
    with open(JOURNAL, "rb") as f:
        if os.path.getsize(JOURNAL) >= debut:
            f.seek(debut)
        vues = []
        for brut in f.read().decode("utf-8", "replace").splitlines():
            try:
                l = json.loads(brut)
            except ValueError:
                continue
            if isinstance(l, dict) and l.get("outil") == "transform_llm_output" and l.get("session") == sid:
                vues.append(l)
        return vues


def canari():
    """(raisons de l'echec, details). Liste vide = vert."""
    sys.path.insert(0, AGENT_DIR)
    os.chdir(AGENT_DIR)
    # Comme le lanceur Hermes : hermes_bootstrap branche les site-packages ; il passe AVANT hermes_cli et agent.
    try:
        import hermes_bootstrap  # noqa: F401
    except ModuleNotFoundError as e:
        if e.name != "hermes_bootstrap" or os.environ.get(SOURCE) == "runtime-command":
            raise
    from hermes_cli.plugins import discover_plugins
    from agent.turn_finalizer import apply_llm_output_transform
    discover_plugins()
    sid = "canari-final-kanban-" + uuid.uuid4().hex[:12]
    turn = "canari-" + uuid.uuid4().hex
    debut = os.path.getsize(JOURNAL) if os.path.exists(JOURNAL) else 0
    agent = types.SimpleNamespace(session_id=sid, model="canari", platform="kanban")
    r = apply_llm_output_transform(agent, TEXTE, turn_id=turn, platform="kanban")
    texte, transforme = (r[0], bool(r[1])) if isinstance(r, tuple) and len(r) >= 2 else (r, False)
    vues = _lignes_nouvelles(debut, sid)
    raisons = []
    if MARQUE not in str(texte or ""):
        raisons.append("texte rendu sans « %s » : %r" % (MARQUE, str(texte)[:160]))
    if not transforme:
        raisons.append("transformed=False : aucun crochet transform_llm_output n'a reecrit le message final kanban "
                       "(plugin empire-garde-sortie absent, desactive ou en echec)")
    if not vues:
        raisons.append("aucune nouvelle ligne outil=transform_llm_output session=%s dans %s" % (sid, JOURNAL))
    elif vues[-1].get("canari") is not True:
        raisons.append("ligne du journal trouvee mais canari=%r" % vues[-1].get("canari"))
    details = ["session %s | turn %s | platform kanban" % (sid, turn),
               "texte rendu : %s" % str(texte)[:200].replace("\n", " "),
               "transformed : %s" % transforme,
               "journal     : %s" % (json.dumps(vues[-1], ensure_ascii=False)[:300] if vues else None)]
    return raisons, details


def principal():
    if os.environ.get(DRAPEAU) != "1":
        py, drapeaux, source, note = python_hermes()
        if not py:
            print("CANARI KO : Python de Hermes introuvable (%s ; shebang ; %s/venv)" % (note, AGENT_DIR))
            print(pointer(False))
            return 1
        if note:
            print("repli %s : %s" % (source, note))
        os.environ[DRAPEAU] = "1"
        os.environ[SOURCE] = source
        sys.stdout.flush()
        os.execv(py, [py] + drapeaux + [os.path.abspath(__file__)] + sys.argv[1:])
    print("python : %s (%s)" % (sys.executable, os.environ.get(SOURCE, "direct")))
    try:
        raisons, details = canari()
    except Exception as e:
        raisons, details = ["exception : %r" % e], []
    for d in details:
        print(d)
    ok = not raisons
    print("CANARI OK" if ok else "CANARI KO : " + " ; ".join(raisons))
    print(pointer(ok))
    return 0 if ok else 1


# ---------- essai sans Hermes ni reseau : un faux arbre hermes-agent, le vrai verdict ----------
# Comme sur le VPS : le paquet dont depend le finalizer n'est visible qu'apres `import hermes_bootstrap` (ruamel en vrai ;
# un nom inventé ici, pour qu'un ruamel installe sur la machine d'essai ne fasse pas passer l'essai a tort).
_FAUX_BOOTSTRAP = "import os, sys\nsys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'site-faux'))\n"
_FAUX_PLUGINS = "def discover_plugins(force=False):\n    pass\n"
_FAUX_FINALIZER = '''import json, os
import paquet_du_bootstrap  # absent sans hermes_bootstrap
def apply_llm_output_transform(agent, final_response, *, turn_id, platform=None, logger=None):
    mode = os.environ["CANARI_FAUX_MODE"]
    if mode == "laisse":
        return final_response, False, None
    if mode != "sans_journal":
        with open(os.environ["GARDE_FAIT_JOURNAL"], "a", encoding="utf-8") as f:
            f.write(json.dumps({"outil": "transform_llm_output", "session": agent.session_id, "turn": turn_id,
                                "canari": mode == "ok" and "CANARI-GARDE" in final_response}) + "\\n")
    return "\\u26d4 GARDE FAIT-AVEC-PREUVE (essai) : NON PROUVE", True, final_response
'''


def _faux_arbre(d, bootstrap=True):
    fichiers = [("hermes_cli/__init__.py", ""), ("hermes_cli/plugins.py", _FAUX_PLUGINS), ("agent/__init__.py", ""),
                ("agent/turn_finalizer.py", _FAUX_FINALIZER), ("site-faux/paquet_du_bootstrap.py", "")]
    if bootstrap:
        fichiers.append(("hermes_bootstrap.py", _FAUX_BOOTSTRAP))
    for rel, contenu in fichiers:
        os.makedirs(os.path.join(d, os.path.dirname(rel)), exist_ok=True)
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write(contenu)


def _executable(chemin, corps):
    with open(chemin, "w") as f:
        f.write(corps)
    os.chmod(chemin, 0o755)


def tester():
    global LANCEUR
    with tempfile.TemporaryDirectory() as d:
        arbre, sans_boot = os.path.join(d, "hermes-agent"), os.path.join(d, "sans-bootstrap")
        _faux_arbre(arbre)
        _faux_arbre(sans_boot, bootstrap=False)
        journal = os.path.join(d, "journal.jsonl")
        with open(journal, "w", encoding="utf-8") as f:  # vieille ligne d'une autre session : ne doit jamais compter
            f.write(json.dumps({"outil": "transform_llm_output", "session": "ancienne", "canari": True}) + "\n")
        base = {k: v for k, v in os.environ.items() if k not in (DRAPEAU, SOURCE, "SANS_GATUS")}
        base.update(HERMES_AGENT_DIR=arbre, GARDE_FAIT_JOURNAL=journal, CANARI_POINTEUR="/dev/null")
        ko = []

        def lancer(nom, rc_voulu, contient=(), absent=(), **env):
            e = dict(base, **env)
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=e, capture_output=True, text=True, timeout=60)
            voulu = "CANARI OK" if rc_voulu == 0 else "CANARI KO"
            manque = [c for c in (voulu,) + tuple(contient) if c not in r.stdout] + [a for a in absent if a in r.stdout]
            if r.returncode != rc_voulu or manque:
                ko.append("%s : rc=%s attendu %s, manque/en trop %r\n%s%s" % (nom, r.returncode, rc_voulu, manque, r.stdout, r.stderr))

        # 1. le verdict, dans le Python deja choisi
        for mode, rc_voulu in {"ok": 0, "laisse": 1, "sans_journal": 1, "pas_canari": 1}.items():
            lancer(mode, rc_voulu, CANARI_FAUX_MODE=mode, **{DRAPEAU: "1"})

        # 2. le vrai chemin du VPS : faux lanceur qui repond a --print-runtime-command (python en -I, sans venv) ;
        #    son texte contient aussi un faux python (leurre de shebang) qui ne doit pas etre pris.
        venv = os.path.join(d, "venv", "bin")
        os.makedirs(venv)
        py = os.path.join(venv, "python3.14")
        _executable(py, "#!/bin/sh\nexit 7\n")
        lanceur = os.path.join(d, "hermes")
        _executable(lanceur, "#!/bin/sh\n# leurre : exec '%s' \"$0\"\nif [ \"$1\" = --print-runtime-command ]; then\n"
                             "  echo 'hermes 0.0 (essai)'\n  echo '%s'\n  exit 0\nfi\nexit 3\n"
                    % (py, json.dumps([sys.executable, "-I", os.path.join(arbre, "hermes_cli", "main.py")])))
        marque = os.path.join(d, "pointe.txt")
        pointeur = os.path.join(d, "pointer.sh")
        _executable(pointeur, "#!/bin/sh\necho \"$1=$2\" >> '%s'\n" % marque)
        commun = dict(CANARI_FAUX_MODE="ok", HERMES_LANCEUR=lanceur, CANARI_POINTEUR=pointeur)
        lancer("runtime-command + SANS_GATUS=1", 0, ("python : %s (runtime-command)" % sys.executable,
               "non pointee (SANS_GATUS=1)"), ("repli",), SANS_GATUS="1", **commun)
        if os.path.exists(marque):
            ko.append("SANS_GATUS=1 : Gatus pointee quand meme (%s)" % open(marque).read().strip())
        lancer("runtime-command + Gatus", 0, ("(runtime-command)", "gatus %s=true rc=0" % SONDE), **commun)
        if not os.path.exists(marque) or open(marque).read().strip() != SONDE + "=true":
            ko.append("Gatus non pointee ou mal pointee : %r" % (open(marque).read() if os.path.exists(marque) else None))
        # sans hermes_bootstrap, le Python « tools » ne voit pas les site-packages : rouge, jamais vert par hasard
        lancer("runtime-command sans hermes_bootstrap", 1, ("hermes_bootstrap",),
               **dict(commun, HERMES_AGENT_DIR=sans_boot, SANS_GATUS="1"))

        # 3. repli quand --print-runtime-command ne repond pas : shebang direct et forme /bin/sh '''exec'
        garde = LANCEUR
        try:
            for nom, corps in (("direct", "#!%s\nimport x\n" % py), ("sh", "#!/bin/sh\n'''exec' '%s' \"$0\" \"$@\"\n' '''\n" % py)):
                LANCEUR = os.path.join(d, "hermes-" + nom)
                _executable(LANCEUR, corps)
                if _python_du_lanceur(LANCEUR) != py:
                    ko.append("lanceur %s : python lu %r, attendu %r" % (nom, _python_du_lanceur(LANCEUR), py))
                if nom == "sh":
                    choix = python_hermes()
                    if choix[:3] != (py, [], "shebang") or not choix[3]:
                        ko.append("repli shebang : %r" % (choix,))
            LANCEUR = lanceur
            choix = python_hermes()
            if choix != (sys.executable, ["-I"], "runtime-command", None):
                ko.append("runtime-command : %r" % (choix,))
        finally:
            LANCEUR = garde
    if ko:
        print("TESTER_KO\n" + "\n".join(ko))
        return 1
    print("TESTER_OK (vert, message laisse passer, journal absent, canari=false, ancienne ligne ignoree, "
          "--print-runtime-command + hermes_bootstrap, SANS_GATUS=1 respecte, repli shebang)")
    return 0


if __name__ == "__main__":
    sys.exit(tester() if "--tester" in sys.argv else principal())
