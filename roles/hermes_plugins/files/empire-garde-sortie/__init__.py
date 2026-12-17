# NIVEAU 1 : regex fixes. Zero modele ; fail-open (jamais d'exception vers Hermes).
"""Plugin Hermes empire-garde-sortie : crochet transform_llm_output -> regle r25 (regle.py importee par chemin)."""
import importlib.util
import json
import os
import re
import subprocess
import threading
import time
import unicodedata

REGLE = os.path.expanduser("~/empire-ia/vole/garde_sortie/regle.py")
PERIME = os.path.expanduser("~/empire-ia/vole/garde_sortie/perime.py")
JOURNAL = os.path.expanduser("~/empire-ia/logs/garde_sortie.jsonl")
POINTEUR = os.path.expanduser("~/.config/empire/gatus_pointer.sh")
EXCLUES = {"kanban", "cron", "subagent"}
PAS_GATUS_S = 600
_verrou = threading.Lock()
_dernier_point = 0.0
_mod = None
_mod_perime = None
_mod_promesse = None
PROMESSE = os.path.expanduser("~/empire-ia/vole/garde_sortie/promesse.py")  # t_cb5c0bf4 : erreur_discours:promesse_sans_id
_dernier_cove = 0.0
# t_b36a141d : message final des workers kanban -> garde_fait_avec_preuve (meme regle que kanban_complete, ADR 0008)
GARDE_FAIT = os.path.expanduser("~/empire-ia/vole/evaluateurs-traces/garde_fait_avec_preuve.py")
JOURNAL_FAIT = os.environ.get("GARDE_FAIT_JOURNAL") or os.path.expanduser("~/empire-ia/logs/garde_fait_avec_preuve.jsonl")
_mod_fait = None


def _garde_fait():
    global _mod_fait
    if _mod_fait is None:
        s = importlib.util.spec_from_file_location("empire_garde_fait_avec_preuve", GARDE_FAIT)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _mod_fait = m
    return _mod_fait


def _kanban_final(texte, session_id, turn_id):
    """None si neutre/conforme ; sinon message final remplace par un refus sans annonce de fin + 1 ligne jsonl."""
    code, _out, err = _garde_fait().juger_texte(texte)
    if code != 1:
        return None
    try:
        os.makedirs(os.path.dirname(JOURNAL_FAIT), exist_ok=True)
        with open(JOURNAL_FAIT, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.time(), "outil": "transform_llm_output", "session": session_id, "turn": turn_id,
                                "tache": os.environ.get("HERMES_KANBAN_TASK"), "canari": "CANARI-GARDE" in texte,
                                "motif": err, "texte": texte[:500]}, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return ("⛔ GARDE FAIT-AVEC-PREUVE (t_b36a141d) : message final du worker retire, il annoncait la fin "
            "sans preuve verte (bloc ``` de sortie reelle, lien de run vert ou ligne de test). Statut : NON PROUVE. "
            "Texte d'origine : ~/empire-ia/logs/garde_fait_avec_preuve.jsonl")


def _regle():
    global _mod
    if _mod is None:
        s = importlib.util.spec_from_file_location("empire_garde_sortie_regle", REGLE)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _mod = m
    return _mod


def _perime():
    global _mod_perime
    if _mod_perime is None:
        s = importlib.util.spec_from_file_location("empire_garde_sortie_perime", PERIME)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _mod_perime = m
    return _mod_perime


def _promesse():
    global _mod_promesse
    if _mod_promesse is None:
        s = importlib.util.spec_from_file_location("empire_garde_sortie_promesse", PROMESSE)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _mod_promesse = m
    return _mod_promesse


