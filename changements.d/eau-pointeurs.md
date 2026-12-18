# Intégration : l'eau, pointeurs de lots arrêtés, remplacés par les vrais battements

Les deux pointeurs de lots (pièces maison, 3,9 % du VPS sur 30 min) rejouaient toutes les 30 min un test par module pour
pointer Gatus. Leurs remplaçants officiels tournent déjà : sondes HTTP du groupe modules et battements du groupe
production poussés par le vrai programme après un vrai travail (API external-endpoints de Gatus, TwiN/gatus).
Le rôle modules_retires arrête et désactive leurs 2 minuteries ; le rôle gatus_preuves retire de lot-1-10.yaml et
lot-21-30.yaml les battements qu'elles nourrissaient, et garde les sondes HTTP. Test rouge puis vert :
tests/test_retrait_pointeurs.py.
