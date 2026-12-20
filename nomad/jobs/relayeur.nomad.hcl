# Relayeur des sessions de la tour (issue #670 ; Ocyan 20/12 2:51 AM ET « il faut que tu sois capable de relancer à
# chaque fois »). Une session Claude Code de la tour qui arrive à son relais écrit ~/travail/relais/MODULE.md (lien
# ~/relais) puis s'arrête. Toutes les 10 min, la nuit (18 h à 7 h, heure de Toronto), ce job relance une session sans
# écran depuis la note la plus ancienne qui attend : commande officielle « claude -p » en mode non interactif
# (code.claude.com/docs/en/headless), --permission-mode auto, jamais --bare (les hooks du répartiteur, la mémoire et les
# skills restent chargés). La session relancée relaie à son tour à 50 000 jetons (consigne ajoutée à la note).
#
# Arrêts, tous ici :
# 1. la note dit « Statut : TERMINÉ » : module laissé, un seul avis ;
# 2. aucun nouveau commit (branches locales et distantes du dépôt GitOps) depuis le relais précédent du même module :
#    module bloqué jusqu'à la nuit suivante ;
# 3. erreur ou limite d'usage (code de sortie, is_error ou texte de limite dans la sortie JSON) : plus rien cette nuit ;
# 4. au plus 6 relais par nuit ;
# 5. arrêt à 7 h, heure de Toronto : hors de la fenêtre rien ne part, et une session en cours est coupée à 7 h ;
# 6. une seule instance : prohibit_overlap du job périodique (la session tourne dans la tâche, donc aucun passage
#    suivant tant qu'elle travaille).
# Chaque relais et chaque arrêt part sur ntfy par Alertmanager (API v2 /api/v2/alerts, 127.0.0.1:9093 de la tour) :
# route vers ntfy déjà en place, sans accès ntfy dans ce job. État de la nuit dans la variable Nomad
# nomad/jobs/relayeur/etat (identité de charge par défaut, API des tâches), lue par la sonde Gatus « relayeur ».
#
# Pannes connues : docs/erreurs_connues/claude_rc.md (gid 0 sous exec, ANTHROPIC_BASE_URL et ANTHROPIC_AUTH_TOKEN qui
# prennent le pas sur la connexion claude.ai).

