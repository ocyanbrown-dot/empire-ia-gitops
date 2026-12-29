# MAPE-K fil 3 (issue #872) : détection de dérive de spec Nomad live ≠ dépôt. Le réconciliateur ansible-pull APPLIQUE la
# dérive qu'il sait planifier, mais n'émet aucune métrique et ne voit pas ce qu'il ne peut pas planifier ; roles/derive
# fait le git status d'hôtes, PAS « nomad job plan ». Ce job SIGNALE (GitOps : l'humain/agent tranche le sens, jamais
# « le plus récent gagne »).
#
# Lecture seule : « nomad job plan » (essai à blanc, ne change rien) sur chaque nomad/jobs/*.hcl du clone du contrôleur
# (/home/godadmin/.cache/empire-ia-gitops-tour, tenu à jour par le réconciliateur, = branche valide). Classe chaque job :
#   - dérive : le plan montre un VRAI changement de feuille avant « Scheduler dry-run: » — une ligne avec « => » (valeur
#     modifiée) ou commençant par « + » / « - » (champ ajouté/retiré). Le code de sortie ne suffit PAS (une modif en place
#     rend rc 0 malgré un diff). Les en-têtes « +/- Job / Task Group / Task » SEULS, sans feuille, sont une « modif en place
#     fantôme » de Nomad (certains jobs — gatus, ntfy, graphiti — l'affichent en permanence, rien ne change même en
#     -verbose) : PAS une dérive, sinon NomadSpecDerive crierait au loup sans fin.
#   - absent : le plan ajoute le job entier (« + Job: ») et c'est un batch ni périodique ni paramétré. Il a fini son travail,
#     puis Nomad l'a nettoyé : rien ne tourne, donc rien ne diffère. Compté à part, pas en dérive (honcho-mcp-image, 29/12).
#     Un service, un job system ou un périodique absent reste une dérive.
#   - non évaluable : rc 255 avec « error updating job summary » (bug du dry-run de Nomad 2.1.1 sur les jobs périodiques
#     et paramétrés dont le groupe ≠ nom du job, cf #871) ou « Error during plan » — le job tourne, le plan ne sait pas.
#   - ignoré : backstage et backstage-image dépendent de variables de déploiement (image construite) que ce relevé n'a
#     pas, leur diff serait un faux positif.
#   - erreur : tout autre échec du plan.
# Écrit empire_nomad_derive* dans le dossier textfile de node_exporter (lu par Prometheus). Alertes NomadSpecDerive
# (dérive > 0 pendant 20 min, page) et NomadDeriveReleveMuet (relevé muet > 1 h) dans roles/verite (groupe garde_derive).
#
# Pas un module du registre : un relevé de diagnostic, binaires déjà sur la tour (python3, nomad, git d'Ubuntu/HashiCorp),
# rien à comparer au marché ([R-25] vise les modules). Type batch périodique 15 min (Toronto), jamais deux à la fois,
# priorité basse. Pannes connues : docs/erreurs_connues/nomad.md (raw_exec sans limite CPU dure).

