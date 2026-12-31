## 31/12 : #173 Montage MPT — le canari prouve le montage avec un script FOURNI (FOCUS point 6)

Suite de #173 (PR #977). Le canari `canari-montage-mpt` laissait MoneyPrinterTurbo écrire le script par la passerelle
LLM. Témoignage en direct : le montage échouait à l'étape script (« failed to generate video script ») parce que la
passerelle LLM n'est pas joignable hors du VPS — agentgateway n'écoute que sur `127.0.0.1:5798` du VPS, la porte de
maillage `:4000` réserve `glm-flash` à la liste blanche « ghost » (403) et GLM est en 503. C'est la couche de routage
LLM (domaine Hermes) + un incident GLM, pas un défaut du module.

- **Le canari fournit désormais son propre scénario** (`video_script`, surchargeable par `MPT_SCRIPT`) :
  MoneyPrinterTurbo saute l'écriture par LLM et exécute le vrai métier de montage — voix **Edge-TTS** + **sous-titres**
  + **assemblage ffmpeg** → court **vertical**. C'est aussi le vrai chemin de production de la machine UGC (le script
  vient de l'analyse d'une source virale, pas du LLM générique). `roles/verite/files/mpt_canari.py` :
  `demander_montage(..., script)` pose `video_script` dans le POST `/videos` ; test red/green
  `test_demander_montage_fournit_le_script`.
- **Prouvé en direct** avant la bascule : contre le service vivant, un script fourni a produit un rendu **1080×1920
  (9:16), flux audio présent, durée 10,37 s** — moteur de montage complet validé (Edge-TTS et l'assemblage joignables
  depuis le nœud). Le canari pousse donc vert sur la vraie fonction.
- Le front **« sujet → script par LLM »** s'allumera sans changement de code quand la passerelle sera exposée sur le
  maillage et le module inscrit sur la liste « ghost » (remis à Hermes, l'architecte du routage LLM).

Réversible : un paramètre de plus dans l'appel `/videos` + un défaut de script ; aucune donnée touchée.

Refs #342
