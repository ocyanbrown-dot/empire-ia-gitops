# Issue #37 point d (coordinateur 17/12 20:48Z, après Ocyan 20:48Z « sans difficulté de rejoindre aucun appareil ») :
# un appareil se joint par son nom du maillage (vps, tour, portable, MagicDNS) ou son adresse 100.64, jamais par une
# adresse publique écrite dans la config. Entrée : ci/maillage_adresses.py.
package main

import rego.v1

# Plages qui ne sont l'adresse publique d'aucun appareil.
non_publiques := [
	"0.0.0.0/32", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
	"172.16.0.0/12", "192.168.0.0/16",
]

# Adresses de tiers, pas de nos appareils : 1.1.1.1 = canari « Internet joignable » du rôle verite ;
# 192.0.2.10 = TEST-NET-1 (RFC 5737), jamais routée, fausse adresse « attaquante » du canari crowdsec (Issue #337).
tiers := {"1.1.1.1", "192.0.2.10"}

publique(ip) if {
	not ip in tiers
	not some_plage(ip)
}

some_plage(ip) if {
	some plage in non_publiques
	net.cidr_contains(plage, ip)
}

deny contains msg if {
	some a in input.adresses
	publique(a.ip)
	msg := sprintf(
		"adresse publique %s dans %s:%d : un appareil se joint par son nom du maillage (vps, tour, portable), jamais par son IP publique (Issue #37)",
		[a.ip, a.fichier, a.ligne],
	)
}
