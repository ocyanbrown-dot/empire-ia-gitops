#!/usr/bin/env bash
# Vérifications de la barrière 1 (job « 1. ansible-lint et syntaxe »), appelées par .github/workflows/barrieres.yml.
# Pourquoi ici et pas dans le workflow : GitHub refuse au jeton du CI de faire avancer « valide » sur un commit qui
# change un fichier de .github/workflows (permission « workflows » qu'aucun jeton d'Actions ne peut recevoir).
# Une nouvelle vérification s'ajoute donc dans ce fichier : le workflow ne change pas, « valide » avance seule.
# Usage : bash ci/verifs.sh conftest|budget_bascule|promtool|echantillons
# Chaque vérification ne joue que sur les fichiers changés (TOUCHES, COMPLET, BASE lus par ci/a_verifier.py ; Ocyan
# 20/12 18:39Z, [R-28]). Tout le dépôt seulement en fin de chapitre (COMPLET), ou sur un poste sans TOUCHES. Quand ce
# fichier, une politique ou un outil change, il se teste sur ses petits échantillons fixes (issue #697).
set -euo pipefail

CONFTEST_VERSION="0.71.0"        # open-policy-agent/conftest
PROMETHEUS_VERSION="3.17.0"      # prometheus/prometheus (promtool)
AGENTGATEWAY_VERSION="v1.8.1"    # agentgateway/agentgateway, même version et même somme que le lot 4 du VPS
AGENTGATEWAY_SHA256="69ed119d794b772eaeab84e7384043a8557c3b336c7a1988284ad682549bb191"

d=$(mktemp -d)

A="python3 ci/a_verifier.py"
# Les fichiers de la barrière elle-même : changés, ils jouent leurs échantillons.
BARRIERE=(ci/verifs.sh ci/a_verifier.py .github/workflows/barrieres.yml)
oui_non() {
  # Code 0 = à jouer, 3 = rien à jouer. Tout autre code (panne de a_verifier.py) est rouge, jamais « rien à jouer ».
  local rc=0
  $A "$@" || rc=$?
  case "$rc" in
    0) return 0 ;;
    3) return 1 ;;
    *) echo "::error title=R-28::ci/a_verifier.py $1 en panne (code $rc)"; exit 1 ;;
  esac
}
doit() { oui_non doit "$@"; }
cibles() { $A cibles "$@"; }

ct() {
  # Conftest téléchargé une seule fois, au premier besoin (une PR qui ne touche aucune politique ne le télécharge pas).
  if [ ! -x "$d/conftest" ]; then
    local base="https://github.com/open-policy-agent/conftest/releases/download/v${CONFTEST_VERSION}"
    local f="conftest_${CONFTEST_VERSION}_Linux_x86_64.tar.gz"
    curl -sSfL --retry 4 -o "$d/$f" "$base/$f"
    curl -sSfL --retry 4 -o "$d/checksums.txt" "$base/checksums.txt"
    (cd "$d" && grep " $f$" checksums.txt | sha256sum -c -)
    tar -xzf "$d/$f" -C "$d" conftest
  fi
  "$d/conftest" "$@"
}

essai() {
  # Essai « --tester » d'un script, seulement si ce script a changé (chaque module se vérifie lui-même).
  if doit "$1"; then python3 "$1" --tester; fi
}

