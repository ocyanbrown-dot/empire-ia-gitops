"""Module 173 MoneyPrinterTurbo jusqu'à EN SERVICE : la sonde canari ne pousse vert que pour un court VERTICAL FINI
(flux vidéo 9:16 + flux audio + durée réelle), tâche réellement terminée.

Preuve rouge-vert (ci/preuve_rouge_vert.py, [F-16]) : échoue sur main (roles/verite/files/mpt_canari.py absent) et passe
ici. Vérifie la LOGIQUE métier (montage_ok, tache_terminee, extraire_chemin_video) sans le service, sans ffmpeg ni
réseau : une vraie vidéo verticale voix+sous-titres -> vert ; horizontale, sans audio, trop courte, tâche en échec ou
sans rendu -> rouge. C'est ce qui empêche un fichier vide ou une tâche ratée de passer pour un vrai montage."""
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
    assert m.extraire_chemin_video(t) == "tasks/abc/final-1.mp4"


def test_extraire_depuis_chemin_relatif():
    m = _module()
    t = {"videos": ["/tasks/abc/final-1.mp4"]}
    assert m.extraire_chemin_video(t) == "tasks/abc/final-1.mp4"


def test_extraire_combined_si_pas_de_videos():
    m = _module()
    t = {"combined_videos": ["tasks/abc/combined-1.mp4"]}
    assert m.extraire_chemin_video(t) == "tasks/abc/combined-1.mp4"


def test_extraire_rien_si_absent():
    m = _module()
    assert m.extraire_chemin_video({"videos": []}) is None
    assert m.extraire_chemin_video({}) is None
    assert m.extraire_chemin_video(None) is None


# ---- demander_montage : scénario FOURNI (video_script) qui saute le LLM ----
# La passerelle LLM n'est pas joignable hors du VPS (agentgateway lié à 127.0.0.1:5798) ; le vrai
# métier de montage (voix TTS + sous-titres + assemblage ffmpeg -> court vertical) se prouve avec un
# script FOURNI. video_script non vide fait sauter l'écriture par LLM côté MoneyPrinterTurbo.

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
