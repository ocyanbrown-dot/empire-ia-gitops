## 01/01 : #388 HolmesGPT — fiche complète + canari métier + SLO (anti-glissement couche 3, FOCUS point 6)

HolmesGPT (robusta-dev/holmesgpt), enquêteur SRE-IA, amené de niveau 1 (fiche « à définir », rôle
`holmes_garde` « approuvé, fiche à écrire ») à une fiche de la charte complète avec une VRAIE logique
métier mesurée en continu, et le trou « illisible silencieux » bouché. Toujours **GLM flash via le proxy
LiteLLM du VPS, jamais l'abonnement Claude** (ToS d'Anthropic).

- **Canari = vraie entrée → vraie sortie, prouvée en continu** : à chaque passage d'ansible-pull sur le VPS,
  HolmesGPT enquête l'alerte témoin **Watchdog** (toujours active dans l'Alertmanager de la tour, exprès ;
  jamais une vraie panne — elle est dans `holmes_garde_alertes_ignorees`) et doit rendre un diagnostic non
  vide. Pas besoin d'attendre une panne réelle. CLI officielle `holmes investigate alertmanager` seulement,
  aucun script maison (`roles/holmes_garde/tasks/main.yml`).
- **Fin du « illisible silencieux »** : le rôle écrivait un diagnostic dans un `.txt` mais n'émettait
  **aucune** série Prometheus (module 388 = 0 mesure = illisible muet). Le canari écrit maintenant
  `empire_holmes_canari_rc` / `_octets` / `_ok` / `_horodatage` dans le collecteur textfile de node_exporter
  (`empire_holmes.prom`, pré-créé à l'utilisateur par le rôle `node_exporter`) + le diagnostic en clair dans
  `etat/garde_derive_holmes_canari.txt` (on voit POURQUOI une enquête rate).
- **SLO** : `slo/holmesgpt.yaml` (`holmesgpt/holmesgpt-enquete`, objectif 99.0 comme trivy/trufflehog/falco) —
  part du temps où HolmesGPT rend un diagnostic non vide (rc 0 ET octets > 0) et frais (< 90 min). Déclaré
  dans `verite_slo` (sonde Gatus `slo-holmesgpt` auto-générée). Vérificateur = Prometheus de la tour lisant
  node_exporter du VPS, jamais HolmesGPT lui-même.
- **Fiche `docs/SLO_MODULES.json` #388** écrite en entier (13 champs réels, plus « à définir ») :
  `decision` → `décidé`, `type` garde, `sli_requete` décrit la sonde vivante (lève le plafond 4.0),
  `preuve` branchée (installe/démarre/répond sur `empire_holmes_canari_*`, travail sur le SLO Sloth, canari
  5c sur `empire_holmes_canari_ok`). Connu : `docs/erreurs_connues/holmes_garde.md` (trou comblé).

Niveau réellement atteint, honnête : **DÉCIDÉ / ILLISIBLE** en live (module 388 n'a encore aucune série ;
rien n'est déployé, et l'enquête produit un diagnostic vide — voir ci-dessous). Ce qui manque pour EN
SERVICE, après fusion et déploiement ansible-pull : (1) node_exporter pré-crée `empire_holmes.prom` et le
canari l'alimente ; (2) trouver pourquoi `holmes investigate` rend un fichier vide (`journalctl --user -u
holmes-garde@*.service` sur le VPS — docker/proxy/config ; non diagnosticable depuis un nœud de CI) ;
(3) une enquête réussie → le canari passe au vert → montée automatique par la charte.

Réversible : configuration Ansible + une sonde + une entrée de liste ; aucun service permanent nouveau,
aucune donnée touchée. Limite notée : quota GLM de Ghost épuisé = aucune enquête (rare, ≈ 11 % de la
semaine) ; exclusion quota du SLO à affiner plus tard.
