## 24/12 : flip module 14 Tailscale — vraie sonde posée + objectif Sloth (FOCUS point 6, module EN SERVICE)

Le module 14 (client Tailscale du maillage posé en code) était à **1.0** : la fiche pointait vers une sonde
`tailscale-client-code` « à poser » qui n'existait pas (0 série), `preuve.travail = a_poser`, service absent de
`verite_slo`. Le vrai travail est prouvé LIVE le 24/12 : VPS (100.64.0.1) ET tour (100.64.0.2) ont un client
`BackendState=Running` branché sur notre Headscale (`ControlURL=http://10.77.0.1:8080`).

On pose la vraie sonde et on câble l'objectif :

- **`roles/gatus_preuves/templates/preuves.sh.j2`** : nouveau bloc qui pousse le battement `tailscale-client-code`
  seulement si le VPS (local) ET la tour (`ssh tour`) rendent `BackendState=Running` ET un `ControlURL` branché sur
  notre Headscale. **Correctif vs l'ébauche du lot** : l'ébauche cherchait `hs.n4yc0.digital`, mais les deux machines
  publient en réalité `10.77.0.1:8080` → la sonde serait restée rouge. Le bloc accepte les deux formes (interne et
  nom public). Logique testée LIVE de bout en bout = VERT avant d'écrire (rien d'inventé).
- **`roles/gatus_preuves/templates/50-lot9b.yaml.j2`** : external-endpoint `tailscale-client-code`, groupe
  `battements`, fenêtre 75 min (comme la fiche).
- **`slo/tailscale.yaml`** (nouveau) : objectif Sloth `tailscale/tailscale-client-code` (SLI = part du temps où le
  battement est vert).
- **`roles/verite/defaults/main.yml`** : `tailscale` ajouté à `verite_slo` (sinon élagué).
- **`docs/SLO_MODULES.json`** module 14 : `sli_requete` et `sonde_slo` décrivent la vraie sonde ; `preuve.travail`
  câblé sur l'objectif Sloth (canari `sans_objet` : module cadencé, inchangé).

- Comportement : aucun fichier `.py` touché ; gabarits de sonde + objectif déclaratif + données JSON. La sonde est
  nouvelle et véridique (testée live), pas une case cochée à vide.
- Déploiement : tags `gatus_preuves` (pose la sonde + le script) puis `verite` (Sloth + niveaux), puis un battement
  (≤15 min) avant que le niveau monte à 4.5.
- Refs #748. Une sonde fantôme de plus remplacée par une sonde réelle qui mesure la vérité.
