## 20/12 14:55Z : session EliteBook, claude-rc fait confiance au vrai chemin de ~/sessions (FOCUS point 3)

Depuis le 20/12 a 3 h 07, ~/sessions pointe vers ~/travail/sessions, et claude-rc sortait en code 1 (Workspace not trusted). lancer.sh utilise maintenant readlink -f.
