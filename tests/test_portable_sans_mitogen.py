"""18/12 18:11 ET : le passage de la tour est resté figé juste après la recopie de la minuterie root (18:11:23), là où
le premier play lit l'agent Nomad du portable par une tâche déléguée au portable (Windows), sous Mitogen. Mitogen ne gère
pas Windows : la même connexion sous Mitogen avait déjà figé un passage le 18/12 (commentaire du play portable).
Deux gardes pour toute la classe d'erreurs : tout play qui touche le portable (hôte ou délégation) reste en stratégie
normale, et toute tâche déléguée au portable ou lisant le serveur Nomad a un délai (timeout) : une lecture ne peut plus
figer un passage."""
import yaml

from conftest import RACINE


def _plays():
    return yaml.safe_load(open(RACINE + "/site.yml", encoding="utf-8"))


def _taches(p):
    for cle in ("pre_tasks", "tasks", "post_tasks"):
        for t in p.get(cle) or []:
            yield t
            for sous in ("block", "rescue", "always"):
                yield from t.get(sous) or []


def _touche_portable(t):
    return t.get("delegate_to") == "portable"


def test_play_qui_touche_le_portable_hors_mitogen():
    for p in _plays():
        hotes = str(p.get("hosts", ""))
        if "portable" in hotes.split(":") or any(_touche_portable(t) for t in _taches(p)):
            assert p.get("strategy") == "ansible.builtin.linear", p.get("name")


def test_tache_deleguee_au_portable_a_un_delai():
    for p in _plays():
        for t in _taches(p):
            if _touche_portable(t):
                assert isinstance(t.get("timeout"), int) and 0 < t["timeout"] <= 300, t.get("name")


def test_lecture_du_serveur_nomad_a_un_delai():
    p = [p for p in _plays() if p.get("name") == "Contrôleur, début du passage lancé par la tour"][0]
    t = [t for t in _taches(p) if t.get("name", "").startswith("Serveur Nomad lu")][0]
    assert isinstance(t.get("timeout"), int) and 0 < t["timeout"] <= 300
