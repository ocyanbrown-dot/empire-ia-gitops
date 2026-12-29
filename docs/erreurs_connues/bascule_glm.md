# Erreurs connues : rôle bascule_glm

Base d'erreurs connues, [R-15]. Écrite le 19/12 05:40Z (issue #219) quand Molecule a rejoué le lot glm seul. Sources :
journal de la CI de la PR 262 (Molecule, lot glm), documentation d'ansible.builtin.copy (le dossier de destination doit
exister).

| # | panne connue | cause | versions touchées | nous touche ? (oui ou non, pourquoi) | gravité | probabilité | difficulté à la voir venir | réglage posé avant l'installation | test rouge qui la détecte | source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | « Destination directory .../.config/systemd/user does not exist » | le rôle écrit ses unités sans créer leur dossier ; un rôle d'un autre lot le créait avant lui | toutes | oui : lot glm seul en CI le 19/12 | 3 | 2 | 3 | le rôle crée le dossier des unités lui-même | tests/test_molecule_parallele.py | journal de la CI, PR 262 |
| 2 | Un secret d'agentgateway (en-tête Langfuse, clé de Ghost) recopié en clair dans etat/, lisible au connecteur | la copie de config_prod.yaml faite pour la mettre en dépôt (issue #49) | toutes | oui : le connecteur lit etat/ (gitleaks le refuse alors en entier) | 3 | 2 | 2 | masques bascule_glm_ag_masques appliqués avant l'écriture, motifs sur une seule ligne (un \s* avalait le retour de ligne et masquait la clé suivante) | tests/test_porte_glm_retraits.py | notre installation |
| 3 | Pièce retirée par Git mais encore lancée sur le VPS | Ansible ne supprime pas une copie que le dépôt ne livre plus | toutes | oui : pret_7h.py et diag_chaine.py, 19/12 | 2 | 3 | 2 | tâche file state absent sur bascule_glm_pieces_retirees | tests/test_porte_glm_retraits.py | doc ansible.builtin.copy |
| 4 | canari-budget-bascule rouge sur « EOF », module 121 au niveau 2 | la sonde passait toutes les 10 min, au moment où agentgateway ferme la connexion HTTP/1 inactive (http1_idle_timeout, 10 min par défaut) ; Gatus réutilise la connexion et ne rejoue pas un POST | agentgateway 1.8.1 | oui : 29/12 03:51:02Z, 3 échecs en 7 jours | 2 | 3 | 3 | sonde toutes les 5 min | tests/test_canari_bascule_intervalle.py | agentgateway, crates/agentgateway/src/lib.rs |