conftest() {
  # Ocyan 20/12 18:39Z ([R-28]) : « le module se revérifie lui-même une seule fois et c'est terminé ». Chaque
  # vérification ne joue que sur les fichiers changés (ci/a_verifier.py) ; tout seulement en fin de chapitre.
  local f
  # Charte des statuts (Conftest) : fiche SLO incomplète ou statut écrit à la main = rouge.
  f=$(cibles 'slo/*.yaml')
  if [ -n "$f" ]; then ct test --policy policy/slo $f; fi
  if doit docs/SLO_MODULES.json; then
    # Seulement les fiches nouvelles ou changées.
    $A fiches "$d/fiches.json"
    ct test --policy policy/registre "$d/fiches.json"
  fi
  if doit 'policy/registre/*'; then
    # Issue #45 : un module décidé sans fiche complète doit être refusé (échantillon fautif tiré du vrai registre).
    python3 - "$d/fiche_fautive.json" <<'PY'
import json,sys
m=[m for m in json.load(open("docs/SLO_MODULES.json",encoding="utf-8"))["modules"] if m["decision"]=="décidé"][0]
json.dump({"modules":[dict(m,mission="à définir")]},open(sys.argv[1],"w",encoding="utf-8"),ensure_ascii=False)
PY
    if ct test --policy policy/registre "$d/fiche_fautive.json" >/dev/null 2>&1; then
      echo "::error title=fiche incomplète acceptée::policy/registre laisse passer un module décidé sans mission"; return 1
    fi
  fi
  # Module 158 (Ocyan 16/12 21:45, 19/12 19:28 heure de Toronto « tout est activé sauf les fonctionnalités que j'ai
  # vraiment dit qu'on gardait à off ») : option OFF absente de la colonne « Options décidées OFF par Ocyan » = rouge.
  # [R-28] : seulement les options des fichiers changés, ou dont la décision ou la dette a changé.
  essai outils/options_off.py
  if doit docs/REGISTRE_MODULES.md policy/options/decide_off.yaml; then python3 outils/options_off.py --verifier; fi
  if doit policy/options/dette_off.yaml; then python3 outils/options_off.py --cliquet; fi
  if doit docs/REGISTRE_MODULES.md 'docs/fonctionnalites/*' 'roles/*/defaults/*' 'group_vars/*' 'host_vars/*' 'policy/options/*'; then
    python3 outils/options_off.py --entree "$d/options.json"
    ct test --policy policy/options "$d/options.json"
  fi
  if doit outils/options_off.py 'policy/options/*' "${BARRIERE[@]}"; then
    python3 outils/options_off.py --temoin "$d/options_temoin.json"
    if ct test --policy policy/options "$d/options_temoin.json" >/dev/null 2>&1; then
      echo "::error title=option OFF non décidée acceptée::policy/options laisse passer une option éteinte sans décision d'Ocyan"; return 1
    fi
  fi
  # Anti-glissement (Ocyan 17/12 17:15) : ce qui a déjà fait glisser le passage est refusé avant la mise en place.
  f=$(cibles 'roles/*/tasks/*.yml' site.yml)
  if [ -n "$f" ]; then ct test --policy policy/eau $f; fi
  essai roles/ansible_pull/files/suivi_pieces.py
  essai roles/coordination_github/files/questions_ocyan.py
  essai roles/coordination_github/files/appel_mcp.py
  essai roles/ansible_pull/files/roles_a_jouer.py
  # Ocyan 18/12 14:18Z « je veux des vraies preuves » ([F-16]) : une PR qui change du code apporte un test pytest
  # rouge sur main puis vert sur la tête (skills tdd et diagnosing-bugs). Canari d'abord : 6 PR fabriquées.
  essai ci/preuve_rouge_vert.py
  python3 ci/preuve_rouge_vert.py pr  # lit le diff de la PR elle-même
  if doit ci/unite_tour_essai.py 'roles/ansible_pull_tour/*'; then python3 ci/unite_tour_essai.py; fi
  jamais_tout
  # 18/12 : code 2 de la tour, un essai lancé sur le VPS avec un chemin du contrôleur (role_path).
  essai ci/chemins_controleur.py
  f=$(cibles 'roles/*/tasks/*.yml' 'roles/*/handlers/*.yml' 'taches/*.yml' site.yml)
  if [ -n "$f" ]; then python3 ci/chemins_controleur.py $f; fi
  essai roles/production_flux/files/squelette.py
  essai roles/production_flux/files/appels_repetes.py
  # Registre 584, BERTopic (FOCUS point 2) : regroupement des appels répétés sans LLM, essai sans réseau ni BERTopic.
  essai roles/prefect_worker/files/bertopic_groupes.py
  essai roles/hermes_plugins/files/canari/canari_final_kanban.py
  essai roles/passage_litellm/files/preuve_passage.py
  # RAPPELS 4 (Ocyan 17/12 18:53Z) : tant que le rappel est ouvert, le répartiteur kanban de Hermes reste à max_spawn 0.
  if doit docs/RAPPELS.md roles/hermes_config/defaults/main.yml; then
  python3 - <<'PY'
import re,sys
r=open("docs/RAPPELS.md",encoding="utf-8").read()
d=open("roles/hermes_config/defaults/main.yml",encoding="utf-8").read()
m=re.search(r"^  kanban:\n((?:    .*\n)+)", d, re.M)
k={"max_spawn": int(x.group(1))} if m and (x:=re.search(r"^    max_spawn: *(\d+)", m.group(1), re.M)) else {}
ouvert=re.search(r"lancement de sessions par Hermes en pause\.\*\*(?![^\n]*fait le)", r) is not None
if ouvert and k.get("max_spawn") != 0:
    sys.exit("FAUX RAPPELS 4 ouvert mais kanban.max_spawn n'est pas 0")
a=re.search(r"^  approvals:\n    deny:\n((?:      - .*\n)+)", d, re.M)
deny=a.group(1) if a else ""
if ouvert and not ("*claude*--cloud*" in deny and "*claude-tache*lancer*" in deny):
    sys.exit("FAUX RAPPELS 4 ouvert mais approvals.deny ne bloque pas claude --cloud et claude-tache lancer")
print("PAUSE_KANBAN_OK" if ouvert else "PAUSE_KANBAN_LEVEE")
PY
  fi
  # Issue #35 (17/12) : gatus_pointer.sh (fichier du VPS, hors dépôt) poste sur battements_<nom>, sauf la chaîne des Reels.
  # Une sonde que le dépôt pointe par ce pointeur mais déclarée dans un autre group reste rouge à vie (404) : refusée ici.
  if oui_non contient 'gatus_pointer|pointeur|POINTEUR|group: *[A-Za-z0-9_-]+, *token:'; then
  python3 - <<'PY'
import glob,os,re,sys
t=os.environ.get("TOUCHES")
# [R-28] : une faute compte si le fichier changé pointe la sonde ou la déclare ; None = fin de chapitre, tout compte.
touches=None if not t or os.environ.get("COMPLET")=="true" else {l.strip() for l in open(t,encoding="utf-8")}
decl={}
for f in glob.glob("roles/*/templates/*.y*ml.j2")+glob.glob("roles/*/files/*.y*ml"):
    for n,g in re.findall(r"\{name: *([A-Za-z0-9_.-]+), *group: *([A-Za-z0-9_-]+), *token:", open(f,encoding="utf-8").read()):
        decl[n]=(g,f)
sources={v[1] for v in decl.values()}
pointes=set()
for f in glob.glob("roles/*/tasks/*.yml")+glob.glob("roles/*/files/*")+glob.glob("roles/*/templates/*"):
    try: t=open(f,encoding="utf-8").read()
    except (UnicodeDecodeError,IsADirectoryError): continue
    if "gatus_pointer" not in t and "pointeur" not in t.lower() and "POINTEUR" not in t: continue
    if f in sources: continue  # le gabarit qui déclare les sondes ne pointe rien
    if "/api/v1/endpoints/" in t: continue  # ce fichier poste lui-même sur groupe_nom (ex. garde_ghost.py)
    pointes|={n for n in decl if (touches is None or f in touches or decl[n][1] in touches) and re.search(r"[\"' :]%s[\"' ,}]" % re.escape(n), t)}
# group chaine : routé par le pointeur (squelette, group chaine, vert le 17/12 20:56Z). Tout autre group = 404.
faux=sorted("%s (group %s, %s)" % (n,decl[n][0],decl[n][1]) for n in pointes if decl[n][0] not in ("battements","chaine"))
if faux: sys.exit("FAUX sondes pointées par gatus_pointer.sh hors du group battements : "+" ; ".join(faux))
print("POINTEUR_GROUPES_OK %d sondes pointées" % len(pointes))
PY
  fi
  # Chaque règle d'Ocyan a son test (docs/REGLES_TESTS.md, Ocyan 17/12 18:18Z) : une règle sans identifiant ou sans test
  # est refusée ; chaque test statique dont les fichiers ont changé est joué ; chaque échantillon volontairement fautif
  # doit être refusé (quand une règle ou une politique change).
  if doit site.yml; then ct test --policy policy/hermes_vps site.yml; fi
  # Plugins de Hermes (Ocyan 19/12 16:01Z) : catalogue officiel ou pièce maison citée par son issue ; un témoin avec un
  # plugin du palier community doit être refusé.
  if doit roles/hermes_config/defaults/main.yml; then
    ct test --policy policy/hermes_plugins roles/hermes_config/defaults/main.yml
  fi
  if doit 'policy/hermes_plugins/*'; then
    printf 'hermes_plugins_paliers_admis: [official, verified]\nhermes_plugins_actifs:\n  - {nom: temoin, origine: "catalog:community"}\n' > "$d/temoin_plugins.yml"
    if ct test --policy policy/hermes_plugins "$d/temoin_plugins.yml" >/dev/null 2>&1; then
      echo "::error title=échantillon fautif accepté::plugin community passe policy/hermes_plugins : la politique ne teste rien"; return 1
    fi
  fi
  if doit 'docs/*' CLAUDE.md AGENTS.md 'ci/regles/*' 'policy/regles/*' 'policy/docs/*'; then
    python3 ci/regles/regles.py extraire --sortie "$d/regles.json"
    ct test --policy policy/regles "$d/regles.json"
    # Une seule version de chaque règle (Ocyan 19/12 19:10Z, [F-32]) : aucun ancien plafond du VPS dans les documents.
    # [R-28] : seulement les documents changés.
    $A documents "$d/regles.json"
    ct test --policy policy/docs "$d/regles.json"
  fi
  python3 ci/regles/regles.py verifier
  mkdir -p "$d/fautifs"
  if doit 'ci/regles/*' 'policy/*' "${BARRIERE[@]}"; then python3 ci/regles/regles.py fixtures --sortie "$d/fautifs"; fi
  # Graphiti (Ocyan 17/12 18:18Z) : règles de la preuve de travail (fait remplacé relu invalide à la bonne date).
  essai roles/graphiti_tour/files/preuve_graphiti.py
  # Maillage (Issue #37 point d) : aucune adresse publique d'un appareil dans la config, on joint par le nom du maillage.
  f=$(cibles site.yml 'group_vars/*' 'host_vars/*' 'inventory/*' 'nomad/*' 'roles/*')
  if [ -n "$f" ]; then
    python3 ci/maillage_adresses.py --sortie "$d/adresses.json" $f
    ct test --policy policy/maillage "$d/adresses.json"
  fi
  if doit ci/maillage_adresses.py 'policy/maillage/*' "${BARRIERE[@]}"; then
    python3 ci/maillage_adresses.py --sortie "$d/adresses_temoin.json" --fautif "$d/fautifs" ci/echantillons/maillage.yml
    ct test --policy policy/maillage "$d/adresses_temoin.json"
  fi
  local a
  for a in "$d"/fautifs/*.attendu; do if [ -e "$a" ]; then refuse "$a"; fi; done
  return 0
}

unite_rapide() {
  # Faux si l'unité lance site.yml sans le passage rapide ni étiquettes.
  local l ko=0
  while IFS= read -r l; do
    case "$l" in *"site.yml"*) grep -qE -- "-e gitops_passage=rapide|--tags [a-z_]" <<<"$l" || ko=1 ;; esac
  done < <(grep -E -- "ansible-(pull|playbook) " "$1")
  return "$ko"
}

jamais_tout() {
  # Ocyan 18/12 07:53Z : « Plus de relecture de tous les modules. C'est terminé » (docs/RAPPELS.md [R-06]). Rouge si une
  # unité lance site.yml sans « -e gitops_passage=rapide » ni étiquettes (--tags), si « complet » revient comme passage, ou si roles_a_jouer.py
  # peut encore répondre TOUT.
  # Seulement les fichiers changés ([R-28]) ; tous en fin de chapitre.
  local f ko=0 g
  for f in $(cibles 'roles/*/templates/*.service.j2'); do
    unite_rapide "$f" || { echo "::error title=relecture de tous les modules::$f lance site.yml sans -e gitops_passage=rapide ni --tags"; ko=1; }
  done
  g=$(cibles 'roles/*' site.yml 'taches/*')
  if [ -n "$g" ] && grep -nE -- "gitops_passage=complet|P=complet|default\('complet'\)" $g; then
    echo "::error title=relecture de tous les modules::passage complet encore présent"; ko=1
  fi
  if grep -nE -- "return \[\"TOUT\"\]|print\(\"TOUT\"\)" roles/ansible_pull/files/roles_a_jouer.py; then
    echo "::error title=relecture de tous les modules::roles_a_jouer.py peut encore répondre TOUT"; ko=1
  fi
  [ "$ko" = 0 ] && echo JAMAIS_TOUT_OK
  return "$ko"
}

refuse() {
  # Échantillon fautif fabriqué par ci/regles/regles.py fixtures : Conftest doit le refuser avec le message attendu,
  # sinon la politique ne teste rien et la CI est rouge.
  local a="$1" pol att f sortie
  pol=$(sed -n 1p "$a"); att=$(sed -n 2p "$a")
  f=$(find "$(dirname "$a")" -maxdepth 1 -name "$(basename "${a%.attendu}").*" ! -name '*.attendu')
  if sortie=$("$d/conftest" test --policy "$pol" "$f" 2>&1); then
    echo "::error title=échantillon fautif accepté::$(basename "$f") passe $pol : la politique ne teste rien"; return 1
  fi
  if ! grep -qF -- "$att" <<<"$sortie"; then
    echo "::error title=échantillon fautif::$(basename "$f") refusé sans le message attendu « $att »"; echo "$sortie"; return 1
  fi
  echo "ATTRAPÉ  $(basename "$f") par $pol : $att"
}

budget_bascule() {
  # 17/12 : bascule_quota a pris 97,9 % de la semaine Ghost le 16/12. Rouge si le vrai binaire agentgateway, avec les
  # budgets de roles/bascule_glm/defaults/main.yml, laisse passer bascule_quota au-delà de sa part ou bloque la production.
  curl -sSfL --retry 4 -o "$d/agentgateway" \
    "https://github.com/agentgateway/agentgateway/releases/download/${AGENTGATEWAY_VERSION}/agentgateway-linux-amd64"
  echo "${AGENTGATEWAY_SHA256}  $d/agentgateway" | sha256sum -c -
  chmod +x "$d/agentgateway"
  python3 roles/bascule_glm/files/budget_passerelle.py preuve \
    --reglages roles/bascule_glm/defaults/main.yml --binaire "$d/agentgateway"
  GARDE_PLAFOND_JOUR_JETONS=$(sed -n 's/^bascule_glm_plafond_jour_jetons: //p' roles/bascule_glm/defaults/main.yml) \
  GARDE_COUPURE_SEMAINE_PCT=$(sed -n 's/^bascule_glm_coupure_semaine_pct: //p' roles/bascule_glm/defaults/main.yml) \
    python3 roles/bascule_glm/files/garde_ghost.py essai-regles --sortie "$d/essai_regles.txt"
  # Squelette 17/12 : la voie de Hermes suit la garde (Ghost coupé = voie claude), sinon 3 appels refusés par minute.
  mkdir -p "$d/racine/etat"
  BASCULE_RACINE="$d/racine" python3 roles/bascule_glm/files/bascule_glm.py essai
}

promtool() {
  # Règles d'alerte anti-glissement testées par promtool (outil officiel de Prometheus), avant toute machine.
  # [R-28] (Ocyan 20/12 18:39Z) : seulement les règles dont la source a changé et les tests qui les lisent ou qui ont
  # changé eux-mêmes (plan de ci/a_verifier.py) ; tout en fin de chapitre.
  local P_VERITE P_NIVEAUX P_SLOTH P_TESTS
  eval "$($A promtool)"
  if [ "$P_VERITE$P_NIVEAUX" = 00 ] && [ -z "$P_SLOTH$P_TESTS" ]; then echo "PROMTOOL rien à vérifier"; return 0; fi
  local f="prometheus-${PROMETHEUS_VERSION}.linux-amd64.tar.gz"
  local base="https://github.com/prometheus/prometheus/releases/download/v${PROMETHEUS_VERSION}"
  curl -sSfL --retry 4 -o "$d/$f" "$base/$f"
  curl -sSfL --retry 4 -o "$d/sha256sums.txt" "$base/sha256sums.txt"
  (cd "$d" && grep " $f$" sha256sums.txt | sha256sum -c -)
  tar -xzf "$d/$f" -C "$d" --strip-components=1 "prometheus-${PROMETHEUS_VERSION}.linux-amd64/promtool"
  if [ "$P_VERITE" = 1 ]; then
    python3 -c "import jinja2,sys;sys.stdout.write(jinja2.Template(open('roles/verite/templates/regles_verite.yml.j2').read()).render())" \
      > /tmp/regles_verite.yml
    "$d/promtool" check rules /tmp/regles_verite.yml
  fi
  if [ "$P_NIVEAUX" = 1 ]; then
    # Charte v2 (issue #238) : règles des niveaux rendues depuis les fiches (comme Ansible : trim_blocks), vérifiées,
    # puis testées (outils/tests_prometheus/niveaux.yml : modules 20 et 290, illisible, remontée, descente). Seulement
    # les fiches changées, et celles que ce test cite quand il joue ([R-28], issue #697).
    $A fiches_niveaux "$d/fiches_niveaux.json"
    python3 -c "import json,jinja2,sys;sys.stdout.write(jinja2.Environment(trim_blocks=True).from_string(open('roles/verite/templates/regles_niveaux.yml.j2').read()).render(verite_fiches=json.load(open(sys.argv[1]))['modules']))" "$d/fiches_niveaux.json" \
      > /tmp/regles_niveaux.yml
    "$d/promtool" check rules /tmp/regles_niveaux.yml
  fi
  if [ -n "$P_SLOTH" ]; then
    # Sloth natif (oui d'Ocyan 18/12 18:13Z) : objectifs changés validés, compilés avec leurs alertes page et ticket,
    # règles vérifiées par promtool.
    local sv sb noms
    sv=$(python3 -c "import yaml;print(yaml.safe_load(open('roles/verite/defaults/main.yml'))['sloth_version'])")
    sb="https://github.com/slok/sloth/releases/download/${sv}"
    curl -sSfL --retry 4 -o "$d/sloth-linux-amd64" "$sb/sloth-linux-amd64"
    curl -sSfL --retry 4 -o "$d/sloth-checksums.txt" "$sb/checksums.txt"
    (cd "$d" && grep " sloth-linux-amd64$" sloth-checksums.txt | sha256sum -c -)
    chmod +x "$d/sloth-linux-amd64"
    noms=$(for s in $P_SLOTH; do basename "$s" .yaml; done | sed 's/[.]/[.]/g' | paste -sd'|')
    "$d/sloth-linux-amd64" validate --no-log -i slo -n "(^|/)($noms)\.yaml$"
    rm -rf /tmp/regles_sloth && mkdir -p /tmp/regles_sloth
    "$d/sloth-linux-amd64" generate --no-log -i slo -n "(^|/)($noms)\.yaml$" -o /tmp/regles_sloth
    "$d/promtool" check rules /tmp/regles_sloth/*.yaml
  fi
  if [ -n "$P_TESTS" ]; then "$d/promtool" test rules $P_TESTS; fi
  if doit "${BARRIERE[@]}"; then
    # promtool changé de version ou de façon d'être appelé : la bonne règle passe, l'attente fausse est refusée.
    passe "promtool test rules" "$d/promtool" test rules ci/echantillons/promtool/bon_test.yml
    casse "promtool test rules" "got:" "$d/promtool" test rules ci/echantillons/promtool/fautif_test.yml
    casse "promtool check rules" "could not parse expression" "$d/promtool" check rules ci/echantillons/promtool/fautif_regles.yml
  fi
}

passe() {
  # passe NOM COMMANDE... : le bon échantillon doit être accepté.
  local n="$1" s; shift
  if s=$("$@" 2>&1); then echo "ACCEPTÉ  $n : bon échantillon"; return 0; fi
  echo "::error title=bon échantillon refusé::$n"; echo "$s"; return 1
}

casse() {
  # casse NOM TEXTE COMMANDE... : l'échantillon fautif doit être refusé, pour la raison attendue.
  local n="$1" att="$2" s; shift 2
  if s=$("$@" 2>&1); then echo "::error title=échantillon fautif accepté::$n ne vérifie rien"; return 1; fi
  if ! grep -qF -- "$att" <<<"$s"; then
    echo "::error title=échantillon fautif::$n refusé sans la raison attendue « $att »"; echo "$s"; return 1
  fi
  echo "ATTRAPÉ  $n : $att"
}

echantillons() {
  # [R-28] (Ocyan 21/12 « je veux plus de relecture complète de rien », issue #697) : un vérificateur changé se teste
  # sur de petits échantillons fixes, un bon qui passe et un fautif refusé, jamais sur tout le dépôt.
  local p
  # Politiques : tests unitaires officiels de Conftest (« conftest verify », fichiers *_test.rego).
  for p in policy/*/; do
    p="${p%/}"
    if doit "$p/*" "${BARRIERE[@]}"; then ct verify --policy "$p"; fi
  done
  if doit "${BARRIERE[@]}"; then
    passe "unité d'ansible-pull" unite_rapide ci/echantillons/unite_bon.service
    if unite_rapide ci/echantillons/unite_fautif.service; then
      echo "::error title=échantillon fautif accepté::une unité qui lance tout site.yml passe"; return 1
    fi
  fi
  # ansible-lint et la syntaxe d'Ansible : config, collections ou version changées. Copiés hors du dépôt pour que
  # la grosse vérification de fin de chapitre ne lise pas l'échantillon fautif.
  if doit .ansible-lint requirements.yml ansible.cfg "${BARRIERE[@]}"; then
    mkdir -p "$d/lint"
    cp ci/echantillons/ansible/*.yml "$d/lint/"
    passe "ansible-lint" ansible-lint --offline -c "$PWD/.ansible-lint" --project-dir "$d/lint" --profile production "$d/lint/bon.yml"
    casse "ansible-lint" "risky-file-permissions" ansible-lint --offline -c "$PWD/.ansible-lint" --project-dir "$d/lint" --profile production "$d/lint/fautif.yml"
    passe "syntaxe d'Ansible" ansible-playbook --syntax-check "$d/lint/bon.yml"
    casse "syntaxe d'Ansible" "couldn't resolve module/action" ansible-playbook --syntax-check "$d/lint/syntaxe_fautive.yml"
  fi
}

case "${1:-}" in
  conftest|budget_bascule|promtool|echantillons) "$1" ;;
  *) echo "usage : $0 conftest|budget_bascule|promtool|echantillons" >&2; exit 2 ;;
esac
