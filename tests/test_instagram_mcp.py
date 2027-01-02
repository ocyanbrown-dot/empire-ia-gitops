#!/usr/bin/env python3
"""Tests du module 229 (serveur MCP Instagram) — preuve de CÂBLAGE hors ligne, sans réseau, sans clés, sans SDK MCP.

N'importe que les fonctions PURES (construction des requêtes Graph, portes sans-jeton, SLI cadencé de la fiche #229).
Aucun secret, aucun appel réseau. C'est la preuve concrète de la tranche 1 : la logique argent (bâtir la bonne requête,
ne publier que pour un persona dont la clé est déposée, ne jamais fuiter le jeton, compter les publications du jour) est
testée ; le transport MCP et les appels HTTP sont de la colle SDK standard, exercés en vrai une fois les clés déposées."""
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, "roles", "verite", "files"))

import instagram_mcp_serveur as srv  # noqa: E402


# ------------------------------------------------------------------ configuration des personas
def test_personas_connus():
    assert srv.PERSONAS == ("grace-blair", "nicole-jacques", "wowproductsclub")


def test_slug_env():
    assert srv.slug_env("grace-blair") == "GRACE_BLAIR"


def test_persona_sans_cle_est_porte():
    # Sans jeton dans l'environnement : persona_config renvoie None (porte « clés pas déposées »).
    assert srv.persona_config({}, "grace-blair") is None
    assert srv.personas_configurees({}) == []


def test_persona_avec_cle():
    env = {
        "IG_GRACE_BLAIR_ACCESS_TOKEN": "FAKE-TOKEN",
        "IG_GRACE_BLAIR_BUSINESS_ID": "1789",
        "IG_GRACE_BLAIR_PAGE_ID": "42",
    }
    cfg = srv.persona_config(env, "grace-blair")
    assert cfg["ig_business_id"] == "1789" and cfg["page_id"] == "42"
    assert srv.personas_configurees(env) == ["grace-blair"]


# ------------------------------------------------------------------ construction des requêtes Graph
def test_version_par_defaut_non_expiree():
    # v21.0 expire le 21/01/2027 : le défaut ne doit pas être v21.
    assert srv.graph_version({}) == "v23.0"
    assert srv.graph_version({"IG_GRAPH_VERSION": "v24.0"}) == "v24.0"


def test_url_graph():
    assert srv.url_graph("v23.0", "1789/media") == "https://graph.facebook.com/v23.0/1789/media"


def test_requete_image():
    m, url, p = srv.requete_conteneur("1789", "v23.0", image_url="https://x/i.jpg", caption="salut")
    assert m == "POST" and url.endswith("/1789/media")
    assert p["image_url"] == "https://x/i.jpg" and p["caption"] == "salut" and "media_type" not in p


def test_requete_reel():
    m, url, p = srv.requete_conteneur("1789", "v23.0", media_type="REELS", video_url="https://x/r.mp4")
    assert p["media_type"] == "REELS" and p["video_url"] == "https://x/r.mp4"


def test_requete_carousel():
    m, url, p = srv.requete_conteneur("1789", "v23.0", media_type="CAROUSEL", children=["1", "2"])
    assert p["media_type"] == "CAROUSEL" and p["children"] == "1,2"


def test_requete_publication():
    m, url, p = srv.requete_publication("1789", "v23.0", "CID")
    assert m == "POST" and url.endswith("/1789/media_publish") and p["creation_id"] == "CID"


def test_requete_insights_et_recentes():
    _, url, p = srv.requete_insights("M1", "v23.0", None)
    assert url.endswith("/M1/insights") and "reach" in p["metric"]
    _, url2, p2 = srv.requete_publications_recentes("1789", "v23.0", 10)
    assert url2.endswith("/1789/media") and p2["limit"] == "10" and "timestamp" in p2["fields"]


# ------------------------------------------------------------------ lecture des réponses Graph
def test_extraire_id():
    assert srv.extraire_id({"id": "17900"}) == "17900"


def test_extraire_id_erreur_leve():
    try:
        srv.extraire_id({"error": {"code": 190, "message": "token périmé"}})
        assert False, "aurait dû lever"
    except ValueError as e:
        assert "190" in str(e)


def test_message_erreur():
    assert "190" in srv.message_erreur({"error": {"code": 190, "message": "x"}})
    assert srv.message_erreur({"id": "1"}) == ""


# ------------------------------------------------------------------ SLI cadencé de la fiche #229
def test_compter_publications_du_jour():
    medias = [
        {"timestamp": "2027-01-01T08:00:00+0000"},
        {"timestamp": "2027-01-01T14:00:00+0000"},
        {"timestamp": "2027-01-01T17:00:00+0000"},
        {"timestamp": "2026-12-31T23:00:00+0000"},
    ]
    assert srv.compter_publications_du_jour(medias, "2027-01-01") == 3
    assert srv.compter_publications_du_jour([], "2027-01-01") == 0


def test_publication_recente_et_plancher():
    jour = "2027-01-01"
    deux = [{"timestamp": jour + "T08:00:00+0000"}, {"timestamp": jour + "T14:00:00+0000"}]
    trois = deux + [{"timestamp": jour + "T17:00:00+0000"}]
    # Sans média aujourd'hui : les deux sondes sont au rouge (illisible/rouge tant qu'aucune publication ne part).
    assert srv.publication_recente_ok([], jour) is False
    assert srv.plancher_atteint([], jour) is False
    # Deux médias : une publication récente, mais le plancher de 3 n'est pas atteint.
    assert srv.publication_recente_ok(deux, jour) is True
    assert srv.plancher_atteint(deux, jour) is False
    # Trois médias (11 h, 14 h, 17 h) : plancher atteint.
    assert srv.plancher_atteint(trois, jour) is True
    assert srv.PLANCHER_REELS_JOUR == 3


# ------------------------------------------------------------------ outils MCP couvrant le métier
def test_noms_outils_couvrent_le_metier():
    for attendu in ("ig_publier_image", "ig_publier_reel", "ig_publier_carousel",
                    "ig_lire_insights", "ig_publications_recentes", "ig_repondre_commentaire"):
        assert attendu in srv.NOMS_OUTILS


if __name__ == "__main__":
    import traceback
    echecs = 0
    for nom, fn in sorted(globals().items()):
        if nom.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok   %s" % nom)
            except Exception:  # noqa: BLE001
                echecs += 1
                print("FAIL %s" % nom)
                traceback.print_exc()
    print("%d échec(s)" % echecs)
    sys.exit(1 if echecs else 0)
