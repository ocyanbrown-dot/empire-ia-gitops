# Relayeur des sessions de la tour (issue #670 ; Ocyan 20/12 2:51 AM ET « il faut que tu sois capable de relancer à
# chaque fois »). Une session Claude Code de la tour qui arrive à son relais écrit ~/travail/relais/MODULE.md (lien
# ~/relais) puis s'arrête. Toutes les 10 min, à toute heure (Ocyan 20/12 1:39 PM ET : fenêtre de nuit retirée), ce job
# relance une session sans
# écran depuis la note la plus ancienne qui attend : commande officielle « claude -p » en mode non interactif
# (code.claude.com/docs/en/headless), --permission-mode auto, jamais --bare (les hooks du répartiteur, la mémoire et les
# skills restent chargés). La session relancée relaie à son tour à 50 000 jetons (consigne ajoutée à la note).
# Aucune session relancée sans fin (nuit du 20 au 21/12, quota vidé, issue #693) : --max-turns 30 coupe chaque session,
# et --disallowedTools lui retire les sous-agents, dont les tours ne comptent pas dans --max-turns (mesuré sur
# Claude Code 2.1.354). Une session coupée à 30 tours est une fin de relais normale, pas une erreur : elle est reprise
# depuis sa note, même si elle n'a pas eu le temps de la réécrire.
#
# Arrêts, tous ici :
# 1. la note dit « Statut : TERMINÉ » : module laissé, un seul avis ;
# 2. deux relais de suite sans nouveau commit de ce module : module bloqué jusqu'à ce que quelqu'un change sa note ;
#    minuit ne le débloque pas. Un commit compte pour un module seulement s'il porte la ligne « Relais: MODULE » (nom de
#    la note, consigne donnée à la session) : le commit d'une autre session ne compte jamais, un oubli arrête le module ;
# 3. erreur ou limite d'usage (code de sortie, is_error ou texte de limite dans la sortie JSON) : plus rien ce jour-là ;
# 4. au plus 6 relais par jour (jour de Toronto, remis à zéro à minuit) ;
# 5. une seule instance : prohibit_overlap du job périodique (la session tourne dans la tâche, donc aucun passage
#    suivant tant qu'elle travaille) ;
# 6. état du jour illisible (Nomad ne répond pas) : aucun relais, pour ne jamais repartir d'un compte à zéro.
# Chaque relais et chaque arrêt part sur ntfy par Alertmanager (API v2 /api/v2/alerts, 127.0.0.1:9093 de la tour) :
# route vers ntfy déjà en place, sans accès ntfy dans ce job. État du jour dans la variable Nomad
# nomad/jobs/relayeur/etat (identité de charge par défaut, API des tâches), lue par la sonde Gatus « relayeur ».
#
# Pannes connues : docs/erreurs_connues/claude_rc.md (gid 0 sous exec, ANTHROPIC_BASE_URL et ANTHROPIC_AUTH_TOKEN qui
# prennent le pas sur la connexion claude.ai).

# Ocyan 20/12 1:49 PM ET (« oui » à Sonnet par défaut dans le Relayeur) : le modèle moins cher écrit le code, la limite
# hebdomadaire s'use moins vite. Modifiable au lancement : nomad job run -var modele=opus relayeur.nomad.hcl
variable "modele" {
  type    = string
  default = "sonnet"
}

