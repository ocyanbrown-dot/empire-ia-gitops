## 31/12 : #48 registre-coherence — lit le registre DÉPLOYÉ, plus le checkout de dev (FOCUS point 6)

[F-06] : #48 est le méta-module de la vérité système — il compte « combien de modules ne sont PAS EN SERVICE »
(la boucle box-checking = la mission). Il était épinglé **DEGRADE 4.0** par un écart fantôme, donc le compteur de
cohérence registre↔live mentait.

**Cause-racine (mesurée en direct)** : le job Nomad `registre-coherence` codait en dur
`REGISTRE = "/home/godadmin/empire-ia-gitops/docs/SLO_MODULES.json"` — le **checkout de développement**. Or ce checkout
sert à créer des worktrees (CLAUDE.md) : il est sur une branche quelconque, en retard, et **diverge** (HEAD n'est pas un
ancêtre d'origin/main, + arbre sale). Le live (`empire:module:niveau`) est, lui, généré par le réconciliateur depuis
son clone `~/.cache/empire-ia-gitops-tour` (branche `valide` = origin/main). Les deux divergeaient sur #395 (yt-dlp) →
#395 comptait comme **orphelin** → `empire_registre_ecart{machine="tour"}=1` en continu →
`slo:sli_error:ratio_rate1h{sloth_service="registre"}=1` (100 %) → #48 DEGRADE 4.0.
Vérifié live : écart depuis le clone du réconciliateur = 0 ; depuis le checkout de dev = 1.

**Correctif** : `REGISTRE` pointe désormais le **clone du réconciliateur** (`~/.cache/empire-ia-gitops-tour/docs/SLO_MODULES.json`,
la vérité déployée), exactement comme `nomad/jobs/derive-nomad.nomad.hcl` (`REPO = ~/.cache/empire-ia-gitops-tour/...`).
Le commentaire du job est aligné. Le script reste **non destructeur** (`sys.exit(0)` si lecture impossible : garde le
dernier bon relevé), donc un pull en cours du réconciliateur n'écrase rien.

**Preuve** : test rouge-vert `tests/test_registre_coherence_source.py` (verrouille l'invariant : lit le clone déployé,
jamais le checkout de dev). À témoigner après déploiement : `empire_registre_ecart{machine="tour"}` → 0 ;
`slo:sli_error:ratio_rate1h{sloth_service="registre"}` → 0 ; #48 monte 4.0 → 4.5 puis 5. Le correctif rend aussi la
sonde **robuste** à toute dérive future du checkout de dev.

Auto-déployé par le réconciliateur (le `.nomad.hcl` change → play « Jobs Nomad » resoumet le job). Réversible :
re-pointer le chemin. Aucune donnée touchée, aucun TABOU.

Refs #398
