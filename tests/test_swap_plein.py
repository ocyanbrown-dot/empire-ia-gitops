"""Ocyan 19/12 16:01Z, sur le swap plein de la tour : « tu vas réglé ça ».

Constat (etat/swap_tour.txt, 19/12 11:00 ET) : swap disque de 4 Gio plein depuis le 17/12 (vidé le 18/12 09:27, plein de
nouveau en 16 h) avec 3,74 Gio de RAM disponibles ; next-server (web de Langfuse) tué chaque heure dans la borne de
900m de son conteneur (CONSTRAINT_MEMCG). Rouge sur main : aucun swap compressé (module 586 zram-generator), l'alerte
sonne pour des pages froides, aucune alerte sur les processus tués, web de Langfuse sans réglage de Node.
Vert : rôle root zram_generator (officiel de systemd, sans redémarrage, sans swapoff), alerte jugée sur les pages
relues (node-mixin officiel), processus tués comptés, objectif Sloth sur la pression mémoire (PSI), surcouche mémoire
du web de Langfuse (doc officielle « Node.js memory settings »)."""
import json
import os
import re
import shutil
import subprocess

import pytest
import yaml

from conftest import RACINE


def lire(chemin):
    with open(os.path.join(RACINE, chemin), encoding="utf-8") as f:
        return f.read()


def charger_yaml(chemin):
    return yaml.safe_load(lire(chemin))


def taches(chemin):
    """Toutes les tâches d'un fichier de tâches, blocs et rescues compris, à plat."""
    out = []

    def parcourir(liste):
        for t in liste or []:
            out.append(t)
            for cle in ("block", "rescue", "always"):
                parcourir(t.get(cle))
    parcourir(charger_yaml(chemin))
    return out


# --- 1. Swap compressé en RAM : rôle root zram_generator ------------------------------------------------------------

def test_role_zram_generator_reglages_officiels():
    d = charger_yaml("roles/zram_generator/defaults/main.yml")
    assert sorted(d["zram_generator_hotes"]) == ["tour", "vps"]
    assert d["zram_generator_dropin"].startswith("/etc/systemd/zram-generator.conf.d/")
    assert d["zram_generator_preuve"].startswith("/var/lib/empire-ia/zram_")
    assert d["zram_generator_compression"] == "zstd"
    gabarit = lire("roles/zram_generator/templates/zram-generator.conf.j2")
    for cle in ("zram-size =", "compression-algorithm =", "swap-priority ="):
        assert cle in gabarit, cle


def test_role_zram_generator_sans_redemarrage_ni_swapoff():
    ts = taches("roles/zram_generator/tasks/main.yml")
    texte = lire("roles/zram_generator/tasks/main.yml")
    # Jamais le swap disque retiré, jamais d'arrêt de l'unité de swap. Seule exception (19/12, tests/test_oom_tour.py) :
    # zram0 refait quand son algorithme diffère du réglage, sous garde de mémoire, swap remis si la relance échoue.
    swapoffs = re.findall(r"argv: \[swapoff, ([^\]]+)\]", texte)
    assert swapoffs == ['"/dev/{{ zram_generator_device }}"'], swapoffs
    assert not re.search(r"state:\s*(stopped|reloaded)", texte)
    assert re.findall(r"name: \"([^\"]+)\"\n\s*state: restarted", texte) == ["systemd-zram-setup@{{ zram_generator_device }}.service"]
    assert "reboot" not in texte
    noms = [t.get("name", "") for t in ts]
    modprobe = [i for i, t in enumerate(ts) if "community.general.modprobe" in t]
    demarre = [i for i, t in enumerate(ts) if (t.get("ansible.builtin.systemd_service") or {}).get("state") == "started"]
    assert modprobe and demarre and modprobe[0] < demarre[0], noms
    assert (ts[modprobe[0]].get("loop") or []) == ["zram", "zstd"]
    assert (ts[demarre[0]]["ansible.builtin.systemd_service"]["name"]).startswith("dev-")
    # Paquet officiel d'Ubuntu, téléchargements réessayés.
    apt = [t for t in ts if "ansible.builtin.apt" in t]
    assert any(t["ansible.builtin.apt"]["name"] == "systemd-zram-generator" for t in apt)
    for t in apt:
        assert t.get("until") and t.get("retries"), t.get("name")
    # Fichier ordinaire (template), jamais un lien (systemd/zram-generator#241).
    assert any("ansible.builtin.template" in t for t in ts)
    # Preuve lisible par godadmin.
    preuve = [t for t in ts if (t.get("ansible.builtin.copy") or {}).get("dest") == "{{ zram_generator_preuve }}"]
    assert preuve and preuve[0]["ansible.builtin.copy"]["mode"] == "0644"


def test_play_root_et_preuve_recopiee():
    plays = charger_yaml("site.yml")
    zram = [p for p in plays if "zram_generator" in [r if isinstance(r, str) else r.get("role") for r in p.get("roles") or []]]
    assert len(zram) == 1
    assert zram[0]["hosts"] == "vps:tour" and "root" in zram[0]["tags"]
    assert "/var/lib/empire-ia/zram_tour.txt" in lire("site.yml")


def test_molecule_couvre_zram():
    assert "role: zram_generator" in lire("molecule/default/converge.yml")
    lots = json.loads(lire("molecule/default/lots.json"))["lots"]
    assert any("zram_generator" in l["roles"] for l in lots.values())
    assert "zram_instance.txt" in lire("molecule/default/verify.yml")
    assert "zram_generator" not in lire("ci/regles/molecule_a_couvrir.txt")


