"""Porte LiteLLM et cache Redis en job Nomad (docs/NOMAD_PARTOUT.md, lot C ; Ocyan 20/12 : « TOUT doit être un job nomad »).

Rouge sur main : la porte tourne dans le compose « passage » du VPS, hors de Nomad. Vert : job porte-litellm, mêmes images,
mêmes adresses ; le rôle arrête l'ancien compose, pose la variable du job, et remet l'ancien compose si Nomad ne sert pas,
sans jamais réessayer les mêmes réglages (Ocyan 21/12 : « arrêter de faire des boucles infernales sans fin »).
Les tâches réelles du rôle sont jouées par ansible-playbook contre un faux Nomad et un faux docker."""
import http.server
import json
import os
import re
import shutil
import subprocess
import threading

import pytest
import yaml

from conftest import RACINE

JOB = os.path.join(RACINE, "nomad/jobs/porte-litellm.nomad.hcl")
ROLE = os.path.join(RACINE, "roles/passage_litellm")


def _lire(chemin):
    with open(chemin, encoding="utf-8") as f:
        return f.read()


def test_job_memes_images_memes_adresses():
    job = _lire(JOB)
    assert "v1.114.0@sha256:083269b7619034e75be8fbbd04aa05abadcdd509cc48b786338bd81bf5754ab4" in job
    assert "8.12-alpine@sha256:7c001f908c1ff6b7cb87fabf75dce17abea4de0f4a4a1e26d94a43a7c2a4ddb2" in job
    assert '"--host", "127.0.0.1", "--port", "4000"' in job and "--bind 127.0.0.1 --port 6390" in job
    assert "--maxmemory 256mb --maxmemory-policy allkeys-lru --save '' --appendonly no" in job
    assert re.search(r"# contrainte : [^\n]*\n\s*constraint \{\s*attribute = \"\$\{node.unique.name\}\"\s*value\s*= \"vps\"", job)
    assert job.count("cpu_hard_limit = true") == 2


def test_part_du_vps():
    """1400 MHz libres sous le plafond de 55 % (nomad_lecture.txt, 21/12 15 h 20 ET)."""
    assert sum(int(x) for x in re.findall(r"(?m)^\s*cpu\s*=\s*(\d+)", _lire(JOB))) <= 1400


def test_plus_de_compose():
    assert not os.path.exists(os.path.join(ROLE, "templates/compose.yaml.j2"))
    assert "passage_litellm" not in _lire(os.path.join(RACINE, "ci/regles/hors_nomad_reclasses.txt"))


def test_preuve_trouve_le_conteneur_de_nomad(charger, monkeypatch):
    m = charger("roles/passage_litellm/files/preuve_passage.py")
    vus = []

    def faux(argv, **k):
        vus.append(argv)
        return subprocess.CompletedProcess(argv, 0, stdout="porte-redis-3f2a\n")
    monkeypatch.setattr(m.subprocess, "run", faux)
    assert m.conteneur_redis("porte-redis") == "porte-redis-3f2a"
    assert "name=^/?porte-redis-" in vus[0]


FAUX_DOCKER = r"""#!/bin/bash
# état : un fichier par conteneur du compose en marche
echo "$*" >> "$FAUX/appels"
case "$1" in
  ps) case "$*" in
        *passage-*) [ -f "$FAUX/ancien" ] && echo abc123 ;;
      esac ;;
  stop) rm -f "$FAUX/ancien" ;;
  start) touch "$FAUX/ancien" ;;
esac
exit 0
"""


# plan : 1 (à soumettre) tant que le job n'est pas soumis, 0 ensuite.
FAUX_NOMAD = r"""#!/bin/bash
echo "nomad $*" >> "$FAUX/appels"
case "$2" in
  status) echo statut ;;
  plan) grep -q '^job "porte-litellm"' || exit 255; [ -f "$FAUX/soumis" ] ;;
  run) cat > "$FAUX/job"
       if grep -q '^job "essai-porte-litellm"' "$FAUX/job"; then
         echo "ESSAI ancien=$([ -f "$FAUX/ancien" ] && echo sert)" >> "$FAUX/appels"; cp "$FAUX/job" "$FAUX/essai"
       else touch "$FAUX/soumis"; fi ;;
esac
"""


