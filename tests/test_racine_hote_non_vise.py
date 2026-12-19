"""Passage root de portable_linux bloqué (19/12, etat/portable_wsl_etat.txt, 17:57Z à 18:00Z et après) :
« partiel : rôles changés docker_data_root », puis « essai à blanc : » (bilan vide), « ÉCHEC : essai à blanc pas propre »,
« rien appliqué », à chaque minute. docker_data_root vise la tour seulement ; tous les autres tags sautés, Ansible ne joue
aucune tâche pour portable_linux, aucune ligne de bilan : propre() refusait, dernier_applique n'avançait jamais, et
tout ce qui était fusionné ensuite attendait le passage complet des 6 h.
Rouge sur main : la fonction aucun_play n'existe pas dans le script root. Vert : un essai sans tâche pour l'hôte, sans
erreur, compte comme « rien à faire pour root » ; une vraie erreur reste un échec."""
import os
import re
import subprocess

from conftest import RACINE

SCRIPT = os.path.join(RACINE, "roles/gitops_racine/templates/empire-gitops-racine.sh.j2")

SANS_TACHE = """
PLAY [Tour, stockage de Docker sur le disque dur (data-root officiel, copie vérifiée puis ancien contenu retiré)] ***
skipping: no hosts matched

PLAY [Répartition du travail (Nomad)] ******************************************

PLAY RECAP *********************************************************************
"""
AVEC_TACHE = """
PLAY [Répartition du travail (Nomad)] ******************************************

TASK [nomad : Configuration de Nomad] ******************************************
ok: [portable_linux]

PLAY RECAP *********************************************************************
portable_linux             : ok=1    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
"""
ERREUR = """
ERROR! the role 'inconnu' was not found

PLAY [Répartition du travail (Nomad)] ******************************************
"""


def _aucun_play(log, tmp_path):
    texte = open(SCRIPT, encoding="utf-8").read()
    m = re.search(r"^aucun_play\(\) \{.*?\}\n", texte, re.M | re.S)
    assert m, "fonction aucun_play absente du script root"
    f = tmp_path / "essai.log"
    f.write_text(log, encoding="utf-8")
    r = subprocess.run(["bash", "-c", "H=portable_linux\n" + m.group(0) + 'aucun_play "$1"', "_", str(f)])
    return r.returncode == 0


def test_essai_sans_tache_pour_l_hote_n_est_pas_un_echec(tmp_path):
    assert _aucun_play(SANS_TACHE, tmp_path)


def test_essai_avec_tache_ou_erreur_reste_juge_normalement(tmp_path):
    assert not _aucun_play(AVEC_TACHE, tmp_path)
    assert not _aucun_play(ERREUR, tmp_path)


def test_le_script_avance_dernier_applique_dans_ce_cas():
    texte = open(SCRIPT, encoding="utf-8").read()
    i = texte.index('if [ -n "${SAUTE[*]:-}" ] && aucun_play "$J/essai.log"; then')
    assert i < texte.index('if ! propre "$J/essai.log"; then')
    assert 'echo "$N" > "$J/dernier_applique"' in texte[i:i + 400]