job "relayeur" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 40

  periodic {
    crons            = ["*/10 * * * *"]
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
        RELAYEUR_MODELE          = var.modele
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
        import copy, datetime, glob, json, os, re, shutil, subprocess, tempfile, urllib.request
        from zoneinfo import ZoneInfo

        TZ = ZoneInfo("America/Toronto")
        MAX_JOUR = 6                # relais au plus par jour (Toronto)
        MAX_TOURS = 30              # tours au plus par session relancée
        MAX_SANS_COMMIT = 2         # relais de suite sans nouveau commit du module avant de le bloquer
        CALME = 600                 # note inchangée depuis 10 min : la session s'est arrêtée
        FRAICHE = 12 * 3600         # une note plus vieille n'est pas un arrêt récent
        VAR = "nomad/jobs/relayeur/etat"
        ALERTMANAGER = "http://127.0.0.1:9093/api/v2/alerts"
        TERMINE = re.compile(r"^\s*statut\s*:\s*termin", re.I | re.M)
        LIMITE = re.compile(r"usage limit|limit reached|rate limit|quota|limite d.usage", re.I)
        CONSIGNE = (
            "\n\n---\nTu es une session relancée sans écran par le relayeur (job Nomad relayeur) depuis la note %s. "
            "Reprends le travail là où cette note s'arrête. Quand ton contexte atteint 50 000 jetons, ou avant de "
            "t'arrêter sans avoir fini, réécris cette note (30 lignes au plus : où tu en es, la prochaine étape, "
            "« Statut : EN COURS ») puis arrête-toi. Si le module est terminé (EN SERVICE ou PROBATION EN SERVICE lu "
            "dans Prometheus), écris « Statut : TERMINÉ » en première ligne de la note puis arrête-toi.\n"
            "Tu es coupée net après %d tours : mets la note à jour après chaque commit, et au plus tard au tour 20. "
            "Travaille sans sous-agent et ne lance pas d'autre session claude. Commite dans ~/empire-ia-gitops ou une "
            "de ses copies (git worktree), et mets dans chaque message de commit cette ligne seule, exactement : "
            "« Relais: %s ». Seuls ces commits prouvent que le module avance ; après %d relais sans aucun, il est "
            "arrêté.\n")


        def heure(t):
            return datetime.datetime.fromtimestamp(t, TZ)


        def jour_de(t):
            return heure(t).strftime("%Y-%m-%d")


        def decider(etat, notes, maintenant, dernier_commit):
            """Décision pure. notes : (module, chemin, mtime, texte) ; dernier_commit(module) : heure du dernier commit
            de ce module, 0 si aucun. Rend (action, module, raison, etat)."""
            e = copy.deepcopy(etat or {})
            e.setdefault("modules", {})
            jour = jour_de(maintenant)
            if e.get("jour") != jour:
                e.update(jour=jour, compte=0, arret="")
            if e.get("arret"):
                return "rien", None, "arrêté pour la journée : " + e["arret"], e
            if int(e.get("compte", 0)) >= MAX_JOUR:
                e["arret"] = "%d relais aujourd'hui" % MAX_JOUR
                return "arret", None, e["arret"], e
            for module, chemin, mtime, texte in sorted(notes, key=lambda n: n[2]):
                m = e["modules"].setdefault(module, {})
                # Même note : rien à faire, sauf si la session a été coupée à MAX_TOURS avant de la réécrire.
                if mtime <= m.get("mtime", 0) and (m.get("bloque") or not m.get("coupe")):
                    continue
                if maintenant - mtime < CALME or maintenant - mtime > FRAICHE:
                    continue
                if m.pop("bloque", None):
                    m.pop("lance", None)    # note changée par quelqu'un : le module repart à neuf
                if TERMINE.search(texte):
                    m["mtime"] = mtime
                    return "arret", module, "module terminé", e
                sans = 0
                if m.get("lance") and dernier_commit(module) <= m["lance"]:
                    sans = int(m.get("sans_commit", 0)) + 1
                m["mtime"], m["sans_commit"], m["coupe"] = mtime, sans, False
                if sans >= MAX_SANS_COMMIT:
                    m["bloque"] = "%d relais de suite sans nouveau commit du module, arrêté jusqu'à ce que sa note change" % sans
                    return "arret", module, m["bloque"], e
                m["lance"] = maintenant
                e["compte"] = int(e.get("compte", 0)) + 1
                return "relancer", module, chemin, e
            return "rien", None, "aucune note qui attend", e


        def lire_sortie(sortie):
            try:
                d = json.loads(sortie)
            except ValueError:
                return {}
            return d if isinstance(d, dict) else {}


        def coupee(sortie):
            """Vrai si la session s'est arrêtée au plafond de tours (Claude Code : code 1, is_error, error_max_turns)."""
            return lire_sortie(sortie).get("subtype") == "error_max_turns"


        def juger(code, sortie):
            """Rend la raison d'arrêt du jour après une session, ou "" si elle s'est bien finie."""
            if coupee(sortie):
                return ""
            d = lire_sortie(sortie)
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


        def dernier_commit(module):
            """Heure d'écriture du dernier commit qui porte la ligne « Relais: module », 0 si aucun ou si git échoue."""
            r = subprocess.run(["git", "-C", os.path.expanduser("~/empire-ia-gitops"), "log", "--branches", "--remotes",
                                "--since=2 days ago", "--format=%at%n%B%x00"], capture_output=True, text=True)
            ligne = re.compile(r"^\s*Relais\s*:\s*" + re.escape(module) + r"\s*$", re.M)
            heures = [int(c.split(None, 1)[0]) for c in r.stdout.split("\0") if ligne.search(c)]
            return max(heures, default=0)


        def lire_etat():
            r = subprocess.run(["nomad", "var", "get", "-out", "json", VAR], capture_output=True, text=True)
            if r.returncode != 0:
                if "variable not found" in (r.stdout + r.stderr).lower():
                    return {}
                raise SystemExit("état du relayeur illisible, aucun relais : " + r.stderr[-300:])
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
                            "jour=%s" % e.get("jour", ""), "compte=%s" % e.get("compte", 0),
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
                return "binaire claude absent de la tour", False
            invite = open(chemin, encoding="utf-8").read() + CONSIGNE % (chemin, MAX_TOURS, module, MAX_SANS_COMMIT)
            env = dict(os.environ)
            # La connexion claude.ai de la tour, comme une session de la tour : ces deux variables la remplaceraient.
            env.pop("ANTHROPIC_BASE_URL", None)
            env.pop("ANTHROPIC_AUTH_TOKEN", None)
            dossier = os.path.realpath(os.path.expanduser("~/sessions"))
            os.makedirs(dossier, exist_ok=True)
            modele = os.environ.get("RELAYEUR_MODELE") or "sonnet"
            r = subprocess.run([claude, "-p", invite, "--model", modele, "--permission-mode", "auto",
                                "--max-turns", str(MAX_TOURS), "--disallowedTools", "Agent,Workflow",
                                "--output-format", "json"],
                               cwd=dossier, env=env, capture_output=True, text=True)
            print(r.stdout[-4000:], r.stderr[-2000:])
            return juger(r.returncode, r.stdout), coupee(r.stdout)


        def principal():
            maintenant = datetime.datetime.now().timestamp()
            action, module, raison, e = decider(lire_etat(), notes_sur_disque(), maintenant, dernier_commit)
            print(action, module, raison)
            ok = True
            if action == "arret":
                alerter("Relayeur : arrêt (%s)" % (module or "jour"), raison, module)
                derniere = "arret %s : %s" % (module or "jour", raison)
            elif action == "relancer":
                alerter("Relayeur : relais %d/%d (%s)" % (e["compte"], MAX_JOUR, module), "Session relancée depuis " + raison, module)
                poser_etat(e, True, "relais %s en cours" % module)
                fin, coupe = relancer(module, raison, maintenant)
                e["modules"][module]["coupe"] = coupe
                if fin:
                    e["arret"], ok = fin, False
                    alerter("Relayeur : arrêt (%s)" % module, fin, module)
                derniere = "relais %s : %s" % (module, fin or ("coupé à %d tours" % MAX_TOURS if coupe else "session finie"))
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

      # CPU en PART partagée (cpu), pas un cœur exclusif (cores) : la tour n'a que 4 cœurs et claude-rc en tient déjà un
      # en cpuset ; un second cœur exclusif ne trouvait plus de place (allocs en attente 1 j 18 h, SLO placement rouge).
      # 2000 MHz de part, sans cpu_hard_limit : la session relancée burste sur le CPU libre de la tour (usage réel bas)
      # tout en gardant une part garantie confortable. Mémoire 1,5 Gio (memory.max) inchangée. Les commandes de la
      # session partent par Nomad (hook du répartiteur), pas dans cette tâche.
      resources {
        cpu    = 2000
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
