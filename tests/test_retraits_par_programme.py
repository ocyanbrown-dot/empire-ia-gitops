"""Ocyan 19/12 17:47Z : « on est censé avoir juste des modules officiels [...] pour tout ce qui est module maison, on est
censé le remplacer par son module officiel le plus qualitatif, puis ensuite de le supprimer ». Deux pièces maison du VPS
tournent encore alors que leur travail est déjà fait ailleurs ou n'existe plus :
- vole/lot-41-50/pointer.sh (minuterie de 30 min) : rejoue des vérifications de modules retirés (litellm-glm, garde_glm)
  et pousse des battements Gatus ; même pièce que les pointeurs 1-10 et 21-30 retirés le 18/12 (sondes HTTP du groupe
  modules et battements poussés par le vrai programme) ;
- vole/prefect_departs/battement_flow_prefect.py : lance un run du pool claude-tache (retiré) et pousse le battement
  l03-flow-prefect, retiré du fichier Gatus lot-1-10.yaml le 18/12.
Les unités systemd qui les lancent ne sont pas dans le dépôt : elles sont trouvées par le chemin de leur programme
(ExecStart), arrêtées, désactivées, empêchées de redémarrer, puis le programme est retiré (historique git de ~/empire-ia).
Rouge sur main : aucun retrait par programme."""
import os

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lire(chemin):
    return yaml.safe_load(open(os.path.join(RACINE, chemin), encoding="utf-8"))


def test_programmes_maison_retires_declares():
    d = _lire("roles/modules_retires/defaults/main.yml")
    chemins = [p["chemin"] for p in d["modules_retires_programmes"]]
    assert "empire-ia/vole/lot-41-50/pointer.sh" in chemins
    assert "empire-ia/vole/prefect_departs/battement_flow_prefect.py" in chemins
    assert all(p.get("remplacant") for p in d["modules_retires_programmes"])


def test_unites_trouvees_par_programme_puis_arretees():
    taches = _lire("roles/modules_retires/tasks/main.yml")
    noms = [t.get("name", "") for t in taches]
    i_trouve = next(i for i, n in enumerate(noms) if n.startswith("Unités utilisateur qui lancent un programme maison retiré"))
    i_etat = next(i for i, n in enumerate(noms) if n.startswith("État de chargement des modules retirés (unités utilisateur)"))
    assert i_trouve < i_etat
    assert "modules_retires_par_programme" in str(taches[i_etat]["loop"])
    retrait = [t for t in taches if t.get("name", "").startswith("Programmes maison retirés")][0]
    assert retrait["ansible.builtin.file"]["state"] == "absent"


def test_battements_du_lot_41_50_retires_de_gatus():
    d = _lire("roles/gatus_preuves/defaults/main.yml")
    assert d["gatus_groupes_retires_par_fichier"]["lot-41-50.yaml"] == ["battements"]


def test_lot_b_gabarit_brief_et_releve_gatus_ntfy_retires():
    """Lot B (19/12, coordination 17:54Z) :
    - scripts/gabarit_brief.py : seul appelant restant, le texte de la tâche approfondissement de Hermes (en pause depuis
      01:47 ET, #214), qui lance claude-tache, bloqué par approvals.deny ([R-04]) ; la tâche strangler-executeur qui
      l'appelait aussi est retirée (PR 551) ;
    - releve_gatus_ntfy.sh : relevé fait une fois pour écrire l'alerte Gatus vers ntfy (lot 9b5, 16/12), relancé à
      chaque passage ; aucun fichier du dépôt ne lit etat/releve_gatus_ntfy.txt.
    Rouge sur main : ni l'un ni l'autre n'est retiré."""
    d = _lire("roles/modules_retires/defaults/main.yml")
    assert "empire-ia/scripts/gabarit_brief.py" in [p["chemin"] for p in d["modules_retires_programmes"]]
    assert not os.path.exists(os.path.join(RACINE, "roles/gatus_preuves/files/releve_gatus_ntfy.sh"))
    taches = open(os.path.join(RACINE, "roles/gatus_preuves/tasks/main.yml"), encoding="utf-8").read()
    assert "releve_gatus_ntfy.sh" not in taches
    retrait = [t for t in _lire("roles/gatus_preuves/tasks/main.yml")
               if t.get("name", "").startswith("Relevé Gatus et ntfy retiré")][0]
    assert retrait["ansible.builtin.file"]["state"] == "absent"
