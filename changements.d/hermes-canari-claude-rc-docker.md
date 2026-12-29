### canari-claude-rc : pilote docker, plus de copie de 14 Go sur le portable

- FOCUS point 3. À chaque passage sur le portable WSL2, le pilote exec recopiait environ 14 Go dans son chroot : mémoire de
  Windows au-dessus de 90 % (`MemoirePresquePleine`) et 10 Go pris sur C: (`DisqueVaManquer`). Le canari tourne maintenant
  dans l'image officielle `hashicorp/nomad`, avec un cœur réservé et 128 Mo. Test pytest rouge avant, vert après.
  Refs #821, #885.
