"""Module 173 MoneyPrinterTurbo jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour un court VERTICAL FINI
(flux vidéo 9:16 + flux audio + durée réelle), tâche réellement terminée.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/mpt_canari.py absent) et passe
ici. Vérifie la LOGIQUE métier (montage_ok, tache_terminee, extraire_chemin_video, extraire_script, script_via_glm) sans
le service, sans ffmpeg ni réseau : une vraie vidéo verticale voix+sous-titres -> vert ; horizontale, sans audio, trop
courte, tâche en échec ou sans rendu -> rouge. Et la VRAIE entrée métier sujet -> script par GLM (porte agentgateway,
voie OpenAI) est prouvée sur http faux. C'est ce qui empêche un fichier vide ou une tâche ratée de passer pour un vrai
montage."""
import importlib.util

from conftest import RACINE

SCRIPT = RACINE + "/roles/verite/files/mpt_canari.py"


def _module():
    spec = importlib.util.spec_from_file_location("mpt_canari", SCRIPT)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---- montage_ok : vertical + audio + durée ----

def test_ok_si_vertical_audio_duree():
    m = _module()
    assert m.montage_ok(1080, 1920, True, 18.5) is True


def test_rouge_si_horizontal():
    m = _module()
    assert m.montage_ok(1920, 1080, True, 18.5) is False


def test_rouge_si_carre():
    m = _module()
    assert m.montage_ok(1080, 1080, True, 18.5) is False


def test_rouge_si_sans_audio():
    m = _module()
    assert m.montage_ok(1080, 1920, False, 18.5) is False


def test_rouge_si_trop_court():
    m = _module()
    assert m.montage_ok(1080, 1920, True, 0.4) is False


def test_rouge_si_dimensions_illisibles():
    m = _module()
    assert m.montage_ok("", "", True, 18.5) is False
    assert m.montage_ok(0, 0, True, 18.5) is False
    assert m.montage_ok(1080, 1920, True, "abc") is False


# ---- tache_terminee : (fini, echoue) ----

def test_tache_finie_succes():
    m = _module()
    assert m.tache_terminee({"state": 1, "videos": ["tasks/x/final-1.mp4"]}) == (True, False)
    assert m.tache_terminee({"progress": 100, "combined_videos": ["tasks/x/combined-1.mp4"]}) == (True, False)


def test_tache_echec_state_negatif():
    m = _module()
    assert m.tache_terminee({"state": -1}) == (True, True)


def test_tache_echec_champ_error():
    m = _module()
    assert m.tache_terminee({"state": 4, "error": "script vide"}) == (True, True)


def test_tache_en_cours():
    m = _module()
    assert m.tache_terminee({"state": 4, "progress": 40}) == (False, False)
    # state 1 mais aucune vidéo rendue : pas encore fini
    assert m.tache_terminee({"state": 1, "videos": []}) == (False, False)


def test_tache_terminee_entree_invalide():
    m = _module()
    assert m.tache_terminee(None) == (False, False)


# ---- extraire_chemin_video ----

def test_extraire_depuis_url_absolue():
    m = _module()
    t = {"videos": ["http://10.0.0.1:8080/tasks/abc/final-1.mp4"]}
    assert m.extraire_chemin_video(t) == "abc/final-1.mp4"


def test_extraire_depuis_chemin_relatif():
    m = _module()
    t = {"videos": ["/tasks/abc/final-1.mp4"]}
    assert m.extraire_chemin_video(t) == "abc/final-1.mp4"


def test_extraire_combined_si_pas_de_videos():
    m = _module()
    t = {"combined_videos": ["tasks/abc/combined-1.mp4"]}
    assert m.extraire_chemin_video(t) == "abc/combined-1.mp4"


def test_extraire_rien_si_absent():
    m = _module()
    assert m.extraire_chemin_video({"videos": []}) is None
    assert m.extraire_chemin_video({}) is None
    assert m.extraire_chemin_video(None) is None


# ---- url_rendu / telecharger : la vidéo finie est servie en STATIQUE à la racine ----
# MoneyPrinterTurbo renvoie dans la tâche videos=['/tasks/<id>/final-1.mp4'] et sert ce fichier en
# statique à la racine du service, PAS sous /api/v1/download/. Honorer /api/v1/download/<chemin>
# donne 404 (prouvé en direct) : le téléchargement doit suivre le chemin que le service annonce,
# résolu contre l'adresse découverte par Nomad.

def test_url_rendu_chemin_statique_racine():
    m = _module()
    assert m.url_rendu("http://10.0.0.1:8080/api/v1",
                       "tasks/abc/final-1.mp4") == "http://10.0.0.1:8080/tasks/abc/final-1.mp4"
    # un chemin avec slash de tête (tel quel dans videos[]) est aussi résolu à la racine, sans //
    assert m.url_rendu("http://10.0.0.1:8080/api/v1",
                       "/tasks/abc/final-1.mp4") == "http://10.0.0.1:8080/tasks/abc/final-1.mp4"
    # jamais sous /api/v1/download/
    assert "/download/" not in m.url_rendu("http://10.0.0.1:8080/api/v1", "tasks/abc/final-1.mp4")