job "relayeur" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  periodic {
    crons            = ["*/10 0-6,18-23 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  # contrainte : fichiers de la tour : connexion claude.ai de godadmin (~/.claude), notes de relais et dépôt GitOps des sessions de la tour.
  constraint {
    attribute = "${node.unique.name}"
    value     = "tour"
  }

  group "relais" {
    # Placement seulement : journaux d'une tâche et marge.
    ephemeral_disk {
      size = 300
    }

    restart {
      attempts = 0
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    volume "godadmin" {
      type      = "host"
      source    = "godadmin"
      read_only = false
    }

    volume "opt" {
      type      = "host"
      source    = "opt"
      read_only = false
    }

    task "relayeur" {
      driver       = "exec"
      user         = "godadmin"
      kill_signal  = "SIGINT"
      kill_timeout = "30s"

      volume_mount {
        volume      = "godadmin"
        destination = "/home/godadmin"
      }

      volume_mount {
        volume      = "opt"
        destination = "/opt"
      }

      identity {
        env = true
      }

      env {
        HOME                     = "/home/godadmin"
        PATH                     = "/opt/empire-ansible/bin:/home/godadmin/.local/bin:/usr/local/bin:/usr/bin:/bin"
        ANSIBLE_COLLECTIONS_PATH = "/opt/empire-ansible/collections"
        DISABLE_AUTOUPDATER      = "1"
      }

      template {
        destination = "local/lancer.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/bash
        # exec lance la tâche en uid godadmin mais gid 0 (claude_rc.md) : la session repart en godadmin:godadmin.
        set -eu
        if [ "$(id -g)" != "$(id -u)" ] || id -G | tr ' ' '\n' | grep -qx 0; then
          mapfile -d '' VARS < <(env -0)
          exec sudo -n -H -u godadmin -g godadmin -- /usr/bin/env "$${VARS[@]}" "$0" "$@"
        fi
        export NOMAD_ADDR="unix://$NOMAD_SECRETS_DIR/api.sock"
        exec python3 "$NOMAD_TASK_DIR/relayeur.py"
        EOT
      }

      template {
        destination = "local/relayeur.py"
        change_mode = "noop"
        data        = <<-EOT
        import copy, datetime, glob, hashlib, json, os, re, shutil, subprocess, tempfile, urllib.request
        from zoneinfo import ZoneInfo

        TZ = ZoneInfo("America/Toronto")
        DEBUT, FIN = 18, 7          # fenêtre de la nuit, heure de Toronto
        MAX_NUIT = 6                # relais au plus par nuit
        CALME = 600                 # note inchangée depuis 10 min : la session s'est arrêtée
        FRAICHE = 12 * 3600         # une note plus vieille n'est pas un arrêt de cette nuit
        VAR = "nomad/jobs/relayeur/etat"
        ALERTMANAGER = "http://127.0.0.1:9093/api/v2/alerts"
        TERMINE = re.compile(r"^\s*statut\s*:\s*termin", re.I | re.M)
        LIMITE = re.compile(r"usage limit|limit reached|rate limit|quota|limite d.usage", re.I)
        CONSIGNE = (
            "\n\n---\nTu es une session relancée sans écran par le relayeur (job Nomad relayeur) depuis la note %s. "
            "Reprends le travail là où cette note s'arrête. Quand ton contexte atteint 50 000 jetons, ou avant de "
            "t'arrêter sans avoir fini, réécris cette note (30 lignes au plus : où tu en es, la prochaine étape, "
            "« Statut : EN COURS ») puis arrête-toi. Si le module est terminé (EN SERVICE ou PROBATION EN SERVICE lu "
            "dans Prometheus), écris « Statut : TERMINÉ » en première ligne de la note puis arrête-toi.\n")


        def heure(t):
            return datetime.datetime.fromtimestamp(t, TZ)


        def nuit_de(t):
            d = heure(t)
            if d.hour < FIN:
                d -= datetime.timedelta(days=1)
            return d.strftime("%Y-%m-%d")


        def dans_la_fenetre(t):
            h = heure(t).hour
            return h >= DEBUT or h < FIN


        def secondes_avant_fin(t):
            d = heure(t)
            fin = d.replace(hour=FIN, minute=0, second=0, microsecond=0)
            if d.hour >= FIN:
                fin += datetime.timedelta(days=1)
            return max(int((fin - d).total_seconds()), 0)


        def decider(etat, notes, maintenant, signature):
            """Décision pure. notes : (module, chemin, mtime, texte). Rend (action, module, raison, etat)."""
            e = copy.deepcopy(etat or {})
            e.setdefault("modules", {})
            nuit = nuit_de(maintenant)
            if e.get("nuit") != nuit:
                e.update(nuit=nuit, compte=0, arret="")
                for m in e["modules"].values():
                    m.pop("bloque", None)
            if not dans_la_fenetre(maintenant):
                return "rien", None, "hors de la fenêtre (18 h à 7 h, Toronto)", e
            if e.get("arret"):
                return "rien", None, "arrêté pour la nuit : " + e["arret"], e
            if int(e.get("compte", 0)) >= MAX_NUIT:
                e["arret"] = "%d relais cette nuit" % MAX_NUIT
                return "arret", None, e["arret"], e
            for module, chemin, mtime, texte in sorted(notes, key=lambda n: n[2]):
                m = e["modules"].setdefault(module, {})
                if m.get("bloque") or mtime <= m.get("mtime", 0):
                    continue
                if maintenant - mtime < CALME or maintenant - mtime > FRAICHE:
                    continue
                if TERMINE.search(texte):
                    m["mtime"] = mtime
                    return "arret", module, "module terminé", e
                if m.get("signature") == signature:
                    m["mtime"], m["bloque"] = mtime, "aucun nouveau commit depuis le relais précédent"
                    return "arret", module, m["bloque"], e
                m["mtime"], m["signature"] = mtime, signature
                e["compte"] = int(e.get("compte", 0)) + 1
                return "relancer", module, chemin, e
            return "rien", None, "aucune note qui attend", e


        def juger(code, sortie):
            """Rend la raison d'arrêt de la nuit après une session, ou "" si elle s'est bien finie."""
            try:
                d = json.loads(sortie)
            except ValueError:
                d = {}
            texte = str(d.get("result", "")) + ("" if d else sortie[-2000:])
            if LIMITE.search(texte):
                return "limite d'usage atteinte"
            if code != 0 or d.get("is_error") or not d:
                return "erreur de la session (code %s)" % code
            return ""


        def notes_sur_disque():
            vus, out = set(), []
            for dossier in ("~/travail/relais", "~/relais"):
                d = os.path.realpath(os.path.expanduser(dossier))
                for f in sorted(glob.glob(os.path.join(d, "*.md"))):
                    f = os.path.realpath(f)
                    if f in vus:
                        continue
                    vus.add(f)
                    out.append((os.path.basename(f)[:-3], f, os.path.getmtime(f), open(f, encoding="utf-8", errors="replace").read()))
            return out


        def signature_commits():
            r = subprocess.run(["git", "-C", os.path.expanduser("~/empire-ia-gitops"), "for-each-ref",
                                "--format=%(refname) %(objectname)", "refs/heads", "refs/remotes"],
                               capture_output=True, text=True)
            return hashlib.sha256(r.stdout.encode()).hexdigest()


        def lire_etat():
            r = subprocess.run(["nomad", "var", "get", "-out", "json", VAR], capture_output=True, text=True)
            if r.returncode != 0:
                return {}
            items = json.loads(r.stdout).get("Items", {})
            e = dict(items)
            e["modules"] = json.loads(items.get("modules", "") or "{}")
            if e.get("arret") == "-":
                e["arret"] = ""
            return e


        def poser_etat(e, ok, derniere):
            with tempfile.NamedTemporaryFile("w", delete=False, suffix=".json") as f:
                json.dump(e.get("modules", {}), f)
            subprocess.run(["nomad", "var", "put", "-force", VAR, "ok=%s" % ("true" if ok else "false"),
                            "nuit=%s" % e.get("nuit", ""), "compte=%s" % e.get("compte", 0),
                            "arret=%s" % (e.get("arret") or "-"), "derniere=%s" % derniere,
                            "horodatage=%s" % heure(datetime.datetime.now().timestamp()).isoformat(),
                            "modules=@%s" % f.name], check=True, capture_output=True)
            os.unlink(f.name)


        def alerter(titre, texte, module):
            maintenant = datetime.datetime.now(datetime.timezone.utc)
            etiquettes = dict(alertname="RelaisSession", severity="info", verificateur="relayeur", module=module or "relayeur")
            notes = dict(summary=titre, description=texte)
            alerte = dict(labels=etiquettes, annotations=notes, startsAt=maintenant.isoformat(),
                          endsAt=(maintenant + datetime.timedelta(minutes=5)).isoformat())
            rq = urllib.request.Request(ALERTMANAGER, data=json.dumps([alerte]).encode(), method="POST",
                                        headers={"Content-Type": "application/json"})
            try:
                urllib.request.urlopen(rq, timeout=15).read()
            except OSError as err:
                print("alerte non envoyée :", err)


        def relancer(module, chemin, maintenant):
            claude = shutil.which("claude")
            if not claude:
                return "binaire claude absent de la tour"
            invite = open(chemin, encoding="utf-8").read() + CONSIGNE % chemin
            env = dict(os.environ)
            # La connexion claude.ai de la tour, comme une session de la tour : ces deux variables la remplaceraient.
            env.pop("ANTHROPIC_BASE_URL", None)
            env.pop("ANTHROPIC_AUTH_TOKEN", None)
            dossier = os.path.realpath(os.path.expanduser("~/sessions"))
            os.makedirs(dossier, exist_ok=True)
            try:
                r = subprocess.run([claude, "-p", invite, "--permission-mode", "auto", "--output-format", "json"],
                                   cwd=dossier, env=env, capture_output=True, text=True,
                                   timeout=secondes_avant_fin(maintenant))
            except subprocess.TimeoutExpired:
                return "7 h atteint, session coupée"
            print(r.stdout[-4000:], r.stderr[-2000:])
            return juger(r.returncode, r.stdout)


        def principal():
            maintenant = datetime.datetime.now().timestamp()
            action, module, raison, e = decider(lire_etat(), notes_sur_disque(), maintenant, signature_commits())
            print(action, module, raison)
            ok = True
            if action == "arret":
                alerter("Relayeur : arrêt (%s)" % (module or "nuit"), raison, module)
                derniere = "arret %s : %s" % (module or "nuit", raison)
            elif action == "relancer":
                alerter("Relayeur : relais %d/%d (%s)" % (e["compte"], MAX_NUIT, module), "Session relancée depuis " + raison, module)
                poser_etat(e, True, "relais %s en cours" % module)
                fin = relancer(module, raison, maintenant)
                if fin:
                    e["arret"], ok = fin, False
                    alerter("Relayeur : arrêt (%s)" % module, fin, module)
                derniere = "relais %s : %s" % (module, fin or "session finie")
            else:
                derniere = raison
            poser_etat(e, ok, derniere)


        if __name__ == "__main__":
            principal()
        EOT
      }

      config {
        command = "local/lancer.sh"
      }

      # Limites dures du pilote exec : un cœur à elle (cpuset) et 1,5 Gio (memory.max). Les commandes de la session
      # partent par Nomad (hook du répartiteur), pas dans cette tâche.
      resources {
        cores  = 1
        memory = 1536
      }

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
