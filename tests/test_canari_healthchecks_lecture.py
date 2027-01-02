"""canari-healthchecks retente sa première lecture de l'API avant de conclure à un échec (#402).

Rouge sur main : une seule lecture, sans délai ni trace. Le 02/01, trois cycles ont échoué en moins d'une minute, donc
avant le silence de 160 s que le canari mesure. Ce test joue le vrai bloc bash du job avec un curl factice ; il ne prouve
pas pourquoi l'API n'a pas répondu ce jour-là."""
import os
import re
import subprocess
import textwrap

from conftest import RACINE


def _bloc():
    with open(os.path.join(RACINE, "nomad/jobs/canari-healthchecks.nomad.hcl"), encoding="utf-8") as f:
        job = f.read()
    bloc = re.search(r'(?m)^          j1=""\n(?:.*\n)*?          done$', job)
    assert bloc, "la première lecture de l'API n'est pas retentée"
    return textwrap.dedent(bloc.group(0))


def _jouer(dossier, echecs):
    (dossier / "essais").write_text("0", encoding="utf-8")
    faux = textwrap.dedent("""\
        set -u
        KEY=cle; SITE=http://factice
        sleep() { :; }
        curl() {
          n=$(($(cat essais) + 1)); echo "$n" > essais
          [ "$n" -gt ECHECS ] || return 22
          printf '{"checks": []}'
        }
        """).replace("ECHECS", str(echecs))
    fin = subprocess.run(["bash", "-c", faux + _bloc() + "\nprintf '%s' \"$j1\"\n"], cwd=dossier, capture_output=True,
                         text=True, check=True, timeout=30)
    return fin.stdout, fin.stderr, int((dossier / "essais").read_text(encoding="utf-8"))


def test_deux_lectures_ratees_puis_la_bonne(tmp_path):
    sortie, erreurs, essais = _jouer(tmp_path, 2)
    assert sortie == '{"checks": []}'
    assert essais == 3
    assert erreurs.count("ratée") == 2


def test_echec_persistant_reste_un_echec(tmp_path):
    sortie, _, essais = _jouer(tmp_path, 99)
    assert sortie == ""
    assert essais == 5
