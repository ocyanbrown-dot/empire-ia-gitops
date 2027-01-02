#!/usr/bin/env python3
"""Test rouge/vert de la sonde de travail (canari) du module 176 shopify-mcp (F-16).

Teste la LOGIQUE de verification produit_ok hors ligne (aucun serveur MCP, aucun paquet tiers) : un vrai produit Shopify
rendu par l'outil de lecture -> vert ; une reponse vide, une erreur, une liste vide ou un objet sans produit -> rouge.
C'est le coeur du canari : il ne pousse un battement vert que si la lecture temoin rend vraiment un produit de la
boutique (jamais une fausse reussite). Le transport MCP (initialize/tools-call) est le meme code eprouve que
prometheus_mcp_canari ; ce test borne la decision metier.
"""
import importlib.util
import os

_CHEMIN = os.path.join(os.path.dirname(__file__), "..", "roles", "verite", "files", "shopify_mcp_canari.py")
_spec = importlib.util.spec_from_file_location("shopify_mcp_canari", _CHEMIN)
canari = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(canari)


def test_gid_produit_vert():
    ok, raison = canari.produit_ok('{"result":"Titre: T-shirt\\nID: gid://shopify/Product/123456"}')
    assert ok, raison
    assert "gid://shopify/Product/123456" in raison


def test_objet_produit_vert():
    ok, raison = canari.produit_ok('{"id": "gid://shopify/Product/42", "title": "Mug"}')
    assert ok, raison


def test_liste_produits_vert():
    ok, raison = canari.produit_ok('{"products": [{"id": "gid://shopify/Product/7", "title": "Casquette"}]}')
    assert ok, raison


def test_edges_graphql_vert():
    ok, raison = canari.produit_ok(
        '{"edges": [{"node": {"id": "gid://shopify/Product/9", "title": "Sticker"}}]}')
    assert ok, raison


def test_reponse_vide_rouge():
    ok, raison = canari.produit_ok("")
    assert not ok
    assert "vide" in raison


def test_liste_vide_rouge():
    ok, raison = canari.produit_ok('{"products": []}')
    assert not ok


def test_objet_sans_produit_rouge():
    ok, raison = canari.produit_ok('{"errors": "Authentication failed"}')
    assert not ok


def test_non_json_sans_gid_rouge():
    ok, raison = canari.produit_ok("Error: MYSHOPIFY_DOMAIN is required.")
    assert not ok


def test_nettoie_url_sure():
    assert canari._nettoie("HTTPError: 401 Unauthorized!!") == "HTTPError-401-Unauthorized"
    assert canari._nettoie("") == "echec"


if __name__ == "__main__":
    import sys
    fautes = 0
    for nom, fn in sorted(globals().items()):
        if nom.startswith("test_") and callable(fn):
            try:
                fn()
                print("OK   %s" % nom)
            except AssertionError as e:
                fautes += 1
                print("ECHEC %s : %s" % (nom, e))
    print("TOTAL %s" % ("VERT" if not fautes else "ROUGE (%d)" % fautes))
    sys.exit(1 if fautes else 0)
