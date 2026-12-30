## 30/12 : #278 Scrapling en service — collecte web en Markdown pour l'expertise (FOCUS point 6)

Scrapling (D4Vinci/Scrapling, BSD-3) amené de niveau 1 à EN SERVICE avec vraie logique métier prouvée :
une adresse donne une page rendue en Markdown non vide portant le bon titre — la matière première que les
LLM (Horizon, l'expertise) consomment pour les sites sans flux.

- **Moteur** : le venv officiel scrapling de la tour (rôle `outils_utilisateur`, déjà activé par
  `scrapling_ici: true`), complété par `markdownify` (requis par `page.markdown()`, absent de l'extra
  `[fetchers]`). Fetcher curl_cffi = HTTP pur, **aucun navigateur** (mode anti-robot éteint, Ocyan 16/12) ;
  `scrapling install` n'est jamais lancé.
- **Sonde de travail** : job Nomad raw_exec `canari-scrapling` (toutes les 6 h, heure de Toronto, tour,
  `user=godadmin`). Il récupère la page canari `example.com` (RFC 2606, statique, stable depuis 10+ ans),
  en tire le `<title>` et le Markdown via Scrapling, et ne pousse le battement Gatus `canari-scrapling` en
  vert que si le titre contient « Example Domain » ET le Markdown est non vide ; sinon rouge avec la raison.
  Script `roles/verite/files/scrapling_canari.py` (logique `rendu_ok` testée red/green,
  `tests/test_scrapling_canari.py`), script + jeton Gatus posés dans la variable Nomad du job par
  `taches/scrapling_canari_jeton.yml`.
- **SLO** : `slo/scrapling.yaml` (`scrapling/scrapling-travail`, part du temps où le canari est vert),
  déclaré dans `verite_slo`. Fiche `docs/SLO_MODULES.json` #278 : `sli_requete` passé de « sonde à poser »
  à la sonde vivante (lève le plafond 4.0), `preuve.travail` branchée sur le SLO Sloth.
- **Fenêtre 26 h** (fiche) : endpoint externe Gatus `canari-scrapling` en dead-man 26 h.

Réversible : un job Nomad + un script + une ligne de venv ; aucun service permanent, aucune donnée touchée.
