"""[F-32] Ocyan 19/12 19:10Z : « mets à jour tes fichiers que tu écris parce que enlève les informations qui sont
périmées, qui te mélangent. » Puis 19:13Z : « Est-ce que aussi le document focus.md est à jour? Même chose pour les
rappels. »

Rouge sur main : FOCUS.md, RAPPELS.md, PLAN_PRODUCTION.md, REGLES_PRODUCTION.md et CHARTE_STATUTS.md disent encore un
VPS sous 25 % ou 30 % et un « écart sous 30 points », alors que la règle en vigueur est VPS 55 %, tour et portables
85 % ([F-18]) ; [F-29] et [R-26] répètent la même règle à côté de [F-18] et [R-12] ; les règles du jour ([F-30] socle
d'abord, [F-31] la limite du VPS jamais sur la tour) manquent ; aucune politique ne refuse les vieux chiffres.
Vert : une seule version de chaque règle, les vieux chiffres seulement entre « » comme mots d'Ocyan, et
conftest:policy/docs joué par la CI sur le texte de chaque document."""
import glob
import os
import re

from conftest import RACINE

# Mêmes motifs que policy/docs/docs.rego (la CI joue la politique ; ce test la garde sur le dépôt).
ANCIENS = [
    r"(?i)\bVPS\b[^.;:]{0,25}?\b(sous|<|en bas de|en dessous de|max|maximum|plafond de|plafond à|limite de|limite à)\s*(25|30)\s?%",
    r"(?i)\bVPS\b[^.;:]{0,12}?\b(25|30)\s?%\s*max",
    r"(?i)écart[^.;]{0,25}?\b30 points",
    r"(?i)\$30 max",
]


def _lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def _documents():
    for motif in ("docs/*.md", "CLAUDE.md", "AGENTS.md"):
        for f in sorted(glob.glob(os.path.join(RACINE, motif))):
            yield os.path.relpath(f, RACINE)


def _propre(texte):
    return re.sub(r"«[^»]*»", "« »", re.sub(r"\s+", " ", texte))


def test_aucun_ancien_plafond_du_vps_dans_les_documents():
    trouves = [(d, m.group(0)) for d in _documents() for motif in ANCIENS
               for m in re.finditer(motif, _propre(_lire(d)))]
    assert trouves == []


def test_une_seule_version_des_plafonds():
    focus, rappels = _lire("docs/FOCUS.md"), _lire("docs/RAPPELS.md")
    assert "[F-29]" not in focus and "[R-26]" not in rappels
    assert "VPS 55 % max, tour 85 % max" in re.sub(r"\s+", " ", focus)
    assert "doit rester en bas de 30" not in focus + rappels


def test_regles_du_jour_ecrites():
    focus = re.sub(r"\s+", " ", _lire("docs/FOCUS.md"))
    assert "[F-30]" in focus and "j'ai dépassé. Le stade de Reels qui sortent et qui vendent" in focus
    assert "[F-31]" in focus and "La tour est chez moi et j'ai pas d'hébergeur qui étouffe mon CPU" in focus
    assert "[F-32]" in focus and "enlève les informations qui sont périmées, qui te mélangent" in focus
    assert "un module à la fois (docs/FOCUS.md" not in _lire("docs/RAPPELS.md")


def test_politique_docs_jouee_par_la_ci(charger):
    assert os.path.isfile(os.path.join(RACINE, "policy/docs/docs.rego"))
    assert 'test --policy policy/docs "$d/regles.json"' in _lire("ci/verifs.sh")
    regles = charger("ci/regles/regles.py")
    assert [d["fichier"] for d in regles.extraire(RACINE)["documents"] if d["fichier"] == "docs/FOCUS.md"]
    for nom in ("socle_d_abord", "tour_sans_limite_vps"):
        assert regles.TESTS[nom](RACINE) == []
