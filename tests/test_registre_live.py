"""registre_live : la projection live rend le registre sans écrire aucun fait.

Le module outils/registre_live.py n'existe pas sur main (preuve rouge, charger lève) ; sur la tête il expose
rendre(), une fonction PURE (résultats Prometheus bruts -> Markdown) testable sans réseau. Ce test garde que
rendre projette fidèlement les niveaux : en-tête GÉNÉRÉ, tri par niveau décroissant, résumé, une ligne par
module, et aucun niveau inventé (un niveau inconnu passe tel quel, rien de codé en dur qui le masque).
"""


def _serie(numero, niveau, module=""):
    return {"metric": {"numero": numero, "module": module}, "value": [0, niveau]}


def test_rendre_projette_les_niveaux(charger):
    mod = charger("outils/registre_live.py")
    niveaux = [
        _serie("364", "4.5", "Graphiti"),
        _serie("9", "5", "gitleaks"),
        _serie("1", "1", "Hermes"),
    ]
    illisibles = [{"metric": {"numero": "9"}, "value": [0, "1"]}]
    md = mod.rendre(niveaux, illisibles, prom="http://x:9095", stamp="2026-12-24 00:00")

    # En-tête « généré, ne pas éditer » : personne n'écrit ces faits.
    assert "GÉNÉRÉ, NE PAS ÉDITER" in md
    # Les 3 modules sont comptés.
    assert "**3 modules**" in md
    # Tri par niveau décroissant : gitleaks (5) avant Graphiti (4.5) avant Hermes (1).
    assert md.index("gitleaks") < md.index("Graphiti") < md.index("Hermes")
    # La preuve illisible du module 9 est signalée.
    assert "preuve niv 1 illisible" in md


def test_rendre_n_invente_aucun_niveau(charger):
    mod = charger("outils/registre_live.py")
    # Un niveau inconnu doit apparaître tel quel : la projection ne masque ni ne réécrit le live.
    md = mod.rendre([_serie("42", "3.9", "x")], [], prom="http://x:9095", stamp="")
    assert "3.9" in md
