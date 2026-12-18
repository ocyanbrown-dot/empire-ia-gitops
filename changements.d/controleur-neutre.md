# Intégration : playbooks indépendants de la machine qui les lance (préparation d'ansible-pull sur la tour)

Avant : neuf endroits supposaient que le contrôleur est le VPS. Des fichiers du VPS (ntfy.env, jeton GitHub, clé du
maillage, mot de passe d'onWatch, repère lot9b_fait) étaient lus par lookup, et des diagnostics de la tour étaient
écrits sur « localhost ».

Après : chaque fichier est lu sur l'hôte qui le garde (stat ou slurp, no_log), chaque diagnostic est écrit sur le VPS
(delegate_to: vps). Avec le VPS comme contrôleur, rien ne change. Les secrets ne quittent jamais le VPS.
