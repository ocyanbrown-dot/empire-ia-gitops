# Canari self-healing (fiche 109 de docs/SLO_MODULES.json : systemd Restart=on-failure). Prouve la VRAIE reprise après
# panne d'une unité : un job system (épinglé sur la tour) tient une unité factice canari-restart.service
# (Restart=on-failure, posée dans /run/systemd/system, tmpfs), lui injecte une panne toutes les 30 min
# (systemctl kill -s SIGKILL) et vérifie que systemd la relance seul : NRestarts +1 ET ActiveState=active en moins de
# 60 s. Résultat dans le collecteur textfile de node_exporter (/var/lib/prometheus/node-exporter/empire_restart.prom),
# lu par le Prometheus de la tour, objectif Sloth slo/restart.yaml. Écriture NON destructrice (temp + rename atomique,
# jamais réécrite sans une mesure terminée : leçon clobber #114) ; mesure réelle, aucune liveness déguisée.
#
# raw_exec sans user= : s'exécute en root (comme repartiteur-capteur dont le .prom est root:root), partage les
# namespaces de l'hôte (pas d'isolation raw_exec) donc atteint le bus système de systemd (/run/dbus/system_bus_socket,
# vérifié présent) et écrit dans le dossier textfile root:root. Épinglé sur la tour : opération root au niveau hôte sur
# le contrôleur stable ; le VPS suivra en relâchant la contrainte. Empreinte négligeable (sleep + un kill toutes les 30 min).

