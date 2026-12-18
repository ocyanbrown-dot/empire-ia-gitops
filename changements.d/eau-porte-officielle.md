# Intégration : porte-sentinelle remplacée par Gatus et Falco

Avant : porte-sentinelle (pièce maison) balayait ~360 000 fichiers toutes les 5 min, 2,5 % du VPS en rafales de 30 s, une des causes des pointes de l'eau.

Après : Gatus vérifie que la porte 5799 répond et refuse un chemin hors liste ; Falco voit à l'instant une lecture du coffre /etc/porte ou une sortie directe vers un fournisseur par un autre compte que porte ; modules_retires arrête porte-sentinelle.
