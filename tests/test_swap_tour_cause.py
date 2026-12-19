"""Swap de la tour à 99,9 % le 19/12 06:13Z ; etat/swap_tour.txt du VPS figé depuis le 18/12 11:50 ET : sur la tour, la
minuterie eau-cause recopiait seulement le rapport de root du rôle atop, écrit UNE fois (creates: /var/lib/empire-swap/vide).
Correction : la tour lit son swap comme le VPS (PR 253), en lecture seule, toutes les 5 min, et le pousse dans etat/ du
VPS par la clé du contrôleur ; recopié aussi à chaque passage.
Rouge sur main : la ligne swap_cause.py est réservée au VPS et le script n'est copié que sur le VPS."""
import os

import jinja2
import yaml

from conftest import RACINE

HOSTVARS = {"vps": {"maillage_ip": "100.64.0.1"}, "tour": {"maillage_ip": "100.64.0.2"}}


def lire(*chemin):
    with open(os.path.join(RACINE, *chemin), encoding="utf-8") as f:
        return f.read()


def unite(machine):
    return jinja2.Environment().from_string(lire("roles", "eau_top", "templates", "eau-cause.service.j2")).render(
        inventory_hostname=machine, hostvars=HOSTVARS, utilisateur="godadmin")


def lignes_post(machine):
    return [x for x in unite(machine).splitlines() if x.startswith("ExecStartPost=")]


def test_tour_lit_son_swap_en_lecture_seule_toutes_les_5_min():
    post = lignes_post("tour")
    lecture = [x for x in post if "swap_cause.py --machine tour" in x]
    assert len(lecture) == 1
    assert "--appliquer" not in lecture[0]
    assert "etat/swap_tour.txt.neuf" in lecture[0] and "mv -f" in lecture[0]
    # plus de recopie du rapport figé de root
    assert not any("/var/log/empire-swap" in x for x in post)


def test_tour_pousse_le_rapport_sur_le_vps():
    push = [x for x in lignes_post("tour") if "/usr/bin/ssh" in x]
    assert len(push) == 1
    p = push[0]
    assert p.startswith("ExecStartPost=-")  # un VPS injoignable ne fait pas échouer la minuterie
    assert "godadmin@100.64.0.1" in p
    assert "-i %h/.ssh/empire_controleur_vps" in p and "StrictHostKeyChecking=yes" in p and "BatchMode=yes" in p
    assert "UserKnownHostsFile=%h/.ssh/empire_controleur_known_hosts" in p
    assert "empire-ia/etat/swap_tour.txt" in p


def test_vps_inchange_sans_poussee():
    post = lignes_post("vps")
    assert any("swap_cause.py --machine vps" in x and "--appliquer" not in x for x in post)
    assert not any("/usr/bin/ssh" in x for x in post)


def test_script_copie_partout_et_recopie_a_chaque_passage():
    taches = {t["name"]: t for t in yaml.safe_load(lire("roles", "eau_top", "tasks", "main.yml"))}
    script = [t for n, t in taches.items() if n.startswith("Script de lecture du swap")]
    assert len(script) == 1 and "when" not in script[0]
    recopie = taches["Swap de la tour recopié sur le VPS (etat/swap_tour.txt)"]
    assert recopie["delegate_to"] == "vps"
    assert recopie["ansible.builtin.copy"]["dest"] == "{{ dossier_empire }}/etat/swap_{{ inventory_hostname }}.txt"
