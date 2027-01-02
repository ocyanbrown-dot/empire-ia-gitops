## Focus point 6

docker_data_root : le regex qui lit le root de containerd ne dépouillait que les guillemets doubles ;
containerd v2.4.3 émet des guillemets simples (`root = '/mnt/hdd/containerd'`), d'où une lecture fausse
et le blocage « à regarder à la main ». Regex tolérant simples OU doubles, dans releve.yml et nettoyage.yml.
Débloque le retrait des ~46 Go d'ancien contenu (SSD tour 93 %). Garde-fous de retrait intacts, zéro-perte.

Refs #1152
