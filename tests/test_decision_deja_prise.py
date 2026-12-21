"""[R-32] Ocyan 21/12 15:23 (Toronto) : « tu reviens sur des approbations que je t'ai déjà données auparavant ».

Rouge sur main : docs/A_TRANCHER.md liste 72 propositions « en attente », dont 31 approuvées le 15/12 à 18:31 et
claude-code-router (171, « je dis OK ») ; aucun fichier ne réunit ses décisions et aucun test ne compare les deux.
Vert : docs/DECISIONS.md, chargé par CLAUDE.md, réunit ses décisions ; une ligne du registre qui y est réglée ne peut plus
être écrite « en attente », ni dans docs/A_TRANCHER.md ni dans la colonne « Décidé par »."""
import os
import re
import shutil

from conftest import RACINE

FICHIERS = ("CLAUDE.md", "docs/DECISIONS.md", "docs/A_TRANCHER.md", "docs/REGISTRE_MODULES.md", "docs/RAPPELS.md")


def _copie(d):
    for f in FICHIERS:
        os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
        shutil.copy(os.path.join(RACINE, f), os.path.join(d, f))
    return str(d)


def _changer(racine, chemin, avant, apres):
    p = os.path.join(racine, chemin)
    t = open(p, encoding="utf-8").read()
    assert avant in t, "%s introuvable dans %s" % (avant, chemin)
    open(p, "w", encoding="utf-8").write(t.replace(avant, apres, 1))


def test_depot_sans_question_deja_tranchee(charger):
    assert charger("ci/regles/regles.py").TESTS["decision_deja_prise"](RACINE) == []


def test_question_tranchee_remise_dans_a_trancher(charger, tmp_path):
    r = _copie(tmp_path)
    _changer(r, "docs/A_TRANCHER.md", "\nAucune.", "\n1. (registre 171) **claude-code-router** : oui ? Limite : connexion.")
    fautes = charger("ci/regles/regles.py").TESTS["decision_deja_prise"](r)
    assert any("171" in f and "D-01" in f for f in fautes)


def test_choix_technique_jamais_demande(charger, tmp_path):
    r = _copie(tmp_path)
    _changer(r, "docs/A_TRANCHER.md", "\nAucune.", "\n1. **Vale ou un autre** : lequel ?")
    assert any("aucune limite" in f for f in charger("ci/regles/regles.py").TESTS["decision_deja_prise"](r))


def test_approbation_generale_et_ses_limites(charger):
    texte = open(os.path.join(RACINE, "docs/DECISIONS.md"), encoding="utf-8").read()
    assert "Je dis oui pour que je me fasse plus demander aucune approbation" in texte
    for limite in ("payer", "effacer pour de bon", "publier ou envoyer en son nom", "ordinateur personnel", "mot de passe"):
        assert limite in texte


def test_question_tranchee_remise_en_attente_au_registre(charger, tmp_path):
    r = _copie(tmp_path)
    p = os.path.join(r, "docs/REGISTRE_MODULES.md")
    t = open(p, encoding="utf-8").read()
    neuf = re.sub(r"(?m)^(\| 171 \|.*\| )[^|]*\|$", r"\1proposé par Claude, en attente d'Ocyan |", t)
    assert neuf != t
    open(p, "w", encoding="utf-8").write(neuf)
    assert any("171" in f and "D-01" in f for f in charger("ci/regles/regles.py").TESTS["decision_deja_prise"](r))


def test_attente_du_registre_absente_de_a_trancher(charger, tmp_path):
    r = _copie(tmp_path)
    p = os.path.join(r, "docs/REGISTRE_MODULES.md")
    t = open(p, encoding="utf-8").read()
    neuf = re.sub(r"(?m)^(\| 1 \|.*\| )[^|]*\|$", r"\1proposé par Claude, en attente d'Ocyan |", t)
    assert neuf != t
    open(p, "w", encoding="utf-8").write(neuf)
    assert any("registre 1 est" in f for f in charger("ci/regles/regles.py").TESTS["decision_deja_prise"](r))


def test_decision_sans_ses_mots_ou_non_chargee(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    a = _copie(tmp_path / "a")
    _changer(a, "docs/DECISIONS.md", "« je dis OK. ajoute »", "il est d'accord")
    assert any("D-01" in f for f in regles.TESTS["decision_deja_prise"](a))
    b = _copie(tmp_path / "b")
    _changer(b, "CLAUDE.md", "@docs/DECISIONS.md", "docs/DECISIONS.md")
    assert any("CLAUDE.md" in f for f in regles.TESTS["decision_deja_prise"](b))
