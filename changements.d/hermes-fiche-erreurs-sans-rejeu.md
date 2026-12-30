## 30/12 02:55Z : une fiche d'erreurs connues ne rejoue plus 14 rôles (FOCUS point 6)

`roles_a_jouer.py` rejouait tout rôle qui cite `docs/erreurs_connues/` en commentaire dès qu'une fiche de ce dossier
changeait. #922 touchait un rôle : 15 ont été joués, dont `portable_windows` (206 s), pour un passage de 611 s. Ce
dossier est maintenant ignoré, comme `tests/` : aucun rôle ne le lit.

Test : tests/test_fiche_erreurs_sans_rejeu.py. Refs #876.
