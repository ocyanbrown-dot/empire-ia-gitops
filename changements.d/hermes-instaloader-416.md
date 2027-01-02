## 02/01 : canari Instaloader, version 4.16.2 et cause visible au délai dépassé (FOCUS point 6)

Issue #462, alerte SondeGatusRouge `modules_canari-instaloader`. Le canari finissait en `TimeoutExpired` (180 s) sans
dire pourquoi : la sortie d'Instaloader était jetée.

- `nomad/jobs/canari-instaloader.nomad.hcl` : Instaloader 4.14.1 -> 4.16.2. La 4.16 répare la lecture anonyme des posts
  d'un profil (« Fix Profile.get_posts() when not logged in », notes de version officielles), le chemin de ce canari.
- `roles/verite/files/instaloader_canari.py` : au délai dépassé comme au code non nul, les 20 dernières lignes
  d'Instaloader vont au journal (nom du compte masqué), et la raison part dans le battement Gatus.

Panne connue : sur un 429, Instaloader attend la fin du blocage avant de réessayer (page « Troubleshooting » officielle),
donc dépasse le délai du canari. Que ce soit la cause du 02/01 n'est pas prouvé : le prochain passage le dira.

Test : `tests/test_instaloader_delai.py`.
