# 600 Vigie des orphelins : detecter un service VIVANT mais INUTILE (0 consommateur reel), comme le tunnel autossh
# trouve par hasard (Ocyan 01/01, 2 vigies voulues). Sur chaque machine Linux, toutes les 60 s, ce job system lit
# /proc/net/tcp(6) du noyau et compte, par port de service en ecoute (< 32768), le nombre de connexions TCP ETABLIES
# = ses consommateurs reels, ecrit dans le collecteur textfile de node_exporter. UNE MESURE, PAS UN MUR (patron
# repartiteur-capteur / registre-coherence) : rien n'est tue ni refuse ; un service a 0 connexion est SIGNALE
# (empire_vigie_orphelins_instant, empire_vigie_connexions_etablies{port=...}), jamais arrete. Preuve de metier =
# CANARI autoporte : chaque passage ouvre une connexion TCP connue (listen+connect sur 127.0.0.1) et verifie que
# l'analyseur la compte (empire_vigie_temoin_ok == 1), comme le faux jeton temoin de TruffleHog. python3 de la
# machine (bibliotheque standard seulement), aucun telechargement. Non destructeur : toute erreur laisse le dernier
# bon releve (ecriture atomique .tmp + os.replace).
#
# vps : le VPS porte la plupart des services et les tunnels autossh ; c'est la surtout qu'un orphelin doit se voir.
# raw_exec root (patron repartiteur-capteur) : lire /proc/net de tous les processus et ecrire dans le dossier
# node-exporter root:root 755. Minuscule (50 MHz, 64 Mo).
job "vigie-orphelins" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # contrainte : materiel : /proc/net du noyau Linux + dossier textfile de node_exporter.
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }

  group "vigie" {
    restart {
      attempts = 10
      interval = "30m"
      delay    = "15s"
      mode     = "delay"
    }

    task "vigie" {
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
      driver = "raw_exec"

      template {
        destination = "local/vigie_orphelins.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<EOT
import os, socket, sys, time


def parse_proc_net():
    ports = {}
    for path in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            fh = open(path)
        except OSError:
            continue
        with fh:
            fh.readline()
            for line in fh:
                p = line.split()
                if len(p) < 4:
                    continue
                local = p[1]
                st = p[3]
                i = local.rfind(":")
                if i < 0:
                    continue
                try:
                    lport = int(local[i + 1:], 16)
                except ValueError:
                    continue
                e = ports.get(lport)
                if e is None:
                    e = [False, 0]
                    ports[lport] = e
                if st == "0A":
                    e[0] = True
                elif st == "01":
                    e[1] += 1
    return ports


def canari():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.settimeout(3)
        srv.bind(("127.0.0.1", 0))
        port = srv.getsockname()[1]
        srv.listen(1)
        cli = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        cli.settimeout(3)
        cli.connect(("127.0.0.1", port))
        conn, _ = srv.accept()
        ports = parse_proc_net()
        e = ports.get(port)
        ok = 1 if (e and e[1] >= 1) else 0
        conn.close()
        cli.close()
        return ok, port
    finally:
        srv.close()


def releve(sortie):
    ok, cport = canari()
    ports = parse_proc_net()
    if not ports:
        return False
    ecouteurs = []
    for lport, e in ports.items():
        if e[0] and lport < 32768 and lport != cport:
            ecouteurs.append((lport, e[1]))
    orph = sum(1 for _, n in ecouteurs if n == 0)
    ts = int(time.time())
    L = []
    L.append("# HELP empire_vigie_rc Code du dernier releve (0 = /proc/net lu).")
    L.append("# TYPE empire_vigie_rc gauge")
    L.append("empire_vigie_rc 0")
    L.append("# HELP empire_vigie_dernier_horodatage_secondes Battement du releve (secondes Unix).")
    L.append("# TYPE empire_vigie_dernier_horodatage_secondes gauge")
    L.append("empire_vigie_dernier_horodatage_secondes %d" % ts)
    L.append("# HELP empire_vigie_temoin_ok Canari : 1 si l'analyseur compte une connexion connue (mesure prouvee).")
    L.append("# TYPE empire_vigie_temoin_ok gauge")
    L.append("empire_vigie_temoin_ok %d" % ok)
    L.append("# HELP empire_vigie_ecouteurs Ports de service en ecoute (< 32768).")
    L.append("# TYPE empire_vigie_ecouteurs gauge")
    L.append("empire_vigie_ecouteurs %d" % len(ecouteurs))
    L.append("# HELP empire_vigie_orphelins_instant Ports de service a 0 connexion etablie a cet instant (SIGNALE).")
    L.append("# TYPE empire_vigie_orphelins_instant gauge")
    L.append("empire_vigie_orphelins_instant %d" % orph)
    L.append("# HELP empire_vigie_connexions_etablies Connexions TCP etablies par port de service en ecoute.")
    L.append("# TYPE empire_vigie_connexions_etablies gauge")
    for lport, n in sorted(ecouteurs):
        L.append('empire_vigie_connexions_etablies{port="%d"} %d' % (lport, n))
    contenu = "\n".join(L) + "\n"
    tmp = sortie + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(contenu)
    os.chmod(tmp, 0o644)
    os.replace(tmp, sortie)
    return True


def main(argv):
    sortie = argv[1] if len(argv) > 1 else "/var/lib/prometheus/node-exporter/vigie_orphelins.prom"
    pas = float(os.environ.get("VIGIE_PAS", "60"))
    while True:
        try:
            releve(sortie)
        except Exception:
            pass
        if os.environ.get("VIGIE_UNE_FOIS"):
            return 0
        time.sleep(pas)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
EOT
      }

      config {
        command = "/bin/sh"
        args    = ["-c", "mkdir -p /var/lib/prometheus/node-exporter && exec /usr/bin/python3 -I ${NOMAD_TASK_DIR}/vigie_orphelins.py /var/lib/prometheus/node-exporter/vigie_orphelins.prom"]
      }

      env {
        HOME = "/home/godadmin"
      }

      resources {
        cpu    = 50
        memory = 64
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
