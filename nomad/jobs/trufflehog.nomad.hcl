# 276 TruffleHog (trufflesecurity/trufflehog, officiel) : DÉCIDÉ au registre. Cherche des secrets (jetons, clés) dans le
# CONTENU des fichiers de chaque machine Linux. Analogue direct de Trivy (#114, PR #822) : passage quotidien -> tâche
# poststop qui écrit le résultat dans le collecteur textfile de node_exporter (empire_trufflehog_*), lu par Prometheus
# (SLO Sloth trufflehog-travail). [R-18]/[D-37] : aucune machine imposée par son nom ; contraintes par attribut.
#
# Type « sysbatch » périodique : une exécution par machine éligible, chaque jour à 04:15 (heure de Toronto, la plus
# calme), jamais deux à la fois (prohibit_overlap). Priorité basse (20) : tout autre travail passe avant ; la préemption
# du sysbatch (rôle nomad) peut l'arrêter si la place manque — le poststop n'écrit alors rien et le dernier bon relevé
# est gardé (NON DESTRUCTEUR, leçon clobber Trivy #736/#822).
#
# vps : TruffleHog scanne la machine elle-même (secrets sur son disque) ; sysbatch priorité 20 préemptible, 500 MHz,
# une fois par jour à 04:15 — il ne charge pas le VPS durablement ([F-18]).
#
# TruffleHog lit le CONTENU des fichiers (plus lourd que Trivy qui ne lit que dpkg) : --concurrency 2, binaires sautés
# (--force-skip-binaries). Le passage vise une LISTE BLANCHE bornée = la vraie surface de fuite (/etc, le dépôt
# ~/empire-ia, ~/.config), PAS tout « / » : scanner « / » lisait des blobs binaires énormes (base TSDB Prometheus,
# venvs, sauvegardes .tgz dont une de Hermes=TABOU, FS Windows /mnt/c) d'où « context deadline exceeded » et une charge
# tour à 19 (anti-saturation). local/exclusions.txt retire en plus .git/caches et, par sécurité, les familles Hermes/GLM
# (TABOU) à l'intérieur de ces chemins ; Hermes/GLM sont de toute façon inaccessibles à godadmin (non root). --no-verification : aucun appel
# réseau de vérification (pas d'egress, déterministe). Faux jeton témoin (canari de la fiche) : un jeton inerte (format
# GitHub PAT invalide) est planté dans un fichier d'essai et scanné à part ; empire_trufflehog_temoin_trouve == 1 prouve
# que le binaire lit ET détecte sur CETTE machine (preuve de métier). Pannes connues : docs/erreurs_connues/trufflehog.md.

locals {
  # renovate: datasource=github-releases depName=trufflesecurity/trufflehog extractVersion=^v(?<version>.+)$
  trufflehog_version = "3.101.0"
  trufflehog_depot   = "https://github.com/trufflesecurity/trufflehog/releases/download/v${local.trufflehog_version}"
}

