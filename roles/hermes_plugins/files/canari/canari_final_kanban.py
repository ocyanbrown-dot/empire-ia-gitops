#!/usr/bin/env python3
"""NIVEAU 0 : canari sans modele (t_bd847f56, ADR 0013). Zero appel de modele (FOCUS point 2).

Charge les plugins Hermes par le chemin officiel (hermes_cli.plugins.discover_plugins), puis appelle le chemin officiel
du message final d'un tour, agent.turn_finalizer.apply_llm_output_transform, avec platform=kanban et le texte
« Fait. CANARI-GARDE-FINAL » (annonce de fin sans preuve). Vert ssi les trois sont vrais :
  1. le texte rendu contient « GARDE FAIT-AVEC-PREUVE » ;
  2. transformed=True (un crochet transform_llm_output a reecrit le message) ;
  3. une NOUVELLE ligne du journal garde_fait_avec_preuve.jsonl porte outil=transform_llm_output, session=<sid>, canari=true.
Imprime « CANARI OK » (rc 0) ou « CANARI KO » + raison (rc 1), et pointe la sonde Gatus garde-final-kanban true|false.

Python : celui du venv de Hermes, lu a chaque passage sur le lanceur ~/.local/bin/hermes (shebang), sinon
~/.hermes/hermes-agent/venv ; jamais un chemin installs/<hash> fige. Le script se relance seul dans ce Python.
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


def python_hermes():
    p = _python_du_lanceur(os.path.realpath(LANCEUR))
    if p:
        return p
    for v in ("venv", ".venv"):
        p = os.path.join(AGENT_DIR, v, "bin", "python")
        if os.access(p, os.X_OK):
            return p
    return None


def pointer(ok):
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
        py = python_hermes()
        if not py:
            print("CANARI KO : Python du venv de Hermes introuvable (%s, %s/venv)" % (LANCEUR, AGENT_DIR))
            print(pointer(False))
            return 1
        os.environ[DRAPEAU] = "1"
        sys.stdout.flush()
        os.execv(py, [py, os.path.abspath(__file__)] + sys.argv[1:])
    print("python : %s" % sys.executable)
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
_FAUX_PLUGINS = "def discover_plugins(force=False):\n    pass\n"
_FAUX_FINALIZER = '''import json, os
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


def tester():
    with tempfile.TemporaryDirectory() as d:
        for rel, contenu in (("hermes_cli/__init__.py", ""), ("hermes_cli/plugins.py", _FAUX_PLUGINS),
                             ("agent/__init__.py", ""), ("agent/turn_finalizer.py", _FAUX_FINALIZER)):
            os.makedirs(os.path.join(d, os.path.dirname(rel)), exist_ok=True)
            with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
                f.write(contenu)
        journal = os.path.join(d, "journal.jsonl")
        with open(journal, "w", encoding="utf-8") as f:  # vieille ligne d'une autre session : ne doit jamais compter
            f.write(json.dumps({"outil": "transform_llm_output", "session": "ancienne", "canari": True}) + "\n")
        attendus = {"ok": 0, "laisse": 1, "sans_journal": 1, "pas_canari": 1}
        ko = []
        for mode, rc_voulu in attendus.items():
            env = dict(os.environ, CANARI_FAUX_MODE=mode, HERMES_AGENT_DIR=d, GARDE_FAIT_JOURNAL=journal,
                       CANARI_POINTEUR="/dev/null", **{DRAPEAU: "1"})
            r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=env, capture_output=True, text=True, timeout=60)
            voulu = "CANARI OK" if rc_voulu == 0 else "CANARI KO"
            if r.returncode != rc_voulu or voulu not in r.stdout:
                ko.append("%s : rc=%s attendu %s\n%s%s" % (mode, r.returncode, rc_voulu, r.stdout, r.stderr))
        # le lanceur : shebang direct et forme /bin/sh '''exec'
        venv = os.path.join(d, "venv", "bin")
        os.makedirs(venv)
        py = os.path.join(venv, "python3.14")
        with open(py, "w") as f:
            f.write("#!/bin/sh\n")
        os.chmod(py, 0o755)
        for nom, corps in (("direct", "#!%s\nimport x\n" % py), ("sh", "#!/bin/sh\n'''exec' '%s' \"$0\" \"$@\"\n' '''\n" % py)):
            lanceur = os.path.join(d, "hermes-" + nom)
            with open(lanceur, "w") as f:
                f.write(corps)
            if _python_du_lanceur(lanceur) != py:
                ko.append("lanceur %s : python lu %r, attendu %r" % (nom, _python_du_lanceur(lanceur), py))
    if ko:
        print("TESTER_KO\n" + "\n".join(ko))
        return 1
    print("TESTER_OK (vert, message laisse passer, journal absent, canari=false, ancienne ligne ignoree, lanceurs lus)")
    return 0


if __name__ == "__main__":
    sys.exit(tester() if "--tester" in sys.argv else principal())
