"""19/12 18:59Z, lu dans etat/resume_gitops_tour.txt : le passage GitOps du commit 46847ce (et 0fc4562 à 18:48Z) finit
en code 2 parce que « nomad job plan » refuse canari-nomad : « log storage (100 MB) must be less than requested disk
capacity (10 MB) ». Nomad garde par défaut 10 fichiers de 10 Mo de journaux par tâche (bloc logs, documentation
officielle de Nomad) ; leur somme doit rester sous ephemeral_disk.size du groupe. Classe gardée (CAPA, [R-20]) :
chaque groupe de chaque job de nomad/jobs, journaux de toutes ses tâches comptés au défaut quand logs manque."""
import glob
import re

from conftest import RACINE


def _blocs(texte, mot):
    """Rend le corps de chaque bloc « mot "nom" { … } » ou « mot { … } », accolades équilibrées."""
    for m in re.finditer(r'\b' + mot + r'\b\s*("[^"]*"\s*)?\{', texte):
        i, prof = m.end(), 1
        while prof and i < len(texte):
            prof += {"{": 1, "}": -1}.get(texte[i], 0)
            i += 1
        yield texte[m.end():i - 1]


def _nombre(bloc, cle, defaut):
    m = re.search(r'^\s*' + cle + r'\s*=\s*(\d+)', bloc, re.M)
    return int(m.group(1)) if m else defaut


def depassements():
    fautes = []
    for chemin in sorted(glob.glob(RACINE + "/nomad/jobs/*.hcl")):
        sans_commentaires = re.sub(r'#[^\n]*', '', open(chemin, encoding="utf-8").read())
        for groupe in _blocs(sans_commentaires, "group"):
            disques = list(_blocs(groupe, "ephemeral_disk"))
            taille = _nombre(disques[0], "size", 300) if disques else 300
            journaux = 0
            for tache in _blocs(groupe, "task"):
                logs = list(_blocs(tache, "logs"))
                bloc = logs[0] if logs else ""
                journaux += _nombre(bloc, "max_files", 10) * _nombre(bloc, "max_file_size", 10)
            if journaux >= taille:
                fautes.append((chemin.rsplit("/", 1)[1], journaux, taille))
    return fautes


def test_journaux_de_chaque_groupe_sous_son_disque():
    assert depassements() == []