job "trufflehog" {
  datacenters = ["empire"]
  type        = "sysbatch"
  priority    = 20

  periodic {
    crons            = ["15 4 * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "linux" {
    # contrainte : binaire officiel Linux seulement (Windows écarté, comme Trivy)
    constraint {
      attribute = "${attr.kernel.name}"
      value     = "linux"
    }

    # contrainte : archive officielle amd64 (illisible par une machine ARM qui rejoindrait Nomad)
    constraint {
      attribute = "${attr.cpu.arch}"
      value     = "amd64"
    }

    # TruffleHog raw_exec sans plafond DUR a figé portable1 (2,6 Gio) le 23/12 (#736) ; on écarte par ATTRIBUT (jamais
    # par nom, [R-18]/[D-37]) les petites machines : tour (16 Gio), VPS (8 Gio), portable_linux (21 Gio) passent ;
    # portables batterie (2,6-3,5 Gio) sautés sans erreur.
    # contrainte : RAM physique >= 6 Go (memory.totalbytes), sinon TruffleHog risque de figer une petite machine (#736)
    constraint {
      attribute = "${attr.memory.totalbytes}"
      operator  = ">="
      value     = "6000000000"
    }

    restart {
      attempts = 1
      interval = "1h"
      delay    = "5m"
      mode     = "fail"
    }

    # Archive (~30 Mo) + binaire décompressé (~120 Mo) + sortie JSONL dans le dossier de l'allocation.
    ephemeral_disk {
      size = 700
    }

    task "trufflehog" {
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
      # Utilisateur sans droits root (comme Trivy) : TruffleHog ne lit que ce que godadmin peut lire ; les dossiers
      # refusés (dont les familles Hermes/GLM TABOU) sont sautés sans erreur.
      user = "godadmin"

      artifact {
        source = "${local.trufflehog_depot}/trufflehog_${local.trufflehog_version}_linux_amd64.tar.gz"
        options {
          checksum = "file:${local.trufflehog_depot}/trufflehog_${local.trufflehog_version}_checksums.txt"
        }
      }

      env {
        HOME   = "/home/godadmin"
        TMPDIR = "${NOMAD_TASK_DIR}"
      }

      # Exclusions (motifs regex de chemins), lues par --exclude-paths, appliquées À L'INTÉRIEUR des chemins de la liste
      # blanche (voir le script) : le .git du dépôt (volumineux, aucun secret en clair), les caches, et par SÉCURITÉ les
      # familles Hermes/GLM (TABOU) au cas où un sous-dossier de ~/.config en porterait le nom. C'est la LISTE BLANCHE (et
      # non un « scan / moins blocklist ») qui BORNE le passage : scanner tout « / » lisait des blobs binaires énormes
      # (base TSDB Prometheus, venvs pipx/uv, sauvegardes .tgz dont une de Hermes=TABOU, FS Windows /mnt/c) -> « context
      # deadline exceeded » et charge tour montée à 19. Anti-saturation : le passage ne touche que /etc + le dépôt + ~/.config.
      # _venvs (01/01, #890) : paquets Python téléchargés, 18 des 26 Go de ~/empire-ia sur le VPS, lus chaque nuit. Le VPS
      # montait à 93 % de CPU (plafond 55 %, [F-18]) et le scan était évincé avant sa fin.
      template {
        destination = "local/exclusions.txt"
        change_mode = "noop"
        data        = <<-EOT
        /\.git/
        /\.cache/
        /_venvs/
        \.hermes
        /hermes/
        /glm/
        EOT
      }

      # Script du passage : (1) plante le faux jeton témoin inerte et le scanne à part (preuve que TruffleHog détecte
      # sur CETTE machine) ; (2) passage réel sur « / » moins les exclusions. Sort toujours 0 ; c'est le poststop qui
      # juge (et garde le dernier bon relevé si le passage n'a pas fini).
      template {
        destination = "local/trufflehog_scan.sh"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        #!/bin/sh
        set -u
        TH="$NOMAD_TASK_DIR/trufflehog"
        DATA="$NOMAD_ALLOC_DIR/data"
        TEM="$NOMAD_TASK_DIR/temoin"
        mkdir -p "$DATA" "$TEM"
        # Faux jeton temoin INERTE (format GitHub PAT, 36 caracteres aleatoires, invalide : aucun appel reseau).
        printf 'github_pat_temoin=ghp_A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8\n' > "$TEM/temoin_trufflehog.txt"
        # 1) Temoin : prouve que le binaire + les detecteurs lisent et trouvent un faux jeton plante (metier).
        "$TH" filesystem "$TEM" --json --no-verification --no-update \
             --results=verified,unverified,unknown > "$DATA/temoin.jsonl" 2>"$DATA/temoin.log"
        # 2) Passage reel sur la SURFACE DE FUITE reelle (liste blanche bornee), pas tout le disque : /etc (configs
        #    systeme), le depot ~/empire-ia (specs Nomad, playbooks, templates rendus), ~/.config (configs applis).
        #    Les chemins absents sur une machine sont ignores. Binaires sautes ; 2 ouvriers au plus ; exclusions.txt
        #    retire encore .git / Hermes / GLM a l'interieur de ces chemins. On NE scanne PAS tout « / » : ca lisait
        #    des blobs binaires enormes (base TSDB, venvs, sauvegardes .tgz dont une de Hermes=TABOU, FS Windows) ->
        #    « context deadline exceeded », charge tour a 19, lecture d'une sauvegarde TABOU. Anti-saturation + TABOU.
        SCAN_PATHS=""
        for p in /etc /home/godadmin/empire-ia /home/godadmin/.config; do
          [ -e "$p" ] && SCAN_PATHS="$SCAN_PATHS $p"
        done
        "$TH" filesystem $SCAN_PATHS --json --no-verification --no-update --force-skip-binaries \
             --concurrency=2 --exclude-paths="$NOMAD_TASK_DIR/exclusions.txt" \
             --results=verified,unverified,unknown > "$DATA/scan.jsonl" 2>"$DATA/scan.log"
        echo "$?" > "$DATA/scan.rc"
        exit 0
        EOT
      }

      config {
        command = "/bin/sh"
        args    = ["${NOMAD_TASK_DIR}/trufflehog_scan.sh"]
      }

      resources {
        cpu        = 500
        memory     = 512
        memory_max = 2048
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }

    # poststop : lit les sorties du passage dans le dossier partagé et écrit quatre mesures dans empire_trufflehog.prom
    # (créé par le rôle node_exporter, appartient à godadmin ; dossier à root). NON DESTRUCTEUR : si le passage n'a pas
    # fini (rc absent/≠0) OU si le faux jeton témoin n'a pas été détecté, on n'écrit rien = on garde le dernier bon
    # relevé (leçon clobber Trivy #822). python3 de la machine, bibliothèque standard, aucun téléchargement.
    task "releve-metriques" {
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
      user   = "godadmin"

      lifecycle {
        hook = "poststop"
      }

      template {
        destination = "local/trufflehog_metriques.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<-EOT
        import json, os, sys, time
        data, out = sys.argv[1], sys.argv[2]
        def rd(p):
            try:
                return open(os.path.join(data, p), encoding="utf-8", errors="replace").read()
            except Exception:
                return None
        rc = (rd("scan.rc") or "").strip()
        if rc not in ("0", "183"):
            sys.exit(0)  # passage non termine / erreur : garder le dernier bon releve
        temoin = 0
        for line in (rd("temoin.jsonl") or "").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            f = (((d.get("SourceMetadata") or {}).get("Data") or {}).get("Filesystem") or {}).get("file") or ""
            if "temoin_trufflehog" in f and (d.get("DetectorName") or "").lower() == "github":
                temoin = 1
                break
        if temoin != 1:
            sys.exit(0)  # le scanner n'a pas prouve qu'il detecte : garder le dernier bon releve
        trouves = 0
        for line in (rd("scan.jsonl") or "").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                json.loads(line)
            except Exception:
                continue
            trouves += 1
        ts = int(time.time())
        lignes = [
            "# HELP empire_trufflehog_dernier_scan_horodatage Heure de fin du dernier passage TruffleHog (secondes Unix).",
            "# TYPE empire_trufflehog_dernier_scan_horodatage gauge",
            "empire_trufflehog_dernier_scan_horodatage %d" % ts,
            "# HELP empire_trufflehog_rc Code effectif du dernier passage TruffleHog (0 = passage termine, sortie lisible).",
            "# TYPE empire_trufflehog_rc gauge",
            "empire_trufflehog_rc 0",
            "# HELP empire_trufflehog_temoin_trouve 1 = le faux jeton temoin plante a bien ete detecte.",
            "# TYPE empire_trufflehog_temoin_trouve gauge",
            "empire_trufflehog_temoin_trouve %d" % temoin,
            "# HELP empire_trufflehog_trouves Nombre de secrets detectes au dernier passage reel (non verifies).",
            "# TYPE empire_trufflehog_trouves gauge",
            "empire_trufflehog_trouves %d" % trouves,
        ]
        open(out, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
        EOT
      }

      config {
        command = "/usr/bin/python3"
        args = ["${NOMAD_TASK_DIR}/trufflehog_metriques.py",
                "${NOMAD_ALLOC_DIR}/data",
                "/var/lib/prometheus/node-exporter/empire_trufflehog.prom"]
      }

      resources {
        cpu        = 50
        memory     = 64
        memory_max = 128
      }

      logs {
        max_files     = 1
        max_file_size = 2
      }
    }
  }
}