class Monde:
    """Faux serveur Nomad et fausse porte (même port, comme deux serveurs derrière un chemin)."""

    def __init__(self, faux, marche, essai=True):
        self.faux, self.marche, self.var, self.ecrits = faux, marche, None, []
        self.essai, self.var_essai = essai, None
        monde = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def rendre(self, code, corps=None):
                d = json.dumps(corps if corps is not None else {}).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(d)))
                self.end_headers()
                self.wfile.write(d)

            def do_GET(self):
                # Copie d'essai : chemin /essai (ses propres ports en vrai).
                if self.path.startswith("/v1/job/essai-"):
                    return self.rendre(200, [{"ID": "e1", "DesiredStatus": "run", "ClientStatus": "running"}])
                if self.path == "/essai/health/liveliness":
                    return self.rendre(200 if monde.var_essai else 503)
                if self.path == "/essai/cache/ping":
                    return self.rendre(200, {"status": "healthy" if monde.essai else "unhealthy"})
                if self.path.startswith("/v1/var/"):
                    return self.rendre(200, {"Items": monde.var}) if monde.var else self.rendre(404)
                if self.path.endswith("/allocations"):
                    sert = monde.var is not None and monde.marche
                    etats = {"porte-litellm": {"State": "running", "StartedAt": "2999-01-01T00:00:00Z"}} if sert else None
                    return self.rendre(200, [{"ID": "a1", "DesiredStatus": "run", "TaskStates": etats,
                                              "ClientStatus": "running" if sert else "pending"}])
                if self.path.startswith("/health"):
                    ancien = (monde.faux / "ancien").exists()
                    return self.rendre(200 if ancien or (monde.var and monde.marche) else 503)
                return self.rendre(404)

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                assert self.path == "/essai/v1/messages"
                self.rendre(401, {"error": "AnthropicException authentication_error"})

            def do_PUT(self):
                if "/essai-" in self.path:
                    assert (monde.faux / "ancien").exists(), "l'essai tourne à côté de l'ancien compose"
                    monde.var_essai = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["Items"]
                    monde.vue_essai = monde.var_essai
                    return self.rendre(200)
                assert monde.var_essai is None, "copie d'essai retirée avant la bascule"
                assert not (monde.faux / "ancien").exists(), "variable posée pendant que l'ancien compose tient les ports"
                monde.var = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["Items"]
                monde.ecrits.append("PUT " + self.path)
                self.rendre(200)

            def do_DELETE(self):
                monde.ecrits.append("DELETE " + self.path)
                if self.path.startswith("/v1/var/") and "/essai-" in self.path:
                    monde.var_essai = None
                    return self.rendre(200)
                if self.path.startswith("/v1/var/"):
                    monde.var = None
                self.rendre(200)

        self.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.srv.server_port


def jouer(tmp_path, monde, config="a", memoire=1):
    env = tmp_path / "cles"
    env.mkdir(exist_ok=True)
    (env / "redis").write_text("REDIS_PASSWORD=mdp\n")
    (env / "cle").write_text("LITELLM_MASTER_KEY=sk-essai\n")
    (env / "langfuse").write_text("LANGFUSE_PUBLIC_KEY=pk\nLANGFUSE_SECRET_KEY=sk\n")
    v = dict(yaml.safe_load(_lire(os.path.join(ROLE, "defaults/main.yml"))))
    v.update(passage_litellm_env_redis=str(env / "redis"), passage_litellm_env_cle=str(env / "cle"),
             passage_litellm_env_langfuse=str(env / "langfuse"), passage_litellm_nomad=monde.url, passage_litellm_url=monde.url,
             passage_litellm_essai_url=monde.url + "/essai", passage_litellm_entete_cle="Bearer sk-essai",
             passage_litellm_essai_memoire=memoire,
             passage_litellm_job_fichier=JOB, passage_litellm_bascule_ratee=str(tmp_path / "ratee"),
             passage_litellm_diagnostic=str(tmp_path / "cause.txt"), passage_litellm_delai=0, passage_litellm_cache_ttl=config)
    bloc = {"block": [{"ansible.builtin.import_tasks": os.path.join(ROLE, "tasks/bascule.yml")}],
            "rescue": [{"ansible.builtin.set_fact": {"passage_litellm_echec": "{{ ansible_failed_result.msg | default('?') }}"}},
                       {"ansible.builtin.include_tasks": os.path.join(ROLE, "tasks/retour.yml")}]}
    fin = {"ansible.builtin.copy": {"dest": str(tmp_path / "fin.json"),
                                    "content": "{{ {'echec': passage_litellm_echec | default(''), 'pret': passage_litellm_pret | default('')} | to_json }}"}}
    pb = tmp_path / "pb.yml"
    pb.write_text(yaml.safe_dump([{"hosts": "localhost", "gather_facts": False, "vars": v, "tasks": [bloc, fin]}]))
    (tmp_path / "templates").mkdir(exist_ok=True)
    shutil.copy(os.path.join(ROLE, "templates/config.yaml.j2"), tmp_path / "templates")
    e = dict(os.environ, PATH="%s:%s" % (tmp_path / "bin", os.environ["PATH"]), FAUX=str(monde.faux))
    r = subprocess.run(["ansible-playbook", "-i", "localhost,", "-c", "local", str(pb)], capture_output=True, text=True, env=e)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-500:]
    assert "sk-essai" not in r.stdout and "mdp" not in r.stdout, "clé affichée"
    return json.loads((tmp_path / "fin.json").read_text())


