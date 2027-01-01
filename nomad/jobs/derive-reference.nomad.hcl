# 48 Registre des modules / catalogue de services : JUMEAU de registre-coherence.nomad.hcl, à la granularité RÉFÉRENCE.
# registre-coherence compare les NUMÉROS de module (oubliés + orphelins) registre<->live ; ce relevé compare les
# SÉLECTEURS cités dans les preuves. C'est le 3e pilier de l'auto-guérison (réconciliateur de dérive-de-référence) : la
# classe de panne SILENCIEUSE du découplage #1027/#348 (Prefect). Quand une adresse/série change et qu'une fiche garde
# l'ancienne dans le champ « source » d'un bloc de preuve, la preuve devient ILLISIBLE (règle 3 : série absente ne monte
# ni ne tombe), le module GARDE son niveau, ModuleDescend ne part PAS, aucune alerte ne réveille d'enquêteur. Personne ne
# le voit. Ce job le rend VISIBLE : empire_reference_morte{numero,niveau} (SIGNALE, ne force rien ; l'humain/agent tranche
# le sens, jamais « le plus récent gagne »).
#
# Détection : pour chaque fiche « décidé » non retirée, chaque bloc de preuve gaté (installe/démarre/répond/canari) qui
# cite une « source » (sonde de présence PromQL), on évalue la source SUR UNE FENÊTRE (count_over_time((SOURCE)[6h:10m]))
# et non à l'instant T. Une sonde instantanée confond « sélecteur mort » (vraie dérive, ex Prefect http://127.0.0.1:4200
# après #1027) et « série réelle momentanément périmée » (canari à faible cadence, gatus VPS stale) : mesuré en direct le
# 01/01, instantané = 313 fausses « mortes », fenêtre 6 h = 0. Une source est MORTE ssi elle ne matche AUCUNE série à
# AUCUN pas de la fenêtre. On ne SIGNALE que la classe silencieuse : source morte ET le module tient déjà le palier que
# ce bloc garde (installe≥2, démarre≥3, répond≥4, canari≥4.5). Sous ce palier, une source morte est normale (module
# DÉCIDÉ pas encore bâti) : 312 des 313 sources mortes du 01/01 étaient des modules non bâtis, jamais une dérive.
#
# Clone du réconciliateur (/home/godadmin/.cache/empire-ia-gitops-tour, branche valide = origin/main, la vérité
# DÉPLOYÉE), JAMAIS ~/empire-ia-gitops (checkout de dev, divergent) : même invariant verrouillé que registre-coherence
# (tests/test_registre_coherence_source.py) et derive-nomad. NON DESTRUCTEUR (patron Trivy #114) : si le registre ou
# Prometheus est illisible, la réponse vide, ou une évaluation échoue, le script sort sans rien écrire — le dernier bon
# relevé est gardé, jamais écrasé par une panne (la fraîcheur < 75 min de l'objectif gère l'obsolescence). python3 de la
# machine (bibliothèque standard seulement), aucun téléchargement.
#
# Sur la TOUR seulement (jumeau de registre-coherence / registre-live) : elle tient le clone du réconciliateur, Prometheus
# local (9095) ET son node_exporter (dont le relevé reçoit machine="tour"). raw_exec en root (patron Trivy #114 : seul
# root écrit dans le dossier node-exporter root:root 755 ; le job crée et réécrit lui-même empire_reference.prom, et lit
# le clone de godadmin que root lit sans peine). Pas de contrainte par attribut RAM (#736) : épinglé à la tour par
# nécessité de données, jamais placé sur une petite machine, et reste petit (un JSON + des requêtes HTTP instantanées).

