"""Ocyan 19/12 03:26Z : « Mais c'est pas GitHub [GitOps] qui devrait dire à Nomad de replacer son travail. Genre, Nomad,
il devrait être autonome. Puis respecter les limites. Parce qu'en ce moment, Nomad, il devrait voir que le VPS, c'est
$30 max. Puis que la tour, puis le portable, c'est 85% max. » (docs/FOCUS.md [F-25] point 6, docs/RAPPELS.md [R-21]).

Ce que ces tests gardent :
1. chaque client Nomad réserve (100 - plafond) % de la puissance qu'il mesure (cpu.totalcompute), en MHz, donc n'alloue
   jamais plus que le plafond de sa machine ; les plafonds sont lus dans leur seule source, roles/eau/defaults/main.yml
   (eau_plafonds_pct, [F-26]), et le rôle qui les lit est rejoué quand ce fichier change (passages utilisateur et root) ;
2. chaque conteneur Docker de nomad/jobs est tenu à sa part (cpu_hard_limit) ; Prometheus lit les agents Nomad
   (part et usage CPU de chaque tâche) ; raw_exec n'a pas de plafond dur, et c'est écrit ;
3. le Nomad Autoscaler a l'APM officiel prometheus branché sur le Prometheus de la tour, sans sonde HTTP (#28813).
"""
import os
import re
import shutil
import subprocess
import tempfile

import jinja2
import pytest
import yaml

from conftest import RACINE


def lire(*p):
    with open(os.path.join(RACINE, *p), encoding="utf-8") as f:
        return f.read()


def charger_yaml(*p):
    return yaml.safe_load(lire(*p)) or {}


SOURCE = "roles/eau/defaults/main.yml"
PLAFONDS = charger_yaml(SOURCE)["eau_plafonds_pct"]


def test_plafonds_une_seule_source():
    """[F-26] : les rôles nomad et portable_windows lisent eau_plafonds_pct par lookup, jamais une copie des chiffres."""
    for d in ("roles/nomad/defaults/main.yml", "roles/portable_windows/defaults/main.yml"):
        texte = lire(d)
        assert SOURCE in texte and "eau_plafonds_pct" in texte, d
        assert "lookup('ansible.builtin.file', role_path ~ '/../eau/defaults/main.yml')" in texte, d
        ecrits = re.findall(r"(?m)^\s*(?:[a-z_]*plafond[a-z_]*|vps|tour|portable):\s*\d+\s*$", texte)
        assert not ecrits, "%s : plafond recopié %r" % (d, ecrits)


def _ansible_playbook():
    for c in (shutil.which("ansible-playbook"), "/tmp/ansvenv/bin/ansible-playbook"):
        if c and os.path.exists(c):
            return c
    pytest.skip("ansible-playbook absent")


