### cAdvisor : le VPS a sa propre part, 80 MHz (Refs #723, #427)

- FOCUS point 6. Le 29/12 vers 03:26Z, le job a été reposé à 400 MHz partout. Le VPS n'avait que 200 MHz non alloués :
  aucune copie de cAdvisor n'y tourne depuis, `docker-conteneurs-attendus` est rouge et Docker Engine (124) est redescendu.
- Nouveau groupe `docker_vps` à 80 MHz, la part qui tournait avant sur le VPS : 99,9 % de collectes réussies sur 12 h,
  2,2 s au plus pour 10 s permis. Les autres machines gardent 400 MHz.
