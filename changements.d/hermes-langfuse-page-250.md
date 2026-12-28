# Lecture de Langfuse par pages de 250

FOCUS point 2. Refs #793. `appels_repetes.py` et `bertopic_groupes.py` lisaient Langfuse par pages de 1 000 : langfuse-web
(tas Node de 1 024 Mo) mourait, « JavaScript heap out of memory » (28/12 12:22Z et 12:47Z), et le flux voyait
ConnectionResetError. Pages de 250, plafond total inchangé (50 000 générations). Test :
`tests/test_langfuse_422_page_reduite.py`, rouge sur main, vert ici.
