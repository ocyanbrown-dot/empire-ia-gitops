## 02/01 : right-size CPU tour, libère le mur de réservations CPU qui bloque les placements (FOCUS point 6)

Après le right-size mémoire (#1137/#1138), la tour reste saturée côté CPU : 12182/12240 MHz réservés
(99,5 %). Le build de l'image shopify-mcp (épinglé class=calcul = la tour) ne peut pas se placer
(« Dimension cpu exhausted »), ce qui bloque la bascule shopify et la vague ARGENT (FOCUS point 6 :
chapitre terminé = TOUS les modules EN SERVICE). Le CPU Nomad est COMPRESSIBLE : baisser une
réservation ne tue rien (au pire un ralentissement sous contention), contrairement à la mémoire.
On baisse trois réservations CPU gonflées sur des jobs légers / non critiques :

- node-exporter : `cpu` 600 → 150 MHz sur ses groupes lourds (exportateur Go, usage trivial <50 MHz réel ; léger sur toutes les classes).
- cadvisor : `cpu` 400 → 200 MHz (groupe tour ; scrape conteneurs).
- backstage (tâche backstage) : `cpu` 1000 → 500 MHz (Node, burst via parts).

Libère ~1150 MHz sur la tour → le build image shopify-mcp en file se place, puis la bascule.
verite-prometheus (critique, source de mesure), stackstorm, langfuse et restic (copie en cours)
NON touchés. Réversible. Refs #967.