def test_collecteur_swap_dans_le_job_seulement():
    job = lire("nomad/jobs/node-exporter.nomad.hcl")
    bloc = job.split("node_exporter_args = [", 1)[1].split("]", 1)[0]
    assert '"--collector.swap"' in bloc
    # Le paquet Ubuntu (1.7.0) ne connaît pas ce collecteur (ajouté en 1.10.0).
    assert "collector.swap" not in lire("roles/node_exporter/defaults/main.yml")


# --- 2. Alerte jugée sur ce qui gêne vraiment ----------------------------------------------------------------------

def regles():
    return lire("roles/verite/templates/regles_verite.yml.j2")


def test_alerte_swap_jugee_sur_les_pages_relues():
    r = regles()
    bloc = r.split("- alert: SwapPresquePlein", 1)[1].split("- alert:", 1)[0]
    assert "machine:swap:pourcent > 90" in bloc and "machine:defauts_page_majeurs:par_seconde > 500" in bloc
    for rec in ("machine:defauts_page_majeurs:par_seconde", "machine:swap_entrees:pages_par_seconde",
                "machine:pression_memoire_complete:pourcent", "machine:tues_faute_de_memoire:1h",
                "machine:swap_zram:octets"):
        assert "record: " + rec in r, rec
    assert "node_vmstat_oom_kill" in r and "- alert: TueFauteDeMemoire" in r


def test_objectifs_plus_sur_le_swap_des_machines_linux():
    objectifs = charger_yaml("roles/verite/defaults/main.yml")["verite_objectifs_derive"]
    requetes = " ".join(o["requete"] for o in objectifs)
    for m in ("vps", "tour"):
        assert 'machine:swap:pourcent{machine="%s"}' % m not in requetes, m
        assert 'machine:defauts_page_majeurs:par_seconde{machine="%s"}' % m in requetes, m
        assert 'machine:tues_faute_de_memoire:1h{machine="%s"}' % m in requetes, m


def test_objectif_sloth_et_fiche_586():
    slo = charger_yaml("slo/zram.yaml")
    assert slo["service"] == "zram"
    assert "node_pressure_memory_stalled_seconds_total" in slo["slos"][0]["sli"]["raw"]["error_ratio_query"]
    assert "zram" in charger_yaml("roles/verite/defaults/main.yml")["verite_slo"]
    fiches = {m["numero"]: m for m in json.loads(lire("docs/SLO_MODULES.json"))["modules"]}
    f = fiches[586]
    assert "zram-generator" in f["module"] and f["sonde_slo"] == "slo-zram"
    assert f["preuve"]["travail"] == {"sloth": [["zram", "zram-pression-memoire"]]}
    c = f["comparaison_marche"]
    assert len([x for x in c["concurrents"] if all(x.get(k) for k in ("module", "depot", "etoiles", "version"))]) >= 2
    assert re.search(r"(?m)^\| 586 \| zram-generator ", lire("docs/REGISTRE_MODULES.md"))
    for t in ("outils/tests_prometheus/swap_plein.yml", "outils/tests_prometheus/sloth_zram.yml"):
        assert os.path.exists(os.path.join(RACINE, t)), t


def _promtool():
    for c in (os.environ.get("PROMTOOL_BIN"), shutil.which("promtool"),
              "/tmp/bin-prom/prometheus-3.17.0.linux-amd64/promtool"):
        if c and os.path.exists(c):
            return c
    return None


@pytest.mark.skipif(_promtool() is None, reason="promtool absent")
def test_promtool_swap_plein(tmp_path):
    import jinja2
    rendu = jinja2.Template(lire("roles/verite/templates/regles_verite.yml.j2")).render()
    (tmp_path / "regles_verite.yml").write_text(rendu, encoding="utf-8")
    essai = lire("outils/tests_prometheus/swap_plein.yml").replace("/tmp/regles_verite.yml",
                                                                  str(tmp_path / "regles_verite.yml"))
    (tmp_path / "swap_plein.yml").write_text(essai, encoding="utf-8")
    r = subprocess.run([_promtool(), "test", "rules", str(tmp_path / "swap_plein.yml")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# --- 3. Web de Langfuse tué chaque heure dans sa borne -------------------------------------------------------------

def test_web_langfuse_borne_avec_reglage_de_node():
    d = charger_yaml("roles/langfuse_tour/defaults/main.yml")
    memoire = d["langfuse_tour_web_memoire"]
    assert memoire.endswith("m")
    # Le tas de Node tient dans la borne du conteneur, avec de la place pour le reste du processus.
    assert int(d["langfuse_tour_web_tas_mio"]) < int(memoire[:-1])
    gabarit = lire("roles/langfuse_tour/templates/langfuse-memoire.yml.j2")
    assert "mem_limit: {{ langfuse_tour_web_memoire }}" in gabarit
    assert "memswap_limit: {{ langfuse_tour_web_memoire }}" in gabarit
    assert "--max-old-space-size={{ langfuse_tour_web_tas_mio }}" in gabarit


def test_web_langfuse_seul_relance_et_verifie():
    ts = taches("roles/langfuse_tour/tasks/main.yml")
    relance = [t for t in ts if t.get("name") == "Le web repart avec la surcouche (seul ce service)"]
    assert relance
    argv = relance[0]["ansible.builtin.command"]["argv"]
    assert "'--no-deps', langfuse_tour_service_web]" in argv.replace("\n", " ").replace("  ", " ")
    assert "langfuse_tour_surcouche_memoire" in argv
    sante = [t for t in ts if "/api/public/health" in str((t.get("ansible.builtin.uri") or {}).get("url", ""))]
    assert sante and sante[0].get("until")
    # Retour aux fichiers d'avant si le web ne répond plus.
    assert any("Retour du web" in t.get("name", "") for t in ts)
