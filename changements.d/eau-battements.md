## Intégration : battements Gatus du VPS joués par la tour (l'eau)

etat/eau_cause_vps.txt (18/12 05:10 ET) : empire-battements.service lançait ansible-playbook sur le VPS toutes les
20 min (141 s de CPU du VPS en 30 min, 3,9 % de sa capacité). Quand la tour est le contrôleur, elle joue ces mêmes
tâches (--tags battements) depuis sa copie du dépôt, et le VPS saute les siennes tant que le repère de la tour est
frais (ExecCondition). Tour éteinte : le VPS reprend seul.
