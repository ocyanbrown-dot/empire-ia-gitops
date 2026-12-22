## 22/12 16:30Z : modules, registre remis à la vérité pour 5 pièces maison tranchées (FOCUS point 5)

Les colonnes statut/source/rôle de #209, #211, #215, #222, #224 étaient encore des placeholders de l'inventaire (« à identifier / rôle à lire dans le code / MAISON À REMPLACER »), alors que l'état réel est tranché et vérifié au live le 22/12. Corrigé sans toucher aux colonnes décision déjà justes (D-25 pour #211/#215) :

- #209 mem0_service.py → RETIRÉ : port 5818 arrêté, mem0-memoire.service inactif, crochets jev neutralisés, Honcho EN SERVICE (/health 200) ; commit empire-ia 31e5492.
- #211 optimiser_juge.py → EN SERVICE (adaptateur DSPy officiel, sortie lue par scripts/juge_reel.py) ; pas maison-à-remplacer.
- #215 rag_skills.py → EN SERVICE (adaptateur LlamaIndex officiel, chemin chercher_existant vivant) ; pas maison-à-remplacer ; redondance à trancher.
- #222 sonde_flow.py → RETIRÉ : wrapper Prefect+langgraph, sonde horaire = sonde_branchement.sh (#221) ; commit empire-ia 94131a2e.
- #224 verif_atomes.py → RETIRÉ : 0 appelant, doublon de sonde_branchement.sh.

Pourquoi : le registre est la source de vérité ([F-05] zéro maison) ; ces lignes mentaient sur l'état réel. Réversible (doc). Le bloc « Compte » n'est pas recalculé ici (générateur mort, hors périmètre).
