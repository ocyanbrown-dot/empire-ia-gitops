"""Ocyan 19/12 00:57 ET « Oui pour LiteLLM » : la preuve du proxy est jugée sur le vrai trafic seulement, sans appel
témoin payé. Aucun appel de modèle dans l'heure = ILLISIBLE, jamais rouge. Rouge sur main."""
import importlib.util

from conftest import RACINE

spec = importlib.util.spec_from_file_location("preuve", RACINE + "/roles/passage_litellm/files/preuve_passage.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def test_sans_trafic_illisible_pas_rouge():
    assert p.juger(True, 0, 0)[0] == "ILLISIBLE"


def test_trafic_qui_contourne_le_proxy_rouge():
    assert p.juger(True, 0, 4)[0] is False


def test_trafic_par_le_proxy_vert_et_proxy_mort_rouge():
    assert p.juger(True, 2, 4)[0] is True and p.juger(False, 0, 0)[0] is False
