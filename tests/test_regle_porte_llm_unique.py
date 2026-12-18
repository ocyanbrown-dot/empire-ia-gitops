"""[F-23] (Ocyan 18/12 22:02Z) : la porte LLM unique est tranchée, agentgateway devant, LiteLLM derrière, et ne se repose
pas. Le test statique porte_llm_unique de ci/regles/regles.py existe, passe sur le dépôt, et refuse un FOCUS ou un plan
qui perd la décision.
Rouge sur main : ni le test, ni [F-23], ni la décision tranchée dans le plan n'existent."""
import os
import shutil

from conftest import RACINE


def _copie(tmp_path):
    copie = tmp_path / "depot"
    shutil.copytree(os.path.join(RACINE, "docs"), copie / "docs")
    return copie


def test_porte_llm_unique(charger, tmp_path):
    regles = charger("ci/regles/regles.py")
    assert "porte_llm_unique" in regles.TESTS
    assert regles.TESTS["porte_llm_unique"](RACINE) == []

    copie = _copie(tmp_path / "a")
    f = copie / "docs/FOCUS.md"
    f.write_text(f.read_text(encoding="utf-8").replace("[F-23]", "[F-99]"), encoding="utf-8")
    assert any("[F-23]" in x for x in regles.TESTS["porte_llm_unique"](str(copie)))

    copie = _copie(tmp_path / "b")
    p = copie / "docs/PLAN_MISE_EN_SERVICE.md"
    p.write_text(p.read_text(encoding="utf-8").replace(": DÉCIDÉ, agentgateway devant", ": à trancher"), encoding="utf-8")
    assert any("décision 3" in x for x in regles.TESTS["porte_llm_unique"](str(copie)))
