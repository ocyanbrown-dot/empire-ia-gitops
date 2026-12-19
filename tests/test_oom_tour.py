"""Ocyan 19/12 18:13Z : « sur la tour en ce moment, je vois memory, C group out of memory, kill the process. Fois 1, 2,
3, [...] 15 fois. »

Constat lu (etat/racine_releve_tour.txt, 19/12 12:45 ET ; etat/zram_tour.txt, 12:51 ET) : next-server (web de Langfuse)
tué à 11:17, 11:26, 11:38 et 12:15 ET dans sa borne de 900 Mo ; les deux swaps de la tour pleins (disque 4,28 sur
4,29 Go, zram 4,21 sur 4,29 Go) ; /dev/zram0 en lzo-rle alors que le réglage du dépôt dit zstd : l'appareil existait
déjà au démarrage et le rôle ne le refait jamais (aucun swapoff).

Rouge sur main :
rien n'écrit etat/oom_tour.txt : personne ne voit la borne réelle du web (docker inspect), son compteur d'OOM
   (memory.events du cgroup) ni qui mange la mémoire de la tour ;
Vert : relevé écrit à chaque passage du rôle langfuse_tour.
zram0 en lzo-rle : la bascule (swapoff, relance de systemd-zram-setup@zram0) a échoué dans Molecule le 19/12 (la
relance sort en erreur, le swap ne revient pas) ; retirée de cette PR, notée dans docs/erreurs_connues/zram_generator.md."""
import os
import re

import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def taches(chemin):
    out = []

    def parcourir(liste):
        for t in liste or []:
            out.append(t)
            for cle in ("block", "rescue", "always"):
                parcourir(t.get(cle))
    parcourir(yaml.safe_load(lire(chemin)))
    return out


def test_oom_tour_ecrit_par_langfuse_tour():
    ts = taches("roles/langfuse_tour/tasks/main.yml")
    ecrit = [t for t in ts if str((t.get("ansible.builtin.copy") or {}).get("dest", "")).endswith("/etat/oom_tour.txt")]
    assert len(ecrit) == 1, "etat/oom_tour.txt n'est écrit par aucune tâche de langfuse_tour"
    assert ecrit[0].get("delegate_to") == "vps"
    texte = lire("roles/langfuse_tour/tasks/main.yml")
    # Borne réelle et réglage de Node lus par Docker, compteur d'OOM du noyau lu dans le cgroup du conteneur.
    # VmSwap (19/12 18:55Z) : swap de 8 Go plein, RSS des plus gros processus loin du compte : qui tient le swap.
    for mot in ("HostConfig.Memory", "NODE_OPTIONS", "memory.events", "oom_kill", "MemAvailable", "VmSwap"):
        assert mot in texte, mot
    # Journal du noyau illisible = dit tel quel, jamais « 0 OOM » par défaut (FOCUS [F-10]).
    assert "illisible" in texte