_NEW = re.compile(r"pret\s+(?:pour|a)\s+(?:un\s+|le\s+)?(?:/new|nouvelle\s+session|new\b)|ready\s+(?:for|to)\s+/?new\b", re.I)
_PREUVE = re.compile(r"preuve|exit\s*0|sort\s*0|rc\s*=\s*0|code\s*0|sortie\s*0|\bpasse\s+0\b|sonde[^\n]{0,40}vert|vert[^\n]{0,30}sonde|"
                     r"(?:~|/)[\w./-]+\.(?:sh|py|md|json)\b|\bT\d+\.\.T?\d+|\d+\s*/\s*\d+\s+(?:ok|vert|conform)", re.I)


def _flag():
    """Seule regle gardee du filtre de mots (retire le 15/12 : le filtre « tu as raison » etait un symptome, remplace par le juge
    d'intention evals/intention_ocyan) : « pret pour /new » annonce sans preuve."""
    class _R:
        @staticmethod
        def verifier(texte):
            t = "".join(c for c in unicodedata.normalize("NFD", texte or "") if unicodedata.category(c) != "Mn").lower()
            if _NEW.search(t) and not _PREUVE.search(t):
                return False, "« pret pour /new » annonce sans preuve (chemin de script, exit 0, sonde verte) dans la reponse"
            return True, ""
    return _R


def _journal(platform, ok, raison, cove=None):
    try:
        os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
        with open(JOURNAL, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "platform": platform,
                                "ok": ok, "raison": raison, "cove": cove}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _pointer(nom="garde-sortie"):
    """Battement Gatus au plus 1 fois / 10 min par sonde, en thread (ne bloque jamais la reponse)."""
    global _dernier_point, _dernier_cove
    try:
        with _verrou:
            if nom == "garde-cove":
                if time.time() - _dernier_cove < PAS_GATUS_S:
                    return
                _dernier_cove = time.time()
            else:
                if time.time() - _dernier_point < PAS_GATUS_S:
                    return
                _dernier_point = time.time()

        def _go():
            try:
                subprocess.run([POINTEUR, nom, "true"], timeout=10,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        threading.Thread(target=_go, daemon=True).start()
    except Exception:
        pass


def transform_llm_output(response_text="", session_id="", model="", platform="", turn_id="", **kw):
    """None si conforme ou plateforme exclue ; sinon texte d'origine + ligne '⛔ GARDE r25 : <raison>'."""
    try:
        plat = (platform or "").strip().lower()
        if plat == "kanban" and isinstance(response_text, str) and response_text.strip():
            try:
                return _kanban_final(response_text, session_id, turn_id)
            except Exception:
                return None
        if plat in EXCLUES or not isinstance(response_text, str) or not response_text.strip():
            return None
        ok, raison = _regle().verifier(response_text)
        cove_ok, cove_raison = True, ""
        try:
            cove_ok, cove_raison = _perime().verifier(response_text)
            _pointer("garde-cove")
        except Exception:
            cove_ok, cove_raison = True, ""
        flag_ok, flag_raison = True, ""
        try:
            flag_ok, flag_raison = _flag().verifier(response_text)
        except Exception:
            flag_ok, flag_raison = True, ""
        prom_ok, prom_raison = True, ""
        try:
            prom_ok, prom_raison = _promesse().verifier(response_text)
        except Exception:
            prom_ok, prom_raison = True, ""
        _journal(plat, ok, raison if prom_ok else (raison + " | promesse: " + prom_raison), None if cove_ok else cove_raison)
        _pointer()
        if ok and cove_ok and flag_ok and prom_ok:
            return None
        sortie = response_text.rstrip()
        if not ok:
            sortie += "\n⛔ GARDE r25 : " + raison
        if not cove_ok:
            sortie += "\n⛔ GARDE CoVe : " + cove_raison + " -> corriger la reponse (etat perime interdit)"
        if not flag_ok:
            sortie += "\n⛔ GARDE FLAGORNERIE : " + flag_raison
        if not prom_ok:
            sortie += "\n⛔ GARDE PROMESSE : " + prom_raison
        return sortie
    except Exception:
        return None


def register(ctx):
    ctx.register_hook("transform_llm_output", transform_llm_output)
