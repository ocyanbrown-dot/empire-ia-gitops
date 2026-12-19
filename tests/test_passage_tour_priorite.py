"""Ocyan 19/12 18:29Z : « Il est limité à 10 % d'un seul cœur. C'est quoi qui fait ça? »

Dans le dépôt, sur la tour : le passage root (empire-gitops-racine.service) est plafonné par CPUQuota=20 %, Nice=19 et
IOSchedulingClass=idle ; le passage utilisateur (empire-gitops-tour.service) tourne à Nice=19 et CPUWeight=20. Réglages
posés pour le VPS bridé du 17/12, alors que la tour a droit à 85 % (FOCUS [F-18]) et porte 15 jobs Nomad : le passage
passe derrière tout le reste et met 30 à 50 min (etat/delais_tour.txt).
Rouge sur main : ces bornes s'appliquent aussi à la tour.
Vert : sur la tour seulement, aucun CPUQuota, Nice=0, classe IO best-effort, CPUWeight=100 (poids par défaut de
systemd) ; le VPS garde son plafond de 20 % et sa priorité basse."""
import os

import jinja2
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def rendre(gabarit, variables):
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    return env.from_string(lire(gabarit)).render(**variables)


def variables_racine(hote):
    v = yaml.safe_load(lire("roles/gitops_racine/defaults/main.yml"))
    v.update(yaml.safe_load(lire(f"host_vars/{hote}.yml")) or {})
    return v


def test_passage_root_de_la_tour_sans_plafond():
    unite = rendre("roles/gitops_racine/templates/empire-gitops-racine.service.j2", variables_racine("tour"))
    assert "CPUQuota" not in unite
    assert "Nice=0" in unite and "IOSchedulingClass=best-effort" in unite


def test_passage_root_du_vps_garde_son_plafond():
    unite = rendre("roles/gitops_racine/templates/empire-gitops-racine.service.j2", variables_racine("vps"))
    assert "CPUQuota=20%" in unite and "Nice=19" in unite and "IOSchedulingClass=idle" in unite


def test_passage_utilisateur_de_la_tour_priorite_normale():
    d = yaml.safe_load(lire("roles/ansible_pull_tour/defaults/main.yml"))
    assert d["ansible_pull_tour_nice"] == 0 and d["ansible_pull_tour_cpu_poids"] == 100
    gabarit = lire("roles/ansible_pull_tour/templates/empire-gitops-tour.service.j2")
    assert "Nice={{ ansible_pull_tour_nice }}" in gabarit and "Nice=19" not in gabarit
