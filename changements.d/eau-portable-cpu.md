# Intégration : le portable est lu avec le nom du compteur CPU de windows_exporter 0.32

Avant : eau_mesure.py ne lisait que windows_cpu_time_total ; windows_exporter 0.32.1 (posé sur le portable) publie windows_cpu_time_seconds_total, donc le portable restait ILLISIBLE dans eau.txt.

Après : les deux noms sont lus ; le portable est mesuré avec le VPS et la tour.
