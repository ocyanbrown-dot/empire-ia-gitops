## 30/12 : #337 RSSHub — service officiel + sonde de travail datée, de DÉCIDÉ (1) à EN SERVICE (FOCUS point 6)

RSSHub (#337, DIYgod/RSSHub, « des flux pour les sites qui n'en ont pas ») était à DÉCIDÉ (niveau 1) : rien n'était
déployé, et sa fiche portait `sli_requete: "sonde à poser …"` (plafond 4.0). On le met EN SERVICE avec une vraie preuve
métier (entrée → sortie), aucune pièce maison de module, aucun jeton d'Ocyan.

**Correction de racine (recon 30/12).** La fiche proposait de sonder la route `/github/trending`. Vérification sur les
sources amont (docs.rsshub.app, `lib/routes/github/trending.tsx`, `lib/views/rss.tsx`) : cette route (1) EXIGE
`GITHUB_ACCESS_TOKEN` (sinon `ConfigNotFoundError`, zéro élément) et (2) n'émet AUCUN `<pubDate>` par élément — seul le
`<lastBuildDate>` du canal, toujours égal à l'heure de génération. « au moins 1 élément daté de moins de 24 h » n'y est
donc **pas mesurable**, et il faudrait un jeton. On corrige la sonde vers la route **`/hackernews`**, anonyme
(`requireConfig:false`) et qui date chaque élément (parseDate sur l'heure de soumission) : la barre « < 24 h » est
**gardée** (correction, pas affaiblissement) et devient mesurable sans jeton. Les tendances GitHub restent disponibles
pour Horizon dès qu'Ocyan pose un `GITHUB_ACCESS_TOKEN` (noté dans la fiche) ; la preuve d'EN SERVICE ne dépend pas de ce
jeton.

**Pièces (tout officiel ; une seule pièce de mesure, justifiée) :**
1. `nomad/jobs/rsshub.nomad.hcl` — l'image officielle `diygod/rsshub` (non-navigateur, empreinte amd64 figée) sur la
   tour, réseau host lié à 127.0.0.1:1200, cache **mémoire** intégré (aucun Redis), santé `/healthz`. Soumis seul par le
   play « Jobs Nomad ».
2. `nomad/jobs/rsshub-flux.nomad.hcl` — job cadencé (batch périodique, toutes les 30 min, tour) qui lit `/hackernews` et
   pousse le battement Gatus `modules_rsshub-flux` : vert seulement si un élément est daté de moins de 24 h.
3. `roles/verite/files/rsshub_flux.py` (+ `tests/test_rsshub_flux.py`) — la sonde : bibliothèque standard seule, lit le
   flux, mesure la fraîcheur, pousse à Gatus. Inscrite dans `ci/regles/pieces_depot.txt` car c'est une pièce de **mesure**
   (comme `gatus_fonctions.py`), pas un module maison : aucun module officiel ne mesure « un élément de ce flux a-t-il
   moins de 24 h » (Gatus ne sait pas comparer des dates ; RSSHub n'expose pas cette métrique).
4. `taches/rsshub_flux_jeton.yml` + `site.yml` (play « Jobs Nomad ») — posent le script et le jeton Gatus dans la
   variable Nomad `nomad/jobs/rsshub-flux` (le gabarit d'un job ne lit aucun fichier de l'hôte, #11902).
5. `roles/gatus_preuves/templates/56-modules.yaml.j2` — external-endpoint `rsshub-flux` (groupe `modules`, battement
   dead-man 75 min).
6. `slo/rsshub.yaml` — objectif Sloth natif `rsshub-travail` (99 %) sur la part du temps où `rsshub-flux` est vert.
7. `docs/SLO_MODULES.json` #337 — `sli_requete` passe de « sonde à poser … » à l'énoncé en direct (route corrigée) ;
   `preuve.travail` passe de `a_poser` à `{"sloth": [["rsshub", "rsshub-travail"]]}` ; note sur le jeton GitHub.
8. `roles/verite/defaults/main.yml` — `rsshub` ajouté à `verite_slo` (sinon `slo/rsshub.yaml` est élagué avant compilation).

**Preuve rouge-vert ([F-16]) :** `tests/test_rsshub_flux.py` échoue sur main (script absent) et passe ici ; il vérifie
la logique de fraîcheur (élément récent → vert, tout trop vieux → rouge, aucun élément daté → rouge), pas un `/health`.

**Module cadencé à canari `sans_objet`** : la charte n'exige pas de canari (template L95/L103), donc 4.5 = 4.5t seul, puis
5 au palier 1 h de la charte v2 (#953). **Réversible** : retirer ces pièces → `slo/rsshub.yaml` élagué, jobs non soumis
→ 4.5t absent → retour à DÉCIDÉ, aucun autre service touché (RSSHub est neuf, isolé sur la tour).