job "canari-restart" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # contrainte : systemd + dossier textfile de node_exporter (Linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }
  # Opération root au niveau hôte (poser/tuer une unité systemd + écrire le textfile de node_exporter) ; on n'écarte PAS
  # un petit nœud par son nom (leçon #736) : ici on ÉPINGLE une sonde privilégiée ; pour l'étendre, relâcher vers
  # ${attr.memory.totalbytes} >= 6000000000 (écarte les portables batterie 2,6-3,5 Go).
  # contrainte : job system épinglé sur le contrôleur stable (tour) — sonde d'hôte root + textfile lu avec machine=tour.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "canari" {
    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "sonde" {
      identity {
        name        = "passerelle"
        aud         = ["empire-passerelle"]
        env         = true
        file        = true
        ttl         = "720h"
        change_mode = "restart"
      }

      template {
        destination = "secrets/passerelle.env"
        env         = true
        change_mode = "restart"
        data        = <<-EOT
        OPENAI_API_KEY={{ env "NOMAD_TOKEN_passerelle" }}
        ANTHROPIC_AUTH_TOKEN={{ env "NOMAD_TOKEN_passerelle" }}
        {{- if nomadVarExists "nomad/jobs" }}{{ with nomadVar "nomad/jobs" }}
        OPENAI_BASE_URL={{ .openai_base_url }}
        ANTHROPIC_BASE_URL={{ .anthropic_base_url }}
        {{- end }}{{ end }}
        EOT
      }
      # root : poser/kill une unité systemd système et écrire dans le dossier textfile de node_exporter.
      driver = "raw_exec"

      template {
        destination = "local/canari_restart.py"
        perms       = "0755"
        change_mode = "restart"
        data        = <<EOPY
#!/usr/bin/env python3
# Canari self-healing (module 109). stdlib seulement. Prouve que systemd relance seul une unite tuee (Restart=on-failure).
import os, sys, time, subprocess, tempfile

PROM = sys.argv[1]
UNIT = "canari-restart.service"
UNIT_PATH = "/run/systemd/system/" + UNIT
INTERVAL = 1800
DELAI = 60
PAS = 0.5

UNIT_FILE = (
    "[Unit]\n"
    "Description=Canari self-healing module 109 (unite factice Restart=on-failure)\n"
    "StartLimitIntervalSec=0\n"
    "[Service]\n"
    "Type=simple\n"
    "ExecStart=/bin/sleep infinity\n"
    "Restart=on-failure\n"
    "RestartSec=1\n"
)

def sh(*a):
    return subprocess.run(list(a), capture_output=True, text=True)

def val(prop):
    return sh("systemctl", "show", UNIT, "-p", prop, "--value").stdout.strip()

def as_int(s):
    try:
        return int(s)
    except (TypeError, ValueError):
        return 0

def assurer_unite():
    besoin = True
    try:
        with open(UNIT_PATH) as f:
            besoin = f.read() != UNIT_FILE
    except OSError:
        besoin = True
    if besoin:
        with open(UNIT_PATH, "w") as f:
            f.write(UNIT_FILE)
        sh("systemctl", "daemon-reload")
    if val("ActiveState") != "active":
        sh("systemctl", "reset-failed", UNIT)
        sh("systemctl", "start", UNIT)
        time.sleep(1)

def un_test():
    assurer_unite()
    pose = 1 if val("Restart") == "on-failure" else 0
    actif0 = 1 if val("ActiveState") == "active" else 0
    if not (pose and actif0):
        return {"pose": pose, "actif": 0, "ok": 0, "lat": -1.0, "nr": as_int(val("NRestarts"))}
    n0 = as_int(val("NRestarts"))
    pid0 = val("MainPID")
    sh("systemctl", "kill", "-s", "SIGKILL", UNIT)
    t0 = time.time()
    ok = 0
    lat = -1.0
    while time.time() - t0 <= DELAI:
        time.sleep(PAS)
        if val("ActiveState") == "active" and as_int(val("NRestarts")) >= n0 + 1:
            pid1 = val("MainPID")
            if pid1 not in ("0", "", pid0):
                ok = 1
                lat = round(time.time() - t0, 3)
                break
    actif1 = 1 if val("ActiveState") == "active" else 0
    return {"pose": pose, "actif": actif1, "ok": ok, "lat": lat, "nr": as_int(val("NRestarts"))}

def rendu(m, horo, tue, repris):
    lignes = []
    def g(nom, aide, typ, v):
        lignes.append("# HELP " + nom + " " + aide)
        lignes.append("# TYPE " + nom + " " + typ)
        lignes.append(nom + " " + str(v))
    g("empire_restart_canari_pose", "unite factice posee avec Restart=on-failure (1) ou non (0)", "gauge", m["pose"])
    g("empire_restart_canari_actif", "unite factice active en fin de cycle (1) ou non (0)", "gauge", m["actif"])
    g("empire_restart_canari_ok", "derniere unite tuee reprise seule en moins de 60 s (1) ou non (0)", "gauge", m["ok"])
    g("empire_restart_canari_latence_secondes", "latence de reprise du dernier test en s (-1 si echec)", "gauge", m["lat"])
    g("empire_restart_canari_nrestarts", "NRestarts systemd de l unite factice", "gauge", m["nr"])
    g("empire_restart_canari_horodatage", "instant unix du dernier test termine", "gauge", "%.3f" % horo)
    g("empire_restart_canari_tue_total", "pannes injectees (kill -9) depuis le demarrage du job", "counter", tue)
    g("empire_restart_canari_repris_total", "reprises reussies en moins de 60 s depuis le demarrage du job", "counter", repris)
    return "\n".join(lignes) + "\n"

def ecrire(texte):
    d = os.path.dirname(PROM)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".empire_restart.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(texte)
        os.chmod(tmp, 0o644)
        os.replace(tmp, PROM)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def main():
    tue = 0
    repris = 0
    while True:
        try:
            m = un_test()
            tue += 1
            if m["ok"]:
                repris += 1
            ecrire(rendu(m, time.time(), tue, repris))
        except Exception as e:
            sys.stderr.write("canari-restart: " + repr(e) + "\n")
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
EOPY
      }

      config {
        command = "/bin/sh"
        args    = ["-c", "mkdir -p /var/lib/prometheus/node-exporter && exec /usr/bin/python3 -I ${NOMAD_TASK_DIR}/canari_restart.py /var/lib/prometheus/node-exporter/empire_restart.prom"]
      }

      resources {
        cpu    = 50
        memory = 48
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
