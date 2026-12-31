## 31/12 : #180 librosa — SLO enregistré dans verite_slo (FOCUS point 5)

Suite directe de #987. En témoignant #180 j'ai trouvé la cause-racine qui bloquait le module à **niveau 4** : son
objectif `slo/librosa.yaml` n'était **pas compilé** par Sloth, donc `sloth_slo_info{sloth_service="librosa"}` absent,
donc la composante *travail* (4.5t) retombait à 4.0.

**Cause-racine** : le rôle `verite` copie tout `slo/` vers `~/.config/verite/slo/`, **puis** supprime (tâche
« Objectif retiré du dépôt retiré aussi de la tour ») tout fichier dont le nom n'est **pas** dans la liste
`verite_slo` (roles/verite/defaults/main.yml). `librosa` n'y était pas → `slo/librosa.yaml` était effacé avant
`sloth generate` → aucune règle librosa, et le compte fichiers (97, avec librosa) ≠ services compilés faisait passer
la sonde Gatus `slo-sloth-specs` (fiche 355) au **rouge** (mesuré : `gatus_results_endpoint_success{name="slo-sloth-specs"}=0`).

**Correctif** : `librosa` ajouté à `verite_slo`, à côté des autres modules canari (scrapling, yt-dlp, montage-mpt).
Le fichier est désormais conservé, compilé par Sloth, et le compte se réconcilie. `slo/librosa.yaml` lui-même est
inchangé (déjà livré par #987).

Effets : (1) `slo-sloth-specs` repasse vert ; (2) `sloth_slo_info{sloth_service="librosa"}` apparaît, la composante
travail de #180 devient lisible, le niveau monte seul vers EN SERVICE comme scrapling/yt-dlp/montage-mpt.

Réversible : une entrée de liste.

Refs #351
