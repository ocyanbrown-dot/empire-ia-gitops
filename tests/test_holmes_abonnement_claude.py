"""HolmesGPT (#388) branché sur l'abonnement Claude (Opus 4.8) via le proxy LiteLLM (route anthropic/*).

Rouge sur main : le rôle appelait GLM (openai/glm-flash) avec la clé bidon « proxy-passage-sans-cle » (401),
portait la fausse mention « jamais l'abonnement Claude / conditions d'Anthropic interdisent », et le SLI comptait
rc==0 ET octets>0 — or HolmesGPT sort 0 même sur une config invalide (faux vert). Vert sur la tête : modèle Claude,
auth par EXTRA_HEADERS (Authorization OAuth + x-litellm-api-key), SLI durci sur empire_holmes_canari_ok.

Chemin prouvé live le 02/01 (curl -> 200, HolmesGPT -> 7,7 Ko de diagnostic). Panne connue :
docs/erreurs_connues/holmes_garde.md.
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULTS = (ROOT / "roles/holmes_garde/defaults/main.yml").read_text(encoding="utf-8")
CONFIG = (ROOT / "roles/holmes_garde/templates/config.yaml.j2").read_text(encoding="utf-8")
SVC = (ROOT / "roles/holmes_garde/templates/holmes-garde@.service.j2").read_text(encoding="utf-8")
TSK = (ROOT / "roles/holmes_garde/tasks/main.yml").read_text(encoding="utf-8")
SLO = (ROOT / "slo/holmesgpt.yaml").read_text(encoding="utf-8")

FAUSSE_1 = "jamais l'abonnement Claude"
FAUSSE_2 = "conditions d'Anthropic interdis"


def test_modele_est_claude_pas_glm():
    assert 'holmes_garde_modele: "anthropic/claude-opus-4-8"' in DEFAULTS, (
        "Ocyan 02/01 : on n'utilise QUE Opus 4.8 de l'abonnement Claude, plus GLM."
    )
    assert "glm-flash" not in DEFAULTS and "openai/" not in DEFAULTS


def test_config_a_une_api_base_vers_le_proxy():
    assert "api_base:" in CONFIG
    assert 'api_key: "proxy-passage"' in CONFIG  # marqueur, l'auth réelle passe par EXTRA_HEADERS


def test_plus_de_cle_bidon_qui_donnait_401():
    for nom, txt in (("defaults", DEFAULTS), ("config", CONFIG), ("service", SVC), ("tasks", TSK)):
        assert "proxy-passage-sans-cle" not in txt, f"clé bidon (401) encore dans {nom}"


def test_auth_abonnement_par_extra_headers():
    # Le rôle lit le jeton OAuth + la clé du proxy et les pose dans EXTRA_HEADERS (fichier 0600, hors Git).
    assert "claudeAiOauth.accessToken" in TSK
    assert "LITELLM_MASTER_KEY" in TSK
    assert "EXTRA_HEADERS=" in TSK
    assert "Authorization" in TSK and "x-litellm-api-key" in TSK
    assert "holmes_garde_headers_env" in TSK and "holmes_garde_headers_env" in DEFAULTS
    # L'unité par-alerte charge le fichier et le passe au conteneur.
    assert "EnvironmentFile=" in SVC and "-e EXTRA_HEADERS" in SVC
    assert "OPENAI_API_KEY" not in SVC


def test_sli_durci_contre_le_faux_vert():
    # HolmesGPT sort 0 même sur config invalide : _ok doit exiger l'absence de signature d'erreur.
    assert "holmes_garde_canari_erreur_sig" in TSK
    assert "empire_holmes_canari_quota" in TSK  # plafond d'abonnement distingué d'une panne
    assert "empire_holmes_canari_ok == bool 1" in SLO  # le SLO consomme _ok, pas rc+octets brut


def test_plus_aucune_fausse_mention_interdiction_claude():
    for nom, txt in (("defaults", DEFAULTS), ("config", CONFIG), ("service", SVC), ("tasks", TSK), ("slo", SLO)):
        assert FAUSSE_1 not in txt, f"fausse mention « {FAUSSE_1} » encore dans {nom}"
        assert FAUSSE_2 not in txt, f"fausse mention « {FAUSSE_2} » encore dans {nom}"