@pytest.fixture
def machine(tmp_path):
    if not shutil.which("ansible-playbook"):
        pytest.skip("ansible-playbook absent")
    (tmp_path / "bin").mkdir()
    for nom, texte in (("docker", FAUX_DOCKER), ("nomad", FAUX_NOMAD)):
        (tmp_path / "bin" / nom).write_text(texte)
        (tmp_path / "bin" / nom).chmod(0o755)
    faux = tmp_path / "faux"
    faux.mkdir()
    (faux / "ancien").touch()
    return faux


def test_bascule_ancien_arrete_puis_nomad_sert(tmp_path, machine):
    monde = Monde(machine, marche=True)
    assert jouer(tmp_path, monde)["echec"] == ""
    assert not (machine / "ancien").exists(), "l'ancien compose est arrêté"
    assert monde.var["LITELLM_MASTER_KEY"] == "sk-essai" and monde.var["REDIS_PASSWORD"] == "mdp"
    assert "canari-cache" in monde.var["config_yaml"]
    appels = (machine / "appels").read_text()
    assert -1 < appels.index("ESSAI") < appels.rindex("nomad job run") < appels.index("stop "), "job soumis avant l'arrêt de l'ancien compose"
    assert "ESSAI ancien=sert" in appels, "la copie est lancée pendant que l'ancien compose sert"
    essai = (machine / "essai").read_text()
    assert '"--port", "4401"' in essai and "--port 6391" in essai and 'REDIS_PORT    = "6391"' in essai
    assert "4000" not in essai and "6390" not in essai and 'nomad/jobs/porte-litellm"' not in essai
    assert re.findall(r"@sha256:\w+", essai) == re.findall(r"@sha256:\w+", _lire(JOB)), "mêmes images"
    assert monde.vue_essai["LANGFUSE_SECRET_KEY"] == "essai", "la copie n'écrit pas dans les vraies traces"
    assert monde.vue_essai["config_yaml"] == monde.var["config_yaml"]
    assert "DELETE /v1/job/essai-porte-litellm?purge=true" in monde.ecrits
    assert " rm" not in appels and "\nrm" not in appels, "l'ancien conteneur est gardé pour le retour"
    # Deuxième passage : rien n'est reposé, rien n'est arrêté.
    n = len(monde.ecrits)
    assert jouer(tmp_path, monde)["echec"] == "" and len(monde.ecrits) == n
    assert (machine / "appels").read_text().count("nomad job run") == 2, "un essai, une soumission, plus rien au 2e passage"
    # Réglage changé : variable reposée.
    jouer(tmp_path, monde, config="b")
    assert len(monde.ecrits) == n + 1


def test_bascule_ratee_ancien_compose_reprend_et_pas_de_deuxieme_essai(tmp_path, machine):
    monde = Monde(machine, marche=False)
    fin = jouer(tmp_path, monde)
    assert fin["echec"] and fin["pret"] is True, "l'ancienne porte sert, Claude Code garde sa route"
    assert (machine / "ancien").exists() and monde.var is None
    assert "DELETE /v1/job/porte-litellm" in monde.ecrits
    assert "Porte LiteLLM pas prête" in (tmp_path / "cause.txt").read_text()
    arrets = (machine / "appels").read_text().count("stop ")
    fin = jouer(tmp_path, monde)
    assert "déjà ratée" in fin["echec"] and fin["pret"] is True
    assert (machine / "appels").read_text().count("stop ") == arrets, "aucune nouvelle coupure avec les mêmes réglages"
    # Un réglage changé permet un nouvel essai.
    monde.marche = True
    assert jouer(tmp_path, monde, config="b")["echec"] == ""


def test_essai_rate_ou_sans_memoire_ne_coupe_rien(tmp_path, machine):
    monde = Monde(machine, marche=True, essai=False)
    fin = jouer(tmp_path, monde)
    assert "Essai raté" in fin["echec"] and "cache unhealthy" in fin["echec"] and fin["pret"] is True
    appels = (machine / "appels").read_text()
    assert "stop " not in appels and (machine / "ancien").exists() and monde.var is None and monde.var_essai is None
    assert "DELETE /v1/job/essai-porte-litellm?purge=true" in monde.ecrits
    assert "DELETE /v1/job/porte-litellm" not in monde.ecrits
    assert "Essai 2 sur 3" in (tmp_path / "cause.txt").read_text()
    avant = appels.count("nomad job run")
    fin = jouer(tmp_path, monde, memoire=10**9)
    assert "Essai pas lancé" in fin["echec"] and (machine / "appels").read_text().count("nomad job run") == avant
