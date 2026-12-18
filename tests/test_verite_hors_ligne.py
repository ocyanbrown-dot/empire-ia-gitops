"""18/12 14:59 ET : le passage de la tour sort en code 2 parce que GitHub refuse la connexion (Errno 111) pendant que
la vérité retélécharge sha256sums.txt d'Alertmanager, alors que l'archive 0.35.1, vérifiée au premier passage, est déjà
sur la tour. Une archive dont le nom porte la version et qui est déjà là ne se retélécharge plus : une panne de GitHub
ne fait plus tomber Prometheus et Alertmanager. Une nouvelle version (Renovate) a un autre nom, donc est téléchargée
et vérifiée comme avant.

Rouge sur main : la tâche de téléchargement n'a pas de condition. Vert : elle ne tourne que si l'archive manque."""
import os

import yaml

from conftest import RACINE


def taches():
    return yaml.safe_load(open(os.path.join(RACINE, "roles/verite/tasks/main.yml"), encoding="utf-8"))


def test_archive_deja_la_pas_retelechargee():
    t = taches()
    dl = next(x for x in t if x.get("name", "").startswith("Archives officielles") and "ansible.builtin.get_url" in x)
    assert "version" in dl["ansible.builtin.get_url"]["dest"]
    quand = " ".join(dl.get("when", []) if isinstance(dl.get("when"), list) else [str(dl.get("when", ""))])
    assert "stat.exists" in quand, "le téléchargement doit être sauté quand l'archive est déjà là"
    i = t.index(dl)
    vue = t[i - 1]
    assert "ansible.builtin.stat" in vue
    assert vue["ansible.builtin.stat"]["path"] == dl["ansible.builtin.get_url"]["dest"]
    assert vue["loop"] == dl["loop"]
