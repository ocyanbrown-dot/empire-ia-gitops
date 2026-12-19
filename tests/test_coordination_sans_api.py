"""18/12 19:12 ET : l'essai complet de main (Molecule) est tombé sur « API rate limit exceeded » (60 lectures par heure
sans jeton, par adresse de la machine de test) : coordination_github lisait la release de github-mcp-server sur l'API de
GitHub. Rouge sans rapport avec le changement, la branche valide n'avançait plus. Les fichiers de la release sont pris
par leur adresse de téléchargement officielle (github.com/…/releases/download), hors de l'API et de sa limite ; la somme
SHA-256 reste vérifiée contre le fichier de sommes officiel. Le workflow n'est pas touché (le jeton du CI ne peut pas
pousser un commit qui modifie .github/workflows vers valide)."""
import os

from conftest import RACINE


def test_release_prise_hors_de_l_api():
    t = open(os.path.join(RACINE, "roles/coordination_github/tasks/main.yml"), encoding="utf-8").read()
    assert "api.github.com/repos/github/github-mcp-server" not in t
    assert "github.com/github/github-mcp-server/releases/download/v{{ github_mcp_version }}" in t
    assert "checksums.txt" in t and "checksum:" in t
