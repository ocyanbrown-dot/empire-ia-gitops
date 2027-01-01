## 01/01 : #48 — détecter la dérive de référence silencieuse (sélecteur mort, classe #348/Prefect) — FOCUS point 6 [F-06]

[F-06] : #48 est le méta-module de la vérité système. Une vérité qui ment silencieusement est pire qu'un trou visible.
Le bug Prefect #19/#348 (corrigé par #1060) était un cas d'une **classe** : après un découplage (#1027), une fiche
garde dans le champ `source` d'un bloc de preuve un **sélecteur périmé** (ex `http://127.0.0.1:4200/api/health`). La
preuve devient ILLISIBLE (charte règle 3 : série absente ne monte ni ne tombe), le module **garde** son niveau,
`ModuleDescend` ne part PAS, **aucune alerte** — personne ne le voit. C'est le 3e pilier manquant de l'auto-guérison :
la détection existait au niveau MODULE (#48 registre-coherence : oubliés/orphelins) mais **pas** au niveau RÉFÉRENCE.

**Ce que ça ajoute (jumeau de registre-coherence / #872 derive-nomad — SIGNALE, ne force rien) :**
- `nomad/jobs/derive-reference.nomad.hcl` : job périodique (tour, 15 min, raw_exec root, non destructeur, lit le clone
  du réconciliateur = vérité déployée, **même invariant verrouillé** que registre-coherence). Pour chaque fiche décidée
  non retirée, chaque bloc de preuve gaté (installe/démarre/répond/canari) citant une `source`, il évalue la source
  **sur une fenêtre** (`count_over_time((SOURCE)[6h:10m])`, jamais à l'instant T). Une source **morte** (aucune série sur
  toute la fenêtre) n'est signalée que si le module **tient déjà** le palier que ce bloc garde (installe≥2, démarre≥3,
  répond≥4, canari≥4.5). Écrit `empire_reference_morte{numero,niveau}`, `empire_reference_mortes`, `empire_reference_rc`
  et la fraîcheur dans le textfile node_exporter de la tour.
- **Pourquoi la fenêtre, pas l'instant** (cause-racine mesurée le 01/01) : une sonde instantanée confond « sélecteur
  mort » (vraie dérive) et « série réelle momentanément périmée » (canari à faible cadence, gatus VPS stale). En direct :
  instantané = **313 fausses mortes**, fenêtre 6 h = **0**. Le gating par palier écarte en plus les 312 sources mortes de
  modules **pas encore bâtis** (niveau 1), qui sont normales. Reste le seul vrai signal : la classe silencieuse.
- `slo/registre.yaml` : 2e objectif `registre-reference` = `rc==0 ET frais(<75 min) ET empire_reference_mortes==0`,
  l'équivalent-référence de l'écart nul de registre-coherence. **Objectif séparé** : il n'entre pas dans le calcul de
  niveau de la fiche 48 (qui épingle `registre-coherence`) — il signale la dérive **sans forcer** de descente.
- `roles/verite/templates/regles_verite.yml.j2` : alertes `ReferenceMorte` (ticket, par numéro/niveau, gardée sur la
  fraîcheur) et `ReferenceReleveMuet` (avertir). Brise le silence de la classe #348 (gauge muette → alerte).

**Preuve** : test rouge-vert `tests/test_derive_reference.py` (extrait la logique embarquée = source unique ; vérifie que
le cas Prefect est attrapé, que la série vivante-mais-périmée `conftest-temoin` ne l'est PAS, et que le module non bâti
ne l'est pas non plus). Vérifié live après #1060 : **0 dérive** ; l'ancienne adresse Prefect `127.0.0.1:4200` est bien
MORTE sur 6 h (aurait été attrapée), la nouvelle `100.64.0.2:4200` VIVANTE. À témoigner après déploiement :
`empire_reference_rc{machine="tour"}` → 0, `empire_reference_mortes{machine="tour"}` → 0,
`slo:sli_error:ratio_rate1h{sloth_service="registre",sloth_slo="registre-reference"}` lisible.

Auto-déployé par le réconciliateur (le `.nomad.hcl` neuf → play « Jobs Nomad » le soumet ; le SLO neuf → Sloth le charge).
Réversible : retirer le job, le 2e objectif et les deux alertes. Aucune donnée touchée, aucun TABOU, aucun test affaibli.

Refs #1071
