"""Chantier anti-favoritisme-route-nomad (24/12).

Garde-fous pour la proposition outils/route-nomad.propose et pour le POOL de dispersion du job session-commande.

Deux choses prouvées ici, hors ligne (aucun accès Nomad) :

1. NON-RÉGRESSION du routage : la proposition prend EXACTEMENT les mêmes décisions « origine seule » (pin sur la
   tour) que la source live roles/repartiteur/files/route_nomad.py, pour une table de commandes représentatives. Le pin
   protège des ressources qui n'existent que sur l'origine (clés ~/.ssh, dépôt GitOps hors ~/travail) : l'affaiblir
   serait un faux négatif qui casse la Bash d'Opus. Ce test interdit tout glissement de la décision de routage.

2. ANTI-FAVORITISME par le pool : le vrai favoritisme résiduel n'est pas dans la regex mais dans l'ensemble des nœuds
   ÉLIGIBLES au job de dispersion (métas fichiers_sessions + outils_sessions, posées par le rôle repartiteur sur les
   clients). Le jumeau calcul vide portable_linux doit être un citoyen de session à part entière (Ocyan 24/12 « dès
   qu'il est branché il travaille comme n'importe qui ») pour que la charge ne se concentre pas sur la tour.
"""
import importlib.util
import os
from importlib.machinery import SourceFileLoader

import yaml

from conftest import RACINE

LIVE = os.path.join(RACINE, "roles/repartiteur/files/route_nomad.py")
PROPOSE = os.path.join(RACINE, "outils/route-nomad.propose")


def _charger(nom, chemin):
    # loader explicite : le fichier proposé (.propose) n'a pas l'extension .py que l'inférence attend.
    loader = SourceFileLoader(nom, chemin)
    spec = importlib.util.spec_from_loader(nom, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def _lire(chemin):
    return open(os.path.join(RACINE, chemin), encoding="utf-8").read()


# (commande, dossier relatif à la racine de travail, origine_seule attendue) — « True » = pin sur la tour.
TRAVAIL = "/home/godadmin/travail"
CAS = [
    ("ls -la", TRAVAIL + "/wt-x", False),                      # lecture banale, dans ~/travail : dispersable
    ("echo bonjour", TRAVAIL, False),
    ("python3 outils/registre_live.py", TRAVAIL + "/wt-x", False),
    ("ssh vps true", TRAVAIL, True),                           # parle au VPS : clés sur la tour
    ("ssh vps true 2>/dev/null; ls -la", TRAVAIL, True),       # l'idiome de vérification NFS-log : pin assumé
    ("gh pr list", TRAVAIL, True),                             # gh authentifié sur le VPS
    ("sudo gh auth status", TRAVAIL, True),                    # gh après un préfixe : la regex doit encore épingler
    ("git push origin main", TRAVAIL + "/wt-x", True),         # dépôt distant
    ("git -C /x pull --ff-only", TRAVAIL, True),
    ("git clone vps:/srv/r.git", TRAVAIL, True),
    ("git status", TRAVAIL + "/wt-x", False),                  # status local : pas de distant → dispersable
    ("cat ~/.ssh/config", TRAVAIL, True),                      # touche aux clés : origine
    ("rsync -a a vps:/b", TRAVAIL, True),
    ("ls -la", "/opt/empire-ansible", True),                  # hors de ~/travail (non lié) : fichiers sur l'origine
    ("make build", "/var/tmp/hors-travail", True),
]
# Note live (tour) : ~/empire-ia-gitops est DÉPLACÉ dans ~/travail et relié par un lien (repartiteur_travail_deplaces) ;
# realpath le résout donc sous ~/travail → dispersable, pas épinglé. C'est voulu (moins de charge sur la tour) mais
# dépend du lien côté hôte, donc hors de cette table déterministe.


def _origine_seule(mod, commande, dossier):
    """True si le module routerait la commande vers le job « origine seule » (pin tour)."""
    return mod.job_pour(commande, dossier, TRAVAIL) == mod.JOB_ORIGINE


def test_proposition_route_comme_le_live_sans_regression():
    live = _charger("route_nomad_live", LIVE)
    prop = _charger("route_nomad_propose", PROPOSE)
    for commande, dossier, attendu in CAS:
        d_live = _origine_seule(live, commande, dossier)
        d_prop = _origine_seule(prop, commande, dossier)
        assert d_live == d_prop, f"la proposition dévie du live pour {commande!r} dans {dossier}"
        assert d_prop == attendu, f"décision inattendue pour {commande!r} dans {dossier} : {d_prop}, attendu {attendu}"


def test_hook_et_aller_retour_inchanges_dans_la_proposition():
    prop = _charger("route_nomad_propose_hook", PROPOSE)
    # Le hook réécrit toujours en `route-nomad lance`, sans décision de permission, et reste idempotent.
    entree = {"tool_name": "Bash", "tool_input": {"command": "ls -la"}}
    sortie = prop.hook(entree)["hookSpecificOutput"]
    assert sortie["hookEventName"] == "PreToolUse" and "permissionDecision" not in sortie
    u = sortie["updatedInput"]
    assert "route-nomad lance" in u["command"].split("\n", 1)[0] and "\nls -la\n" in u["command"]
    assert prop.hook({"tool_name": "Bash", "tool_input": {"command": u["command"]}}) is None
    # Secrets toujours exclus de l'environnement recopié.
    env = prop.environnement({"HOME": "/home/godadmin", "GH_TOKEN": "x", "LANG": "C"})
    assert env == {"HOME": "/home/godadmin", "LANG": "C"}


def test_limite_de_placement_bloque_est_opt_in():
    """Le seul ajout de la proposition : une limite d'attente, inerte par défaut (0 = comportement d'origine)."""
    texte = open(PROPOSE, encoding="utf-8").read()
    assert "ROUTE_NOMAD_BLOQUE_MAX" in texte, "la proposition doit porter la limite anti-mur"
    assert 'os.environ.get("ROUTE_NOMAD_BLOQUE_MAX", "0")' in texte, "défaut 0 = aucune limite = d'origine"
    # Pas d'appel à sur_place ajouté hors du garde bloque_max (pas de repli sauvage sur l'origine).
    assert "if bloque_max and bloque_depuis" in texte


def test_portable_linux_citoyen_de_session_pour_la_dispersion():
    """Anti-favoritisme : le jumeau calcul vide doit être éligible au job de dispersion (sinon la tour hérite tout)."""
    inv = yaml.safe_load(_lire("inventory/hosts.yml"))["all"]["children"]
    clients = inv["repartiteur_clients"]["hosts"]
    assert "portable_linux" in clients, "portable_linux doit être client NFS du répartiteur (pool de dispersion)"
    pl = yaml.safe_load(_lire("host_vars/portable_linux.yml"))
    assert pl.get("sessions_claude") == "oui", "portable_linux doit être citoyen de session"
    assert pl.get("maillage_ip"), "sans maillage_ip il est sauté : pas monté, pas de méta, exclu de la dispersion"
    assert pl.get("nomad_classe") == "calcul", "classe calcul (jumeau de la tour), jamais leger (exclu par le job)"


def test_le_vps_jamais_dans_le_pool_de_dispersion():
    """Hermes gardé : le VPS (classe leger) est exclu du job et jamais client du répartiteur."""
    inv = yaml.safe_load(_lire("inventory/hosts.yml"))["all"]["children"]
    assert "vps" not in inv["repartiteur_clients"]["hosts"]
    defauts = yaml.safe_load(_lire("roles/repartiteur/defaults/main.yml"))
    assert "vps" in defauts["repartiteur_interdits"]
