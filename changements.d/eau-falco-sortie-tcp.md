# Intégration : la règle Falco des sorties directes ne compte que les vraies connexions TCP

Avant : la résolution des noms (y compris celle de Falco) faisait un connect UDP vers le port 0, compté comme sortie directe : 6 fausses alertes en 6 min, falco-alerte-vps rouge.

Après : seule une vraie connexion TCP vers un fournisseur par un autre compte que porte déclenche l'alerte.
