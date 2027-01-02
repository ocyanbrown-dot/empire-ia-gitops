# 272 Nomad : reprise ailleurs + photo de l'etat (resilience ZERO-PERTE, Ocyan 16/12 01:25 « OK je veux tout »).
# MOITIE PHOTO. Chaque heure, ce job periodique ecrit un instantane COMPLET de l'etat du cluster Nomad
# (nomad operator snapshot save = tout le Raft : jobs, allocs, variables, evaluations) sur le 2 To de la tour,
# dans /mnt/hdd/nomad-photos, PUIS le verifie (nomad operator snapshot inspect), PUIS publie la preuve dans le
# collecteur textfile de node_exporter (/var/lib/prometheus/node-exporter/empire_nomad_photo.prom) : age de la photo
# la plus recente, octets, nombre, et un drapeau ok (1 seulement si save ET inspect ont reussi et le fichier n'est
# pas vide). Le Prometheus de la tour lit la preuve (machine=tour), objectif Sloth slo/nomad-secours.yaml.
# Teste en direct le 01/01 : save rc=0, inspect OK (700 jobs, 704 allocs, 893 versions, 47 variables), ~4,6 Mo.
#
# ZERO-PERTE STRICT : le snapshot EST une sauvegarde -> JAMAIS supprime ici (regle permanente : les sauvegardes
# restent intactes et recuperables ; copier-verifier, puis seulement retirer, jamais ici). ~19 Mo/h sur 1,6 To libres
# = des annees de marge ; une politique d'amincissement (copier-verifier-retirer) pourra s'ajouter plus tard, additive.
# Ecriture du textfile NON destructrice (temp + rename atomique ; leçon clobber #114). Seul cas de retrait : un fichier
# VIDE laisse par un save rate n'est pas une sauvegarde -> le retirer est sans perte.
#
# Sur la TOUR seulement : le 2 To (/mnt/hdd) est local a la tour ; ce job NE PEUT PAS tourner ailleurs (donc pas
# de ligne « # vps : »). raw_exec en root (patron canari-restart #109 / registre-coherence #48) : ecrire dans /mnt/hdd,
# appeler l'API Nomad et ecrire le dossier textfile root:root. NOMAD_ADDR pointe le serveur local ; aujourd'hui sans
# jeton (ACL non posee) ; si l'ACL arrive, poser ici un jeton « operator:read+write » (pannes : docs/erreurs_connues/nomad.md).
job "nomad-photo" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 60

  periodic {
    crons            = ["11 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  # contrainte : le 2 To des photos (/mnt/hdd) est local a la tour ; la photo s'ecrit la, nulle part ailleurs.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "photo" {
    task "photo" {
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
      # root : ecrire dans /mnt/hdd et dans le dossier textfile de node_exporter (root:root).
      driver = "raw_exec"

      template {
        destination = "local/nomad_photo.py"
        perms       = "0755"
        change_mode = "restart"
        data        = <<EOPY
#!/usr/bin/env python3
# Photo de l'etat Nomad (module 272, moitie photo). stdlib seulement. Prend un instantane complet du Raft, le verifie,
# puis publie la preuve dans le collecteur textfile de node_exporter. ZERO-PERTE : aucune suppression d'une vraie photo.
import os, sys, time, glob, subprocess, tempfile

PROM = sys.argv[1]
DIR = "/mnt/hdd/nomad-photos"
NOMAD = "/usr/bin/nomad"

def sh(*a):
    return subprocess.run(list(a), capture_output=True, text=True)

def rendu(ok, horo, octets, total, nombre, age, rc_save, rc_inspect):
    lignes = []
    def g(nom, aide, typ, v):
        lignes.append("# HELP " + nom + " " + aide)
        lignes.append("# TYPE " + nom + " " + typ)
        lignes.append(nom + " " + str(v))
    g("empire_nomad_photo_ok", "derniere photo prise ET verifiee (save+inspect ok, fichier non vide) : 1 sinon 0", "gauge", ok)
    g("empire_nomad_photo_horodatage", "instant unix de fin du dernier cycle de photo", "gauge", "%.3f" % horo)
    g("empire_nomad_photo_octets", "taille en octets de la derniere photo ecrite", "gauge", octets)
    g("empire_nomad_photo_total_octets", "somme des octets de toutes les photos conservees (zero-perte)", "gauge", total)
    g("empire_nomad_photo_nombre", "nombre de photos conservees dans le dossier", "gauge", nombre)
    g("empire_nomad_photo_age_secondes", "age en secondes de la photo la plus recente (0 si aucune)", "gauge", "%.3f" % age)
    g("empire_nomad_photo_rc_save", "code retour de nomad operator snapshot save", "gauge", rc_save)
    g("empire_nomad_photo_rc_inspect", "code retour de nomad operator snapshot inspect", "gauge", rc_inspect)
    return "\n".join(lignes) + "\n"

def ecrire(texte):
    d = os.path.dirname(PROM)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".empire_nomad_photo.", suffix=".tmp")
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
    os.makedirs(DIR, exist_ok=True)
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    f = os.path.join(DIR, "nomad-" + ts + ".snap")
    r_save = sh(NOMAD, "operator", "snapshot", "save", f)
    rc_save = r_save.returncode
    rc_inspect = 1
    octets = 0
    if os.path.exists(f):
        octets = os.path.getsize(f)
    if rc_save == 0 and octets > 0:
        r_ins = sh(NOMAD, "operator", "snapshot", "inspect", f)
        rc_inspect = r_ins.returncode
    ok = 1 if (rc_save == 0 and rc_inspect == 0 and octets > 0) else 0
    if ok == 0 and os.path.exists(f) and os.path.getsize(f) == 0:
        # un fichier VIDE issu d'un save rate n'est pas une sauvegarde : le retirer est sans perte.
        try:
            os.unlink(f)
        except OSError:
            pass
    snaps = glob.glob(os.path.join(DIR, "nomad-*.snap"))
    nombre = len(snaps)
    total = 0
    mtimes = []
    for s in snaps:
        try:
            st = os.stat(s)
            total += st.st_size
            mtimes.append(st.st_mtime)
        except OSError:
            pass
    age = max(0.0, time.time() - max(mtimes)) if mtimes else 0.0
    sys.stderr.write("nomad-photo: ok=%d rc_save=%d rc_inspect=%d octets=%d nombre=%d\n" % (ok, rc_save, rc_inspect, octets, nombre))
    ecrire(rendu(ok, time.time(), octets, total, nombre, age, rc_save, rc_inspect))

if __name__ == "__main__":
    main()
EOPY
      }

      config {
        command = "/bin/sh"
        args    = ["-c", "mkdir -p /var/lib/prometheus/node-exporter && exec /usr/bin/python3 -I ${NOMAD_TASK_DIR}/nomad_photo.py /var/lib/prometheus/node-exporter/empire_nomad_photo.prom"]
      }

      env {
        NOMAD_ADDR = "http://100.64.0.2:4646"
        HOME       = "/home/godadmin"
      }

      resources {
        cpu    = 200
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
