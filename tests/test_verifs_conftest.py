"""ci/verifs.sh : Conftest n'est téléchargé qu'au premier appel de ct(). Un appel direct du binaire avant ct() donne
« No such file or directory » (code 127) sur toute PR qui ne touche ni objectif, ni fiche, ni tâche (PR #694, 21/12),
et un témoin fautif appelé ainsi paraît refusé alors que rien n'a tourné."""
import os
import re

from conftest import RACINE


def test_conftest_toujours_appele_par_ct():
    s = open(os.path.join(RACINE, "ci/verifs.sh"), encoding="utf-8").read()
    ct = re.search(r"^ct\(\) \{\n.*?^\}\n", s, re.S | re.M).group(0)
    directs = [l.strip() for l in s.replace(ct, "").splitlines() if '"$d/conftest"' in l]
    assert directs == []