job "derive-reference" {
  datacenters = ["empire"]
  type        = "batch"
  priority    = 20

  periodic {
    crons            = ["*/15 * * * *"]
    time_zone        = "America/Toronto"
    prohibit_overlap = true
  }

  group "g" {
    count = 1

    # contrainte : la tour tient le clone du réconciliateur + Prometheus + le node_exporter dont le relevé prend machine="tour".
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    restart {
      attempts = 1
      interval = "1h"
      delay    = "5m"
      mode     = "fail"
    }

    reschedule {
      attempts  = 0
      unlimited = false
    }

    ephemeral_disk {
      size = 20
    }

    task "releve" {
      driver = "raw_exec"

      template {
        destination = "local/derive_reference.py"
        perms       = "0755"
        change_mode = "noop"
        data        = <<PYEOF
import json, sys, time, urllib.request, urllib.parse
# Clone du reconciliateur (branche valide = origin/main, la verite DEPLOYEE), comme registre-coherence et derive-nomad.
# PAS ~/empire-ia-gitops : ce checkout sert a creer des worktrees (CLAUDE.md), il est sur une branche quelconque, en
# retard et sale -> faux ecart. Meme invariant verrouille que tests/test_registre_coherence_source.py.
REGISTRE = "/home/godadmin/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json"
PROM = "http://100.64.0.2:9095"
# Fenetre de repli : une source est MORTE seulement si elle ne matche AUCUNE serie a AUCUN pas de la fenetre (vraie
# derive structurelle), jamais sur un simple "vide a l'instant T" (serie reelle perimee). Mesure du 01/01 : instantane
# = 313 faux positifs, fenetre 6 h = 0.
FENETRE = "6h"
PAS = "10m"
FENETRE_S = 21600
# Palier garde par chaque bloc de preuve (charte regles_niveaux) : la source n'est exigee lisible que si le module tient
# deja ce palier. Sous le palier (module DECIDE=1 pas encore bati) une source morte est NORMALE, pas une derive.
GATE = {"installe": 2.0, "demarre": 3.0, "repond": 4.0, "canari": 4.5}


def collecter(mods):
    """PUR (aucun reseau) : fiches -> [(numero, bloc, source)] des blocs de preuve gates citant une source. Teste tel quel."""
    items = []
    for m in mods:
        if m.get("decision") != "décidé" or "retire" in m:
            continue
        for bloc, v in (m.get("preuve") or {}).items():
            if bloc in GATE and isinstance(v, dict) and "source" in v:
                items.append((str(m["numero"]), bloc, v["source"]))
    return items


def detecter(items, niveau, vivante):
    """PUR (aucun reseau) : items, niveau {numero: float}, vivante {source: bool} -> [(numero, bloc)] des derives :
    source morte sur la fenetre ET module tenu au palier du bloc ou au-dessus. Source inconnue -> supposee vivante
    (prudence : jamais de signal sans preuve de mort). Teste tel quel."""
    drift = []
    for num, bloc, src in items:
        if vivante.get(src, True):
            continue
        nv = niveau.get(num)
        if nv is not None and nv >= GATE[bloc]:
            drift.append((num, bloc))
    return drift


def q(expr):
    url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": expr})
    with urllib.request.urlopen(url, timeout=25) as r:
        return json.load(r)["data"]["result"]


def main(sortie):
    try:
        mods = json.load(open(REGISTRE, encoding="utf-8"))["modules"]
    except Exception:
        sys.exit(0)  # registre illisible : garder le dernier bon releve (non destructeur)
    items = collecter(mods)
    try:
        niveau = {s["metric"].get("numero"): float(s["value"][1]) for s in q("empire:module:niveau")}
    except Exception:
        sys.exit(0)  # Prometheus illisible : garder le dernier bon releve
    if not items or not niveau:
        sys.exit(0)  # reponse vide (scrape rate / clone en cours de pull) : garder le dernier bon releve
    sources = sorted(set(s for _, _, s in items))
    vivante = {}
    try:
        for src in sources:
            vivante[src] = len(q("count_over_time((%s)[%s:%s])" % (src, FENETRE, PAS))) > 0
    except Exception:
        sys.exit(0)  # une evaluation a echoue (Prometheus) : ne pas ecrire un releve partiel
    drift = detecter(items, niveau, vivante)
    ts = int(time.time())
    lignes = [
        "# HELP empire_reference_rc Code du dernier calcul de derive de reference (0 = registre et live lus).",
        "# TYPE empire_reference_rc gauge",
        "empire_reference_rc 0",
        "# HELP empire_reference_dernier_calcul_horodatage Heure du dernier calcul (secondes Unix).",
        "# TYPE empire_reference_dernier_calcul_horodatage gauge",
        "empire_reference_dernier_calcul_horodatage %d" % ts,
        "# HELP empire_reference_fenetre_secondes Fenetre de repli de la sonde de presence (secondes).",
        "# TYPE empire_reference_fenetre_secondes gauge",
        "empire_reference_fenetre_secondes %d" % FENETRE_S,
        "# HELP empire_reference_sources Sources distinctes evaluees (champ source des blocs de preuve gates).",
        "# TYPE empire_reference_sources gauge",
        "empire_reference_sources %d" % len(sources),
        "# HELP empire_reference_blocs Blocs de preuve gates citant une source.",
        "# TYPE empire_reference_blocs gauge",
        "empire_reference_blocs %d" % len(items),
        "# HELP empire_reference_mortes References mortes silencieuses (source morte sur la fenetre ET palier tenu).",
        "# TYPE empire_reference_mortes gauge",
        "empire_reference_mortes %d" % len(drift),
        "# HELP empire_reference_morte 1 = la source de ce bloc de preuve ne matche aucune serie live sur la fenetre, le module gardant ce palier (derive de reference silencieuse, classe #348).",
        "# TYPE empire_reference_morte gauge",
    ]
    for num, bloc in sorted(drift, key=lambda t: (int(t[0]) if t[0].isdigit() else 1 << 30, t[1])):
        lignes.append('empire_reference_morte{numero="%s",niveau="%s"} 1' % (num, bloc))
    open(sortie, "w", encoding="utf-8").write("\n".join(lignes) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
PYEOF
      }

      config {
        command = "/usr/bin/python3"
        args    = ["-I", "local/derive_reference.py",
                   "/var/lib/prometheus/node-exporter/empire_reference.prom"]
      }

      env {
        HOME = "/home/godadmin"
      }

      resources {
        cpu    = 100
        memory = 128
      }

      logs {
        max_files     = 2
        max_file_size = 2
      }
    }
  }
}
