## 22/12 23:32Z : nomad, la tâche d'activation du drain ne casse plus en --check (FOCUS point 3)

Suite de la PR #721. La tâche « services de drain actives au demarrage » (`systemd_service enabled`) échouait sous
`--check` : la tâche de copie des unités n'écrit rien en mode check, donc `empire-nomad-batterie/-secteur.service`
n'existent pas encore et systemd ne les trouve pas. Ajout de `not ansible_check_mode` à son `when` : un passage
verifier (`ansible_pull_tour_mode: verifier`) ou un futur scénario Molecule du rôle reste vert. Aucun effet en mode
appliquer (le live des 4 portables est déjà correct). Aucun maillon faible toléré.
