## 23/12 : #39 WireGuard — canari + SLI véridiques, flip 4.0 → 4.5 (FOCUS point 6 ; issues #385, #748)

- Suite du câblage `preuve.travail` (#750). Après ce câblage, #39 restait bloqué à 4.0 à cause de DEUX champs de
  la fiche encore en placeholder, vérifiés live sur la tour (100.64.0.2:9095) :
  1. `preuve.canari = {"a_poser": "..."}` → condition (c) du template `regles_niveaux.yml.j2` jamais satisfaite
     (type=secours exige `canari.promql`). Pas de canari = pas de niveau 4.5/5.
  2. `sli_requete` commençait par « sonde à poser : … » → condition (b) (champs `requis` complets) bloquée à tort,
     ALORS QUE la sonde est **live et verte** : `gatus_results_endpoint_success{name="wireguard-secours"} = 1`
     (12789 échantillons/7j, `min_over_time[24h] = 1`). Champ périmé, pas un vrai trou.
- Correctif (additif, réversible, seulement `docs/SLO_MODULES.json` fiche #39) :
  - `preuve.canari = {"promql": "count((min_over_time(gatus_results_endpoint_success{name=\"wireguard-secours\"}[1d]) == 1))", "source": "count(gatus_results_endpoint_success{name=\"wireguard-secours\"})", "copies": 1}`.
    Honnête, pas inventé : la sonde Gatus `wireguard-secours` force, depuis le VPS, une connexion TCP au port SSH de la
    tour par son adresse de **secours** `10.77.0.5:22` (hors Headscale). `min_over_time([1d])==1` prouve que le tunnel
    de secours a réellement acheminé du trafic bout-en-bout chaque minute des 24 h = l'intention exacte du canari de la
    fiche. Précédent : #9 gitleaks a SLI==canari.
  - `sli_requete` réécrit sur la métrique live réelle (la sonde TCP de secours), sans « sonde à poser ».
- Diff chirurgical : round-trip JSON vérifié identique à vide ; seuls les 2 champs de la fiche #39 changent.
- Déploiement = re-render CHIRURGICAL du seul template verite (`regles_niveaux.yml.j2`) sur la tour + reload Prometheus
  (patch `--fuzz=3` du `niveaux.yml` déployé pour préserver la dérive live ; promtool SUCCESS 1913 règles ; reload 200).
  Ne touche NI Nomad NI Hermes NI les portables NI les minuteries ; ne dégèle PAS le reconciliateur (#714).
- Vérifié live après reload : `empire:module:niveau{numero="39"} = 4.5` ; preuves 2/3/4/4.5t/4.5/5c/5t/5 toutes = 1.
  Montera seul à 5 (EN SERVICE) quand `empire:preuve:stable{numero="39"}` aura tenu la fenêtre de remontée (budget 30 j).
- Refs #385, #748.
