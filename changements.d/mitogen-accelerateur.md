## 17/12 23:30Z : Intégration, Mitogen accélère ansible-pull (registre 365, décidé par Ocyan 17/12 23:06Z)
- Ocyan 17/12 23:06Z : « "Mitogen" génial. je le veux », après le passage d'ansible-pull en code 0 seulement.
- Rôle ansible_pull : mitogen 0.3.54 (mitogen-hq/mitogen, BSD-3, compatible ansible-core 2.21 depuis 0.3.49) installé
  dans le venv d'ansible-core (uv s'il a créé le venv, sinon pip). Un canari (files/canari_mitogen.yml : module,
  commande, module avec arguments, sur le VPS et la tour) est joué avec la stratégie mitogen_linear ; réussi, il écrit
  ~/.config/empire/gitops-mitogen.env, lu par les trois unités (EnvironmentFile, absent = stratégie normale).
- Coupure seule : un passage qui sort autrement qu'en 0, 2 ou 75 renomme ce fichier en .coupe ; le suivant repart sans
  Mitogen et le canari n'est pas rejoué tant que le .coupe existe. gitops_mitogen: false retire le fichier.
- Mesure : etat/passages_cpu.txt (CPU du VPS et durée de chaque passage, lus dans systemd). Mitogen reste seulement si
  le CPU et la durée baissent par rapport aux passages sans Mitogen, en code 0.
