"""Issue #808 (28/12) : Langfuse illisible n'est pas une panne du proxy. preuve_passage.py poussait un échec aux deux
battements quand la lecture de Langfuse échouait ; slo-litellm est passée au rouge alors que le proxy répondait.
Charte, règle 3 : une mesure illisible ne pousse rien. Rouge sur main."""
import sys

CHEMIN = "roles/passage_litellm/files/preuve_passage.py"


def jouer(p, monkeypatch, proxy_ok):
    """Un passage complet avec Langfuse en panne ; rend les battements poussés."""
    pousses = []

    def lire(url, entetes=None, delai=10):
        if not proxy_ok:
            raise OSError("proxy muet")
        return 200, {"status": "healthy"}

    def langfuse_en_panne(*a, **k):
        raise RuntimeError("Langfuse HTTP 502")

    monkeypatch.setattr(p, "lire_json", lire)
    monkeypatch.setattr(p, "langfuse_generations", langfuse_en_panne)
    monkeypatch.setattr(p, "conteneur_redis", lambda prefixe: "porte-redis-x")
    monkeypatch.setattr(p, "redis_stats", lambda conteneur: (1, 1))
    monkeypatch.setattr(p, "sessions_hermes_heure", lambda chemin, depuis: 5)
    monkeypatch.setattr(p, "pousser", lambda gatus, cle, vert, raison: pousses.append((cle, vert)) or "envoyé")
    monkeypatch.setattr(sys, "argv", ["preuve_passage.py", "--gatus", "http://g", "--cle", "passage",
                                      "--cle-hermes", "traces"])
    assert p.main() == 0
    return pousses


def test_langfuse_illisible_ne_pousse_aucun_battement(charger, monkeypatch):
    assert jouer(charger(CHEMIN), monkeypatch, proxy_ok=True) == []


def test_proxy_muet_reste_rouge_meme_sans_langfuse(charger, monkeypatch):
    assert jouer(charger(CHEMIN), monkeypatch, proxy_ok=False) == [("passage", False)]


def test_contournement_du_proxy_reste_rouge(charger):
    p = charger(CHEMIN)
    assert p.juger(True, 0, 4, 0)[0] is False
    assert p.juger(True, 0, 4, 4)[0] is False
