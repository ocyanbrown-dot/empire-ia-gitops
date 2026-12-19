"""19/12 13:59 ET, passage de la tour en code 2 (etat/resume_gitops_tour.txt) : « nomad job plan » refuse
canari-nomad.nomad.hcl : « log storage (100 MB) must be less than requested disk capacity (10 MB) ». Nomad garde par
défaut 10 fichiers de journal de 10 Mo par tâche (bloc logs, doc officielle « logs Block ») ; un ephemeral_disk plus
petit que ces journaux est refusé à la validation du job.
Classe (CAPA, docs/RAPPELS.md [R-20]) : tout job de nomad/jobs/ dont un groupe déclare ephemeral_disk. Garde : la place
des journaux de chaque tâche (max_files x max_file_size, 10 x 10 par défaut) reste sous la taille du disque."""
import glob
import os
import re

from conftest import RACINE


def blocs(texte, mot):
    """Contenu de chaque bloc « mot { ... } », accolades équilibrées."""
    out = []
    for m in re.finditer(r"\b%s\s*(\"[^\"]*\"\s*)?\{" % mot, texte):
        i, prof = m.end(), 1
        while prof:
            prof += {"{": 1, "}": -1}.get(texte[i], 0)
            i += 1
        out.append(texte[m.end():i - 1])
    return out


def nombre(texte, cle, defaut):
    m = re.search(r"\b%s\s*=\s*(\d+)" % cle, texte)
    return int(m.group(1)) if m else defaut


def test_journaux_sous_le_disque_de_chaque_groupe():
    fautes = []
    for chemin in sorted(glob.glob(os.path.join(RACINE, "nomad/jobs/*.hcl"))):
        texte = open(chemin, encoding="utf-8").read()
        for groupe in blocs(texte, "group"):
            disques = blocs(groupe, "ephemeral_disk")
            if not disques:
                continue
            taille = nombre(disques[0], "size", 300)
            for tache in blocs(groupe, "task"):
                logs = (blocs(tache, "logs") or [""])[0]
                place = nombre(logs, "max_files", 10) * nombre(logs, "max_file_size", 10)
                if place >= taille:
                    fautes.append(f"{os.path.basename(chemin)} : journaux {place} Mo pour un disque de {taille} Mo")
    assert not fautes, fautes
