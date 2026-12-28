"""28/12 (#198) : host_vars/tour.yml forçait l'adresse des vecteurs de Graphiti sur 127.0.0.1:11434, où plus aucun Ollama
ne répond (le job ollama-embed exclut la tour). Une pose du rôle aurait remis cette adresse morte. L'adresse a une seule
source, les defaults du rôle ([F-26]), et ne vise jamais la tour."""
import yaml

from conftest import RACINE

CLE = "graphiti_tour_ollama_url_forcee"


def _yaml(chemin):
    with open(RACINE + chemin, encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_adresse_des_vecteurs_une_seule_source():
    assert CLE not in _yaml("/host_vars/tour.yml"), "l'adresse des vecteurs se règle dans roles/graphiti_tour/defaults"


def test_adresse_des_vecteurs_jamais_sur_la_tour():
    url = _yaml("/roles/graphiti_tour/defaults/main.yml")[CLE]
    tour = _yaml("/host_vars/tour.yml")["maillage_ip"]
    assert url and not any(h in url for h in ("127.0.0.1", "localhost", "//%s:" % tour)), url