job "derive-nomad" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["*/15 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "derive-nomad" {
    # contrainte : le clone du contrôleur et le serveur Nomad à interroger sont sur la tour ; relevé propre à la tour ([F-25]).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 20
    }

    task "derive" {
      driver = "raw_exec"
      # Pas de « user » : la tâche tourne sous l'utilisateur de l'agent Nomad (root). Il faut root pour écrire le fichier
      # .prom dans le dossier textfile de node_exporter (/var/lib/prometheus/node-exporter, root:root) et pour lire le
      # clone du contrôleur (/home/godadmin/.cache, 0700). Elle ne lit que des specs et n'écrit que ce .prom (écriture
      # atomique par fichier temporaire puis renommage).
      config {
        command = "/usr/bin/python3"
        args    = ["-I", "local/derive.py"]
      }

      template {
        destination = "local/derive.py"
        change_mode = "noop"
        data        = <<EOP
import os, subprocess, glob, re, time, tempfile
REPO = "/home/godadmin/.cache/empire-ia-gitops-tour/nomad/jobs"
ADDR = "http://100.64.0.2:4646"
OUT = "/var/lib/prometheus/node-exporter/empire_nomad_derive.prom"
IGNORER = {"backstage", "backstage-image"}
env = dict(os.environ)
env.pop("NOMAD_TOKEN", None)
env["NOMAD_VAR_fiches_commit"] = "main"
env["NOMAD_VAR_app_commit"] = "main"
# Feuille modifiee : « => » (valeur) ou « + »/« - » en tete de ligne. « +/- Job/Task Group/Task » (en-tete) ne matche
# PAS (apres le « + » vient « / », pas une espace) : une modif en place fantome sans feuille n'est donc pas une derive.
marq = re.compile(r"=>|^\s*[+-] ")
# Job entier ajoute : Nomad ne le connait plus. Normal pour un batch ponctuel fini puis nettoye, pas pour les autres.
ajoute = re.compile(r"^\s*\+ Job: ", re.M)
batch = re.compile(rb'^\s*type\s*=\s*"batch"', re.M)
repete = re.compile(rb"^\s*(periodic|parameterized)\s*\{", re.M)
drift = []
absent = []
ok = nonev = err = ignore = 0
for f in sorted(glob.glob(REPO + "/*.nomad.hcl")):
    nom = os.path.basename(f)[:-len(".nomad.hcl")]
    if nom in IGNORER:
        ignore += 1
        continue
    try:
        spec = open(f, "rb").read()
    except Exception:
        err += 1
        continue
    try:
        p = subprocess.run(["/usr/bin/nomad", "job", "plan", "-address=" + ADDR, "-"],
                           input=spec, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=60, env=env)
        rc = p.returncode
        out = p.stdout.decode("utf-8", "replace")
    except Exception:
        err += 1
        continue
    if rc not in (0, 1):
        if "error updating job summary" in out or "Error during plan" in out:
            nonev += 1
        else:
            err += 1
        continue
    tete = out.split("Scheduler dry-run:")[0]
    if ajoute.search(tete) and batch.search(spec) and not repete.search(spec):
        absent.append(nom)
    elif any(marq.search(l) for l in tete.splitlines()):
        drift.append(nom)
    else:
        ok += 1
L = []
L.append("# HELP empire_nomad_derive Spec Nomad live differe du depot valide pour ce job (1=derive)")
L.append("# TYPE empire_nomad_derive gauge")
for nom in sorted(drift):
    L.append('empire_nomad_derive{job="%s"} 1' % nom)
for nom, h, v in [
    ("empire_nomad_derive_total", "Nombre de jobs Nomad en derive (live != depot)", len(drift)),
    ("empire_nomad_derive_ok", "Jobs Nomad sans derive", ok),
    ("empire_nomad_derive_absent", "Jobs batch ponctuels finis puis nettoyes par Nomad (pas une derive)", len(absent)),
    ("empire_nomad_derive_non_eval", "Jobs non evaluables (bug dry-run Nomad periodique/parametre, cf 871)", nonev),
    ("empire_nomad_derive_erreur", "Jobs dont le plan a echoue pour une autre raison", err),
    ("empire_nomad_derive_ignore", "Jobs exclus (variables de deploiement: backstage, backstage-image)", ignore),
    ("empire_nomad_derive_horodatage", "Heure du dernier releve (epoch secondes)", int(time.time())),
]:
    L.append("# HELP %s %s" % (nom, h))
    L.append("# TYPE %s gauge" % nom)
    L.append("%s %d" % (nom, v))
data = "\n".join(L) + "\n"
d = os.path.dirname(OUT)
fd, tmp = tempfile.mkstemp(dir=d, prefix=".derive.")
try:
    os.write(fd, data.encode("utf-8"))
    os.close(fd)
    os.chmod(tmp, 0o644)
    os.replace(tmp, OUT)
except Exception:
    try:
        os.unlink(tmp)
    except Exception:
        pass
    raise
print("derive: total=%d ok=%d absent=%s non_eval=%d err=%d ignore=%d drift=%s"
      % (len(drift), ok, ",".join(absent), nonev, err, ignore, ",".join(sorted(drift))))
EOP
      }

      resources {
        cpu        = 100
        memory     = 64
        memory_max = 128
      }

      logs {
        max_files     = 1
        max_file_size = 2
      }

      # Route naturelle (FOCUS point 3, issue #635) : chaque tâche reçoit son jeton signé et les variables standard des
      # SDK officiels. Ce relevé ne fait aucun appel de modèle, mais la règle vaut pour toute tâche (test_route_naturelle).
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
    }
  }
}