def _evaluer(total_linux, total_portable):
    """Variables des rôles évaluées par le vrai Ansible, pour quatre machines : celles des plafonds d'Ocyan, un portable
    Ubuntu du père (classe portable, absent de la liste) et une machine inconnue."""
    ap = _ansible_playbook()
    d = tempfile.mkdtemp()
    try:
        with open(os.path.join(d, "p.yml"), "w", encoding="utf-8") as f:
            yaml.safe_dump([{
                "hosts": "all", "gather_facts": False,
                "vars_files": [os.path.join(RACINE, "roles/nomad/defaults/main.yml"),
                               os.path.join(RACINE, "roles/portable_windows/defaults/main.yml")],
                "tasks": [{"ansible.builtin.debug": {"msg": "R|{{ inventory_hostname }}|{{ nomad_plafond_machine }}|"
                                                            "{{ nomad_cpu_reserve_calculee }}|{{ portable_plafond_cpu }}|"
                                                            "{{ portable_cpu_reserve_calculee }}"}}],
            }], f, allow_unicode=True)
        with open(os.path.join(d, "inv"), "w", encoding="utf-8") as f:
            f.write("vps nomad_classe=leger\ntour nomad_classe=calcul\nportable nomad_classe=portable\n"
                    "pere1 nomad_classe=portable\ninconnu nomad_classe=calcul\n")
        env = dict(os.environ, ANSIBLE_LOCAL_TEMP=d, ANSIBLE_NOCOLOR="1", ANSIBLE_CONFIG=os.path.join(d, "aucun.cfg"))
        r = subprocess.run([ap, "-i", os.path.join(d, "inv"), "-c", "local", os.path.join(d, "p.yml"),
                            "-e", "role_path=" + os.path.join(RACINE, "roles/nomad"),
                            "-e", "nomad_cpu_total_mesure=%d" % total_linux,
                            "-e", "portable_cpu_total_mesure=%d" % total_portable],
                           capture_output=True, text=True, env=env, timeout=120, cwd=d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    sortie = {}
    for m in re.finditer(r'"R\|([a-z0-9]+)\|(\d+)\|(\d+)\|(\d+)\|(\d+)"', r.stdout):
        sortie[m.group(1)] = tuple(int(x) for x in m.groups()[1:])
    return sortie


def test_reserve_calculee_depuis_la_mesure():
    """Réservation = puissance mesurée x (100 - plafond) %, arrondie au MHz supérieur : Nomad alloue au plus le plafond."""
    total, total_portable = 4790, 20800  # VPS : 2 cœurs ; portable : 8 cœurs (valeurs d'essai)
    s = _evaluer(total, total_portable)
    for h in ("vps", "tour"):
        plafond = PLAFONDS[h]
        attendu = -(-total * (100 - plafond) // 100)
        assert s[h][0] == plafond and s[h][1] == attendu, (h, s[h])
        assert total - s[h][1] <= total * plafond / 100, "%s pourrait allouer plus que son plafond" % h
    # Portable Ubuntu du père : plafond des portables ; machine inconnue : le plus strict.
    assert s["pere1"][0] == PLAFONDS["portable"]
    assert s["inconnu"][0] == min(PLAFONDS.values())
    # Portable Windows (rôle portable_windows).
    assert s["portable"][2] == PLAFONDS["portable"]
    assert s["portable"][3] == -(-total_portable * (100 - PLAFONDS["portable"]) // 100)


def test_reserve_par_mhz_jamais_par_coeurs():
    """hashicorp/nomad #28670 : reserved.cores ne baisse pas la puissance allouable aux tâches en MHz."""
    for g in ("roles/nomad/templates/nomad.hcl.j2", "roles/portable_windows/templates/nomad.hcl.j2"):
        texte = lire(g)
        bloc = re.search(r"(?ms)^\s*reserved\s*\{(.*?)^\s*\}", texte)
        assert bloc, g
        assert re.search(r"(?m)^\s*cpu\s*=\s*\{\{\s*[a-z_]+_cpu_reserve_mesuree", bloc.group(1)), g
        assert not re.search(r"(?m)^\s*cores\s*=", bloc.group(1)), g
    taches = lire("roles/nomad/tasks/main.yml")
    assert "nomad_cpu_reserve_calculee" in taches and "cpu.totalcompute" in taches
    assert "portable_cpu_reserve_calculee" in lire("roles/portable_windows/tasks/main.yml")


def _rendre(gabarit, **v):
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    # Filtre extract d'Ansible (lu dans le modèle pour les serveurs Nomad du groupe nomad_serveurs).
    env.filters["extract"] = lambda cle, conteneur, attribut=None: (
        conteneur[cle][attribut] if attribut else conteneur[cle])
    v.setdefault("hostvars", {"tour": {"maillage_ip": "100.64.0.2"}})
    v.setdefault("nomad_raft_multiplier", 1)
    v.setdefault("nomad_serveurs_adresses", ["100.64.0.2"])
    return env.from_string(lire(gabarit)).render(**v)


def test_config_des_clients_valide():
    """La config rendue de chaque client passe nomad config validate (binaire officiel, s'il est là)."""
    nomad = shutil.which("nomad") or "/tmp/nomadbin/nomad"
    configs = {
        "tour": _rendre("roles/nomad/templates/nomad.hcl.j2", nomad_datacenter="empire", inventory_hostname="tour",
                        groups={"nomad_serveurs": ["tour"]}, nomad_classe="calcul", nomad_serveur_adresse="100.64.0.2",
                        nomad_cpu_reserve_mesuree=1500, nomad_cpu_reserve=200, nomad_memoire_reserve=512),
        "vps": _rendre("roles/nomad/templates/nomad.hcl.j2", nomad_datacenter="empire", inventory_hostname="vps",
                       groups={"nomad_serveurs": ["tour"]}, nomad_classe="leger", nomad_serveur_adresse="100.64.0.2",
                       nomad_cpu_reserve_mesuree=3353, nomad_cpu_reserve=1500, nomad_memoire_reserve=2048),
        # Chemin Linux pour l'essai : data_dir doit être absolu pour le binaire Linux.
        "portable": _rendre("roles/portable_windows/templates/nomad.hcl.j2", nomad_datacenter="empire",
                            nomad_dossier="/opt/essai", nomad_serveur_adresse="100.64.0.2",
                            portable_cpu_reserve_mesuree=3120),
    }
    for nom, texte in configs.items():
        assert re.search(r"(?m)^\s*reserved\s*\{", texte), nom
    if not os.path.exists(nomad):
        pytest.skip("binaire nomad absent")
    d = tempfile.mkdtemp()
    try:
        for nom, texte in configs.items():
            f = os.path.join(d, nom + ".hcl")
            open(f, "w", encoding="utf-8").write(texte)
            r = subprocess.run([nomad, "config", "validate", f], capture_output=True, text=True, timeout=60)
            assert r.returncode == 0 and "Configuration is valid" in r.stdout, (nom, r.stdout, r.stderr)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _jobs():
    d = os.path.join(RACINE, "nomad/jobs")
    return {f: open(os.path.join(d, f), encoding="utf-8").read() for f in sorted(os.listdir(d)) if f.endswith(".hcl")}


def _taches(texte):
    """(nom, pilote, texte de la tâche) de chaque bloc task d'un job (niveau d'accolades suivi)."""
    out = []
    for m in re.finditer(r'(?m)^\s*task\s+"([^"]+)"\s*\{', texte):
        i, n = m.end(), 1
        while n and i < len(texte):
            n += {"{": 1, "}": -1}.get(texte[i], 0)
            i += 1
        corps = texte[m.end():i]
        pilote = re.search(r'(?m)^\s*driver\s*=\s*"([^"]+)"', corps)
        out.append((m.group(1), pilote.group(1) if pilote else "", corps))
    return out


def test_conteneurs_tenus_a_leur_part():
    """Chaque tâche docker a cpu_hard_limit = true et une part resources.cpu : elle ne dépasse jamais sa part."""
    vus = 0
    for f, texte in _jobs().items():
        for nom, pilote, corps in _taches(texte):
            # Part en MHz (cpu), ou cœurs réservés (cores : cpuset, limite dure du pilote exec, registre 5).
            assert re.search(r"(?ms)^\s*resources\s*\{[^}]*^\s*(cpu|cores)\s*=\s*\d+", corps), (f, nom)
            if pilote == "docker":
                vus += 1
                assert re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true\s*$", corps), "%s : tâche %s sans cpu_hard_limit" % (f, nom)
    assert vus >= 5


# Clients Docker de Nomad lus le 19/12 21:55Z (nomad node status : cpu.totalcompute en MHz, cpu.numcores).
CLIENTS_DOCKER = {"tour": (14400, 4), "portable_linux": (20965, 7), "portable": (23960, 8)}


def test_quota_cfs_au_moins_1_ms_sur_chaque_client():
    """Docker refuse un quota CFS sous 1 ms : « CPU cfs quota can not be less than 1ms (i.e. 1000) » (canari-nomad, 20 MHz,
    sur portable_linux le 19/12 20:07 et 21:07Z : allocation failed, fiche 42 bloquée à RÉPOND). Nomad 2.1.1
    (drivers/docker/driver.go) : CPUQuota = int(cpu / cpu.totalcompute * cpu_cfs_period) * numcores, période 100 000 µs.
    Chaque tâche docker tenue par cpu_hard_limit doit donc demander assez de MHz pour 1 ms sur chaque client, avec marge
    (part pour un cœur à 5 GHz : 50 MHz)."""
    for f, texte in _jobs().items():
        for nom, pilote, corps in _taches(texte):
            if pilote != "docker" or not re.search(r"(?m)^\s*cpu_hard_limit\s*=\s*true", corps):
                continue
            cpu = int(re.search(r"(?ms)^\s*resources\s*\{[^}]*^\s*cpu\s*=\s*(\d+)", corps).group(1))
            periode = re.search(r"(?m)^\s*cpu_cfs_period\s*=\s*(\d+)", corps)
            periode = int(periode.group(1)) if periode else 100000
            for client, (total, coeurs) in CLIENTS_DOCKER.items():
                quota = int(cpu / total * periode) * coeurs
                assert quota >= 1000, "%s : tâche %s, %d MHz -> quota %d µs < 1 ms sur %s" % (f, nom, cpu, quota, client)
            assert cpu >= 50, "%s : tâche %s, %d MHz sous la marge de 50 MHz" % (f, nom, cpu)


def test_raw_exec_sans_plafond_dur_dit():
    """raw_exec n'a pas de limite CPU dure (doc officielle) : c'est écrit dans les erreurs connues de Nomad, avec chaque
    job raw_exec du dépôt, pour que personne ne croie la tâche tenue à sa part."""
    erreurs = lire("docs/erreurs_connues/nomad.md")
    ligne = [l for l in erreurs.splitlines() if l.startswith("| ") and "raw_exec : aucune limite CPU dure" in l]
    assert ligne, "raw_exec sans plafond dur non écrit dans docs/erreurs_connues/nomad.md"
    for f, texte in _jobs().items():
        for nom, pilote, _ in _taches(texte):
            if pilote == "raw_exec":
                job = re.search(r'(?m)^job\s+"([^"]+)"', texte).group(1)
                assert job in ligne[0] or (job == "autoscaler" and "autoscaler" in ligne[0]), (f, job)


def _bloc_nomad_prometheus():
    conf = lire("roles/verite/templates/prometheus.yml.j2")
    m = re.search(r"(?ms)^  - job_name: nomad\n.*?(?=^  - job_name: |\Z)", conf)
    assert m, "job nomad absent de prometheus.yml.j2"
    return m.group(0)


def test_prometheus_lit_les_agents_nomad():
    """Les mesures de chaque agent Nomad (part et usage CPU de chaque tâche) sont lues par le Prometheus de la tour, sur
    les mêmes machines que node_exporter et windows_exporter."""
    bloc = _bloc_nomad_prometheus()
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["combine"] = lambda a, b: {**a, **b}
    env.filters["regex_replace"] = lambda s, motif, r: re.sub(motif, r, s)
    defauts = charger_yaml("roles/verite/defaults/main.yml")
    rendu = yaml.safe_load(env.from_string(bloc).render(
        verite_machines=defauts["verite_machines"], verite_machines_windows=defauts["verite_machines_windows"],
        verite_nomad_port=defauts["verite_nomad_port"],
        verite_nomad_agents_ports_propres={"portable_linux": "100.64.0.3:4656"}))[0]
    assert rendu["metrics_path"] == "/v1/metrics" and rendu["params"] == {"format": ["prometheus"]}
    cibles = {c["labels"]["machine"]: c["targets"][0] for c in rendu["static_configs"]}
    assert cibles == {"vps": "100.64.0.1:4646", "tour": "100.64.0.2:4646", "portable": "100.64.0.3:4646",
                      "portable_linux": "100.64.0.3:4656"}
    for g in ("roles/nomad/templates/nomad.hcl.j2", "roles/portable_windows/templates/nomad.hcl.j2"):
        t = lire(g)
        assert "publish_allocation_metrics = true" in t and "prometheus_metrics         = true" in t, g
    regles = lire("roles/verite/templates/regles_verite.yml.j2")
    for r in ("record: tache_nomad:cpu_mhz:pic_1j", "record: tache_nomad:cpu_mhz:part", "alert: TacheNomadAuBoutDeSaPart",
              "record: noeud_nomad:cpu_mhz:libre", "nomad_client_allocs_cpu_total_ticks",
              "nomad_client_allocs_cpu_allocated", "nomad_client_unallocated_cpu"):
        assert r in regles, r
    assert os.path.exists(os.path.join(RACINE, "outils/tests_prometheus/part_cpu_nomad.yml"))


def test_puissance_de_chaque_noeud_lue_a_chaque_passage():
    """Preuve hors de la config : ce que chaque client peut allouer (cpu.totalcompute, cpu.usablecompute, MHz alloués)
    est lu chez Nomad et recopié dans etat/nomad_lecture.txt."""
    plays = yaml.safe_load(lire("site.yml"))
    taches = [t for p in plays if p.get("name") == "Contrôleur, début du passage lancé par la tour"
              for t in p.get("tasks") or []]
    lecture = [t for t in taches if t.get("name") == "Serveur Nomad lu (nœuds et job prefect-worker)"]
    assert lecture
    script = lecture[0]["ansible.builtin.shell"]
    assert "cpu\\.(numcores|totalcompute|usablecompute)" in script and "MHz" in script
    assert script.lstrip().startswith("set -o pipefail") and lecture[0]["args"]["executable"] == "/bin/bash"


def test_autoscaler_apm_prometheus_sans_sonde_http():
    t = lire("nomad/jobs/autoscaler.nomad.hcl")
    defauts = charger_yaml("roles/verite/defaults/main.yml")
    url = defauts["verite_url_depuis_vps"].replace("{{ prometheus_port }}", str(defauts["prometheus_port"]))
    m = re.search(r'(?ms)^apm "prometheus" \{\s*driver\s*=\s*"prometheus"\s*config\s*=\s*\{\s*address\s*=\s*"([^"]+)"', t)
    assert m and m.group(1) == url, "APM prometheus de l'autoscaler absent ou pas sur le Prometheus de la tour"
    assert 'apm "nomad-apm"' in t
    # hashicorp/nomad #28813 (2.1.1) : pas de bloc check ; santé du déploiement par l'état des tâches.
    assert not re.search(r"(?m)^\s*check\s*\{", t)
    assert re.search(r'(?m)^\s*health_check\s*=\s*"task_states"', t)
    # Tout bloc scaling futur porte ses bornes et une politique (aucun aujourd'hui : aucun job n'a de copies à faire varier).
    for f, texte in _jobs().items():
        for m in re.finditer(r"(?m)^\s*scaling\s*\{", texte):
            suite = texte[m.end():m.end() + 2000]
            assert re.search(r"(?m)^\s*min\s*=", suite) and re.search(r"(?m)^\s*max\s*=", suite), f
            assert re.search(r"(?m)^\s*policy\s*\{", suite), f


def test_role_rejoue_quand_le_fichier_lu_change(charger):
    """Passage utilisateur : un changement de roles/eau/defaults/main.yml fait rejouer portable_windows, qui y lit le
    plafond du portable (sinon la réservation du portable garderait l'ancien plafond)."""
    module = charger("roles/ansible_pull/files/roles_a_jouer.py")
    d = tempfile.mkdtemp()
    g = lambda *a: subprocess.run(["git", "-C", d] + list(a), capture_output=True, text=True, check=True).stdout  # noqa: E731
    try:
        for f in (SOURCE, "roles/portable_windows/defaults/main.yml", "roles/eau/tasks/main.yml"):
            os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
            shutil.copy(os.path.join(RACINE, f), os.path.join(d, f))
        os.makedirs(os.path.join(d, "roles/portable_windows/tasks"), exist_ok=True)
        open(os.path.join(d, "roles/portable_windows/tasks/main.yml"), "w").write("- debug: msg=x\n")
        open(os.path.join(d, "site.yml"), "w").write("---\n- name: Portable\n  hosts: portable\n  roles:\n"
                                                    "    - role: portable_windows\n")
        g("init", "-q")
        g("config", "user.email", "essai@local")
        g("config", "user.name", "essai")
        g("add", "-A")
        g("commit", "-qm", "c0")
        c0 = g("rev-parse", "HEAD").strip()
        t = open(os.path.join(d, SOURCE), encoding="utf-8").read()
        open(os.path.join(d, SOURCE), "w", encoding="utf-8").write(t.replace("portable: 85", "portable: 80"))
        g("commit", "-qam", "plafond du portable changé")
        assert module.roles_a_jouer(d, c0, "Portable", ["portable_windows"]) == ["portable_windows"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_racine_rejoue_le_role_qui_lit_le_fichier():
    """Passage root : le rôle nomad compte comme changé quand roles/eau/defaults/main.yml change (lus_par)."""
    script = lire("roles/gitops_racine/templates/empire-gitops-racine.sh.j2")
    m = re.search(r"(?m)^\s*(lus_par\(\) \{.*\})\s*$", script)
    assert m, "lus_par absent du script root"
    assert 'mapfile -t L < <(lus_par "$x")' in script and 'CHEMINS+=("$c"); done < <(lus_par "$x")' in script
    d = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(d, "roles/nomad/defaults"))
        shutil.copy(os.path.join(RACINE, "roles/nomad/defaults/main.yml"), os.path.join(d, "roles/nomad/defaults/main.yml"))
        r = subprocess.run(["bash", "-c", m.group(1) + '\nlus_par nomad'], capture_output=True, text=True, cwd=d, timeout=30)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    lignes = r.stdout.split()
    assert lignes[0] == "roles/nomad" and SOURCE in lignes, r.stdout


def test_reserve_memoire_et_disque_meme_marge_que_le_cpu():
    """Ocyan 19/12 10:16 PM ET, puis « le trio CPU, mémoire ET stockage » : chaque client réserve aussi (100 - plafond) %
    de la mémoire et du disque que Nomad mesure (NodeResources, Mio), VPS 45 %, tour et EliteBook 15 %, portables 10 %."""
    ap = _ansible_playbook()
    mem, disque = 15432, 118554
    d = tempfile.mkdtemp()
    try:
        with open(os.path.join(d, "p.yml"), "w", encoding="utf-8") as f:
            yaml.safe_dump([{
                "hosts": "all", "gather_facts": False,
                "vars_files": [os.path.join(RACINE, "roles/nomad/defaults/main.yml"),
                               os.path.join(RACINE, "roles/portable_windows/defaults/main.yml")],
                "tasks": [{"ansible.builtin.debug": {"msg": "R|{{ inventory_hostname }}|{{ nomad_plafond_machine }}|"
                                                            "{{ nomad_memoire_reserve_calculee }}|"
                                                            "{{ nomad_disque_reserve_calculee }}|"
                                                            "{{ portable_memoire_reserve_calculee }}|"
                                                            "{{ portable_disque_reserve_calculee }}"}}],
            }], f, allow_unicode=True)
        with open(os.path.join(d, "inv"), "w", encoding="utf-8") as f:
            f.write("vps nomad_classe=leger\ntour nomad_classe=calcul\nportable nomad_classe=portable\n"
                    "portable_linux nomad_classe=calcul nomad_machine=portable\n")
        env = dict(os.environ, ANSIBLE_LOCAL_TEMP=d, ANSIBLE_NOCOLOR="1", ANSIBLE_CONFIG=os.path.join(d, "aucun.cfg"))
        r = subprocess.run([ap, "-i", os.path.join(d, "inv"), "-c", "local", os.path.join(d, "p.yml"),
                            "-e", "role_path=" + os.path.join(RACINE, "roles/nomad"),
                            "-e", "nomad_memoire_totale_mesure=%d" % mem, "-e", "nomad_disque_total_mesure=%d" % disque,
                            "-e", "portable_memoire_totale_mesure=%d" % mem,
                            "-e", "portable_disque_total_mesure=%d" % disque],
                           capture_output=True, text=True, env=env, timeout=120, cwd=d)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    s = {m.group(1): tuple(int(x) for x in m.groups()[1:])
         for m in re.finditer(r'"R\|([a-z0-9_]+)\|(\d+)\|(\d+)\|(\d+)\|(\d+)\|(\d+)"', r.stdout)}
    marge = {"vps": 45, "tour": 15, "portable_linux": 15}
    for h, pct in marge.items():
        assert 100 - s[h][0] == pct, (h, s[h])
        assert s[h][1] == -(-mem * pct // 100) and s[h][2] == -(-disque * pct // 100), (h, s[h])
    # EliteBook, client Windows (rôle portable_windows) : 15 %.
    assert s["portable"][3] == -(-mem * 15 // 100) and s["portable"][4] == -(-disque * 15 // 100)
    # Portables Ubuntu 1 à 3 : 10 % (plafond 90 de la seule source).
    assert 100 - PLAFONDS["portables_ubuntu"] == 10


def test_reserve_du_trio_dans_chaque_client():
    """Le bloc reserved de chaque gabarit de client porte cpu, memory et disk mesurés, lus dans l'empreinte de Nomad."""
    for g, pre in (("roles/nomad/templates/nomad.hcl.j2", "nomad"),
                   ("roles/portable_windows/templates/nomad.hcl.j2", "portable")):
        bloc = re.search(r"(?ms)^\s*reserved\s*\{(.*?)^\s*\}", lire(g)).group(1)
        for cle, var in (("cpu", "cpu_reserve_mesuree"), ("memory", "memoire_reserve_mesuree"),
                         ("disk", "disque_reserve_mesuree")):
            assert re.search(r"(?m)^\s*%s\s*=\s*\{\{\s*%s_%s" % (cle, pre, var), bloc), (g, cle)
    for t in ("roles/nomad/tasks/main.yml", "roles/portable_windows/tasks/main.yml"):
        texte = lire(t)
        assert "NodeResources" in texte and "MemoryMB" in texte and "DiskMB" in texte, t


def test_disque_dit_placement_seulement():
    """ephemeral_disk et reserved.disk ne servent qu'au placement (doc officielle « does not enforce this limit », mesure
    du 19/12) : c'est écrit, pour que personne ne les prenne pour un plafond dur."""
    erreurs = lire("docs/erreurs_connues/nomad.md")
    assert any(l.startswith("| ") and "ephemeral_disk" in l and "placement" in l for l in erreurs.splitlines())
