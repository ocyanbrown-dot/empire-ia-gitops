# Intégration : eau, attente de la tour mesurée (disque, processeur, mémoire)

La tour montrait load1 176 % pour 24 % de CPU. Le relevé de la cause (eau_cause.py, toutes les 5 min, fenêtre 30 min)
écrit maintenant la charge load1, le temps iowait, la pression du noyau (PSI : attente du disque, du processeur et
de la mémoire) et les processus bloqués en état D au relevé. Il dit si l'écart charge / CPU vient du disque, et de quel
processus, avant que la tour reçoive plus de travail.
