"""Ocyan 19/12 18:13Z : « sur la tour en ce moment, je vois memory, C group out of memory, kill the process. Fois 1, 2,
3, [...] 15 fois. »

Constat lu (etat/racine_releve_tour.txt, 19/12 12:45 ET ; etat/zram_tour.txt, 12:51 ET) : next-server (web de Langfuse)
tué à 11:17, 11:26, 11:38 et 12:15 ET dans sa borne de 900 Mo ; les deux swaps de la tour pleins (disque 4,28 sur
4,29 Go, zram 4,21 sur 4,29 Go) ; /dev/zram0 en lzo-rle alors que le réglage du dépôt dit zstd : l'appareil existait
déjà au démarrage et le rôle ne le refait jamais (aucun swapoff).

Rouge sur main :
1. rien n'écrit etat/oom_tour.txt : personne ne voit la borne réelle du web (docker inspect), son compteur d'OOM
   (memory.events du cgroup) ni qui mange la mémoire de la tour ;
2. le rôle zram_generator laisse zram0 dans un autre algorithme que celui du réglage, pour toujours.
Vert : relevé écrit à chaque passage du rôle langfuse_tour ; zram0 refait (swapoff, relance de
systemd-zram-setup@zram0, swapon) seulement si l'algorithme diffère ET si la mémoire disponible reçoit ce qui revient
de zram, avec retour du swap si la relance échoue."""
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
    for mot in ("HostConfig.Memory", "NODE_OPTIONS", "memory.events", "oom_kill", "MemAvailable"):
        assert mot in texte, mot
    # Journal du noyau illisible = dit tel quel, jamais « 0 OOM » par défaut (FOCUS [F-10]).
    assert "illisible" in texte


def test_zram_refait_si_algorithme_different_avec_garde_memoire():
    ts = taches("roles/zram_generator/tasks/main.yml")
    texte = lire("roles/zram_generator/tasks/main.yml")
    swapoff = [t for t in ts if (t.get("ansible.builtin.command") or {}).get("argv", [None])[0] == "swapoff"]
    assert len(swapoff) == 1, "aucun swapoff de zram0 quand l'algorithme diffère"
    relance = [t for t in ts if (t.get("ansible.builtin.systemd_service") or {}).get("state") == "restarted"]
    assert len(relance) == 1 and relance[0]["ansible.builtin.systemd_service"]["name"].startswith("systemd-zram-setup@")
    # La bascule n'a lieu que si l'algorithme diffère et que la mémoire disponible reçoit les pages de zram.
    bloc = [t for t in ts if "rescue" in t and any(x is swapoff[0] for x in t.get("block") or [])]
    assert bloc, "swapoff hors d'un block avec rescue"
    garde = str(bloc[0].get("when"))
    assert "zram_generator_algo_actuel" in garde and "zram_generator_bascule_possible" in garde
    assert "zram_generator_marge_octets" in texte
    # Retour du swap si la relance échoue (systemd/zram-generator#226).
    assert any((t.get("ansible.builtin.systemd_service") or {}).get("state") == "started" for t in bloc[0]["rescue"])
