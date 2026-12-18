"""La barrière lychee ne teste que des téléchargements publics, pas la lecture du dépôt privé ni une clé de git config.

Défaut (PR 172, issue #171, barrière 1 rouge le 18/12 21:30Z) : outils/liens_roles.py prenait pour des liens
publics à vérifier le dépôt privé empire-ia-journal (404 sans jeton, normal pour un dépôt privé, lu avec le jeton
d'Ocyan et prouvé par la sonde Gatus journal-prive-charge) et le nom d'une clé de git config,
« http.https://github.com/.extraheader », qui n'est pas une adresse. Même règle que pour api.github.com/repos/ocyanbrown-dot.
"""
import os
import subprocess
import sys

from conftest import RACINE

TACHES = """- name: Lire le dépôt privé
  ansible.builtin.git:
    repo: "https://github.com/ocyanbrown-dot/empire-ia-journal.git"
    dest: /tmp/x
  environment:
    GIT_CONFIG_KEY_0: http.https://github.com/.extraheader
- name: Téléchargement public
  ansible.builtin.get_url:
    url: "https://github.com/prometheus/prometheus/releases/tag/v3.0.0"
    dest: /tmp/y
"""


def test_liens_prives_et_cles_git_exclus(tmp_path):
    (tmp_path / "roles/essai/tasks").mkdir(parents=True)
    (tmp_path / "roles/essai/defaults").mkdir(parents=True)
    (tmp_path / "group_vars").mkdir()
    (tmp_path / "roles/essai/tasks/main.yml").write_text(TACHES, encoding="utf-8")
    (tmp_path / "roles/essai/defaults/main.yml").write_text("essai: 1\n", encoding="utf-8")
    (tmp_path / "group_vars/all.yml").write_text("{}\n", encoding="utf-8")
    sortie = subprocess.run([sys.executable, os.path.join(RACINE, "outils/liens_roles.py")], cwd=tmp_path,
                            capture_output=True, text=True, check=True).stdout.split()
    assert "https://github.com/prometheus/prometheus/releases/tag/v3.0.0" in sortie
    assert not [u for u in sortie if "empire-ia-journal" in u], sortie
    assert not [u for u in sortie if "extraheader" in u], sortie
