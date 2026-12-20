## 20/12 01:15Z : session modules, le canari de Backstage vérifie les 13 champs de la fiche (FOCUS points 5 et 6)

- Ocyan 20/12 00:51Z : « il faut arranger les deux ». Le canari de Backstage (110) ne lisait que la description, par le
  contrôle entite_description de Tech Insights. Aucun récupérateur officiel de Tech Insights ne lit une annotation : c'était
  le TROU *fiche-empire* de docs/PIECES_MAISON.md.
- backstage/app : plugin Scorecard officiel (@red-hat-developer-hub/backstage-plugin-scorecard-backend 4.8.0) et son
  module catalog 0.4.0 (redhat-developer/rhdh-plugins), ajoutés par yarn (yarn.lock : 71 lignes, dépendances déjà là).
  13 métriques en configuration, une par champ de la fiche de la charte, sur metadata.annotations.empire-ia/<champ> ;
  un champ vide, absent ou « à définir » est « missed ». Calcul toutes les 15 min. Tech Insights garde ses 6 contrôles.
- Sondes Gatus backstage-canari (fiche-canari : au moins une métrique « missed ») et backstage-temoin (module-110 :
  aucune). La condition `[BODY] != pat(...)` a été essayée sur un vrai Gatus (ghcr.io/twin/gatus) avant d'être écrite.
- site.yml : tant que la nouvelle image n'est pas au registre, le job backstage garde l'image qu'il sert déjà, lue dans
  l'API de Nomad (panne connue 39 : sinon Backstage s'arrête pendant la construction). NOMAD_VAR_image remplace
  NOMAD_VAR_image_empreinte.
- Ligne *fiche-empire* de docs/PIECES_MAISON.md : remplaçant officiel nommé. Pannes connues 36 à 38.
- tests/test_backstage_fiche_13_champs.py : 3 rouges sur main, 3 verts ici. Closes #636.
- Reste : l'onglet Scorecard dans l'interface (plugin frontend), dans un lot suivant.
