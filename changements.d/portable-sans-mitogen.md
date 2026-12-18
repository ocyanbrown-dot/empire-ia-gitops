# Intégration : portable Windows hors Mitogen, durée maximale d'un passage

Avant : le 18/12 à 22:49 ET, le relevé du portable (Windows, PowerShell) est passé par Mitogen, qui ne gère pas Windows. Mitogen a planté sur un texte Windows hors UTF-8 et le passage est resté figé, verrou tenu : plus aucun commit appliqué.

Après : les deux plays du portable tournent en stratégie normale. Un passage ne peut plus durer plus de 30 min (rapide) ou 1 h 30 attente comprise (complet) : systemd l'arrête et Mitogen est coupé. La coupure du 18/12 est levée une fois par gitops_mitogen_reessai, puis le canari décide.