def test_telecharger_suit_le_chemin_du_service():
    m = _module()
    import os
    import tempfile
    vu = {}

    def faux_http(url, method="GET", data=None, headers=None, timeout=60):
        vu["url"] = url
        return 200, b"VIDEO-BYTES"

    m._http = faux_http
    dest = os.path.join(tempfile.mkdtemp(), "rendu.mp4")
    m.telecharger("http://10.0.0.1:8080/api/v1", "tasks/abc/final-1.mp4", dest)
    assert vu["url"] == "http://10.0.0.1:8080/tasks/abc/final-1.mp4"
    with open(dest, "rb") as f:
        assert f.read() == b"VIDEO-BYTES"


def test_chemin_extrait_de_la_tache_puis_telecharge():
    """Les deux fonctions enchaînées, comme dans executer() : extraire_chemin_video retire 'tasks/', url_rendu doit le
    remettre. 02/01/2027 : chacune avait son test vert, ensemble elles demandaient /<id>/final-1.mp4 (404)."""
    m = _module()
    base = "http://10.0.0.1:8080/api/v1"
    attendu = "http://10.0.0.1:8080/tasks/abc/final-1.mp4"
    for uri in ("/tasks/abc/final-1.mp4", "tasks/abc/final-1.mp4", "http://10.0.0.9:80/tasks/abc/final-1.mp4"):
        assert m.url_rendu(base, m.extraire_chemin_video({"videos": [uri]})) == attendu


# ---- extraire_script / script_via_glm : SUJET -> SCRIPT par GLM (vraie entrée métier) ----
# Le canari monte le script ÉCRIT PAR GLM quand la porte agentgateway répond (voie OpenAI
# /chat/completions, joignable depuis la tour en 127.0.0.1:25798) ; sinon il retombe sur un
# script par défaut et le montage reste prouvé. On teste l'extraction (pure) et l'appel (http
# faux) sans réseau.

def test_extraire_script_openai():
    m = _module()
    rep = {"choices": [{"message": {"role": "assistant", "content": "  Phrase une. Phrase deux.  "}}]}
    assert m.extraire_script(rep) == "Phrase une. Phrase deux."
    # forme /completions historique (choix.text) prise en charge en repli
    assert m.extraire_script({"choices": [{"text": "Narration."}]}) == "Narration."


def test_extraire_script_vide_si_malforme():
    m = _module()
    assert m.extraire_script({}) == ""
    assert m.extraire_script({"choices": []}) == ""
    assert m.extraire_script(None) == ""
    assert m.extraire_script({"choices": [{"message": {"content": ""}}]}) == ""


def test_script_via_glm_ecrit_depuis_le_sujet():
    m = _module()
    vu = {}

    def faux_http(url, method="GET", data=None, headers=None, timeout=60):
        import json as _j
        vu["url"] = url
        vu["method"] = method
        vu["payload"] = _j.loads(data.decode())
        vu["headers"] = headers or {}
        return 200, b'{"choices": [{"message": {"content": "Sun fuels you. Go outside. Feel it."}}]}'

    m._http = faux_http
    script = m.script_via_glm("http://127.0.0.1:25798/v1", "glm-5-3-uncensored", "manuel",
                              "morning sunlight boosts energy")
    assert script == "Sun fuels you. Go outside. Feel it."
    assert vu["method"] == "POST"
    assert vu["url"].endswith("/v1/chat/completions")
    assert vu["payload"]["model"] == "glm-5-3-uncensored"
    assert vu["headers"].get("X-Porte-Appelant") == "manuel"
    # le SUJET réel est bien transmis au modèle (vraie entrée métier)
    assert "morning sunlight boosts energy" in vu["payload"]["messages"][-1]["content"]


# ---- demander_montage : scénario FOURNI (video_script) qui saute le LLM côté service ----
# MoneyPrinterTurbo écrit lui-même un script quand video_script est vide ; nous le FOURNISSONS
# (écrit par GLM côté canari, ou le script par défaut en repli) pour prouver le chemin de
# production complet voix TTS + sous-titres + assemblage ffmpeg -> court vertical. video_script
# non vide fait sauter l'écriture par LLM côté service.

def _capture_payload(m):
    import json as _j
    vu = {}

    def faux_http(url, method="GET", data=None, headers=None, timeout=60):
        vu["url"] = url
        vu["payload"] = _j.loads(data.decode()) if data else {}
        return 200, b'{"data": {"task_id": "t-canari"}}'

    m._http = faux_http
    return vu


def test_demander_montage_fournit_le_script():
    m = _module()
    vu = _capture_payload(m)
    tid = m.demander_montage("http://svc/api/v1", "sujet reel", "en-US-JennyNeural-Female",
                             "mat.mp4", "Phrase une. Phrase deux.")
    assert tid == "t-canari"
    assert vu["payload"]["video_script"] == "Phrase une. Phrase deux."
    assert vu["payload"]["video_subject"] == "sujet reel"
    assert vu["payload"]["video_source"] == "local"


def test_demander_montage_script_vide_par_defaut():
    m = _module()
    vu = _capture_payload(m)
    m.demander_montage("http://svc/api/v1", "sujet", "voix", "mat.mp4")
    assert vu["payload"]["video_script"] == ""
