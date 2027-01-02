# 272 Nomad : reprise ailleurs + photo de l'etat (resilience ZERO-PERTE). MOITIE REPRISE, la sonde.
# Job system epingle sur la tour (patron canari-restart #109). Toutes les 30 min il INJECTE une vraie panne CONTENUE :
# il arrete l'unique allocation en service du job canari-reprise (nomad alloc stop -detach : ne touche qu'a CETTE
# allocation, aucun autre travail n'est affecte, aucun noeud n'est draine) puis mesure que le chef de Nomad en replace
# une NEUVE, en service, en moins de 5 min (300 s) -> VRAIE reprise Nomad (reschedule/placement), distincte de la
# reprise systemd en place du module 109. Il note aussi « ailleurs » (la neuve est-elle sur un autre noeud) : vrai
# souvent (le placement repartit), mais non impose par le SLI car une reprise sur le meme noeud reste une vraie reprise
# (la garantie zero-perte = le travail survit a la perte de son allocation). Le drain strict d'un noeud entier reste
# un test hebdomadaire a la main d'Ocyan (vider un noeud partage affecte d'autres travaux = hors autonomie).
#
# Resultat dans le collecteur textfile de node_exporter (/var/lib/prometheus/node-exporter/empire_nomad_reprise.prom),
# lu par le Prometheus de la tour (machine=tour), objectif Sloth slo/nomad-secours.yaml. Ecriture NON destructrice
# (temp + rename atomique ; leçon clobber #114) ; mesure reelle, aucune liveness deguisee.
#
# raw_exec en root (comme canari-restart) : appeler l'API Nomad (lecture) et la CLI nomad (alloc stop), ecrire le
# dossier textfile root:root. NOMAD_ADDR pointe le serveur local ; aujourd'hui sans jeton (ACL non posee) ; si l'ACL
# arrive, poser ici un jeton « namespace:submit-job+alloc-lifecycle » (pannes : docs/erreurs_connues/nomad.md).
job "nomad-reprise-sonde" {
  datacenters = ["empire"]
  type        = "system"
  priority    = 70

  # contrainte : dossier textfile de node_exporter + CLI nomad (Linux).
  constraint {
    attribute = "${attr.kernel.name}"
    value     = "linux"
  }
  # contrainte : sonde privilegiee epinglee sur le controleur stable (tour) ; textfile lu avec machine=tour.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "sonde" {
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
      driver = "raw_exec"

      template {
        destination = "local/nomad_reprise_sonde.py"
        perms       = "0755"
        change_mode = "restart"
        data        = <<EOPY
#!/usr/bin/env python3
# Sonde de reprise Nomad (module 272, moitie reprise). stdlib seulement. Arrete l'allocation de canari-reprise et
# mesure que Nomad en replace une neuve en service en moins de 5 min. Ecriture textfile atomique, non destructrice.
import os, sys, time, json, subprocess, tempfile, urllib.request

PROM = sys.argv[1]
ADDR = os.environ.get("NOMAD_ADDR", "http://100.64.0.2:4646").rstrip("/")
NOMAD = "/usr/bin/nomad"
JOB = "canari-reprise"
INTERVAL = 1800
DELAI = 300
PAS = 2.0

def api(path):
    with urllib.request.urlopen(ADDR + path, timeout=15) as r:
        return json.load(r)

def allocs():
    try:
        return api("/v1/job/" + JOB + "/allocations")
    except Exception as e:
        sys.stderr.write("reprise: lecture allocs: " + repr(e) + "\n")
        return []

def running(al):
    return [a for a in al if a.get("ClientStatus") == "running"]

def un_test():
    al = allocs()
    present = 1 if al else 0
    run0 = running(al)
    if not run0:
        return {"ok": 0, "lat": -1.0, "ailleurs": 0, "vivante": 0, "present": present}
    run0.sort(key=lambda a: a.get("CreateTime", 0), reverse=True)
    old = run0[0]
    old_id = old.get("ID")
    old_node = old.get("NodeID")
    old_ct = old.get("CreateTime", 0)
    subprocess.run([NOMAD, "alloc", "stop", "-detach", old_id], capture_output=True, text=True)
    t0 = time.time()
    ok = 0
    lat = -1.0
    ailleurs = 0
    while time.time() - t0 <= DELAI:
        time.sleep(PAS)
        for a in running(allocs()):
            if a.get("ID") != old_id and a.get("CreateTime", 0) > old_ct:
                ok = 1
                lat = round(time.time() - t0, 3)
                ailleurs = 1 if a.get("NodeID") != old_node else 0
                break
        if ok:
            break
    vivante = 1 if running(allocs()) else 0
    return {"ok": ok, "lat": lat, "ailleurs": ailleurs, "vivante": vivante, "present": 1}

def rendu(m, horo, injecte, repris):
    lignes = []
    def g(nom, aide, typ, v):
        lignes.append("# HELP " + nom + " " + aide)
        lignes.append("# TYPE " + nom + " " + typ)
        lignes.append(nom + " " + str(v))
    g("empire_nomad_reprise_ok", "derniere allocation arretee a ete remplacee en service en moins de 5 min (1) ou non (0)", "gauge", m["ok"])
    g("empire_nomad_reprise_horodatage", "instant unix de fin du dernier test de reprise", "gauge", "%.3f" % horo)
    g("empire_nomad_reprise_latence_secondes", "latence de reprise du dernier test en s (-1 si echec)", "gauge", m["lat"])
    g("empire_nomad_reprise_ailleurs", "la neuve allocation est sur un AUTRE noeud que l ancienne (1) ou le meme (0)", "gauge", m["ailleurs"])
    g("empire_nomad_reprise_vivante", "le job canari-reprise a une allocation en service a la fin du test (1) ou non (0)", "gauge", m["vivante"])
    g("empire_nomad_reprise_present", "le job canari-reprise existe et a des allocations (1) ou non (0)", "gauge", m["present"])
    g("empire_nomad_reprise_injecte_total", "pannes injectees (alloc stop) depuis le demarrage du job", "counter", injecte)
    g("empire_nomad_reprise_repris_total", "reprises reussies en moins de 5 min depuis le demarrage du job", "counter", repris)
    return "\n".join(lignes) + "\n"

def ecrire(texte):
    d = os.path.dirname(PROM)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".empire_nomad_reprise.", suffix=".tmp")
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
    injecte = 0
    repris = 0
    while True:
        try:
            m = un_test()
            if m["present"]:
                injecte += 1
                if m["ok"]:
                    repris += 1
            ecrire(rendu(m, time.time(), injecte, repris))
        except Exception as e:
            sys.stderr.write("nomad-reprise-sonde: " + repr(e) + "\n")
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
EOPY
      }

      config {
        command = "/bin/sh"
        args    = ["-c", "mkdir -p /var/lib/prometheus/node-exporter && exec /usr/bin/python3 -I ${NOMAD_TASK_DIR}/nomad_reprise_sonde.py /var/lib/prometheus/node-exporter/empire_nomad_reprise.prom"]
      }

      env {
        NOMAD_ADDR = "http://100.64.0.2:4646"
        HOME       = "/home/godadmin"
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
