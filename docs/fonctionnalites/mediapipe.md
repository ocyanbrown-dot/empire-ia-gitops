# Carte des fonctionnalités : MediaPipe

Règle [R-16] (Ocyan 18/12 21:37Z) : « Il suffit d'être assez proche des modules qu'on a déjà, puis de savoir exactement
toutes les fonctionnalités que les modules qu'on a déjà font vraiment. » Avant de chercher un nouveau module ou de
déclarer un trou, on cherche ici si un module qu'on a déjà fait le travail.

- Module : MediaPipe, dépôt google-ai-edge/mediapipe, ligne du registre 187
- Version figée : aucune. Le rôle production_flux ne l'installe pas : il cherche un venv existant du VPS qui contient
  site-packages/mediapipe (tâche « Python qui a MediaPipe (venv existant), lu sur la machine ») et écrit son chemin dans
  ~/.config/empire-ia/visages.env. Version installée sur le VPS à vérifier. Dernière version sur PyPI : 1.4.0 du
  11/12/2026 (Python 3.9 à 3.14). Modèle utilisé : blaze_face_short_range.tflite (chemin
  ~/empire-ia/vole/modeles/, non figé par empreinte dans le dépôt).
- Sources lues : developers.google.com/edge/mediapipe/solutions (liste des tâches, mise à jour du 14/12/2026) ;
  pypi.org/project/mediapipe ; docs.comfy.org, tutoriel de détection de visage MediaPipe dans ComfyUI ;
  langfuse.com, page LLM-as-a-Judge et note de version du 01/09/2026 (entrées multimodales). Non relus à cette passe :
  pages de chaque tâche (options exactes), Model Maker, MediaPipe Studio, nœuds MaskComposite et voisins de ComfyUI.
- Lu le : 18/12/2026, par : sous-agent de la session de cartes des fonctionnalités

Avertissement honnête : MediaPipe est une bibliothèque. Ses tâches s'appellent par leur API (Python, Android, iOS, Web,
macOS, Flutter) : la page officielle ne décrit ni outil en ligne de commande ni usage par fichier de configuration. Le
cadre bas niveau (graphes .pbtxt et calculateurs) demande du C++. Tout usage de MediaPipe chez nous passe donc par du
code (aujourd'hui controle_visages.py), sauf s'il est porté par un autre module officiel qui l'appelle lui-même.

## Fonctionnalités

| fonctionnalité | ce qu'elle fait | réglage (fichier ou clé) | état | raison si OFF ou SANS OBJET | travail maison qu'elle peut remplacer |
|---|---|---|---|---|---|
| Face Detector | rectangles et points clés des visages | API `vision.FaceDetector`, `min_detection_confidence` | ON (controle_visages.py, seuil 0,5 ; niveau de charte non prouvé, registre « NON MESURÉ ») | | c'est le cœur de controle_visages.py |
| Face Landmarker | 478 points du visage, blendshapes, matrice de pose | API `vision.FaceLandmarker` | À ACTIVER | | contour exact du visage au lieu d'un rectangle |
| Image Segmenter | masques par catégorie (personne, cheveux, visage selon le modèle) | API `vision.ImageSegmenter` | À ACTIVER | | |
| Interactive Segmenter | masque à partir d'un point désigné | API | SANS OBJET | pas d'usage décrit | |
| Object Detector | rectangles d'objets | API | À ACTIVER | | garder les objets tenus hors du texte (règle de détourage), à vérifier |
| Pose Landmarker | squelette du corps | API | À ACTIVER | | |
| Hand Landmarker, Gesture Recognizer | mains et gestes | API | SANS OBJET | pas d'usage décrit | |
| Holistic Landmarker | visage, mains et corps ensemble | API | À ACTIVER | | |
| Image Classifier, Image Embedder | classe et vecteur d'une image | API | SANS OBJET | pas d'usage décrit | |
| Tâches texte (Language Detector, Text Classifier, Text Embedder, Text Proofreader, Text Summarizer) | texte sur l'appareil | API | SANS OBJET | le texte passe par Claude ou GLM ; aucun LLM sur le CPU de la tour | |
| Tâches audio (Audio Classifier, Audio Transcriber, Text-to-Speech) | son | API | SANS OBJET | pas d'usage décrit | |
| Retrieval (Semantic Retriever, Universal Embedder), Decision Maker | recherche et décision | API | SANS OBJET | pas d'usage décrit | |
| Modes d'exécution | IMAGE, VIDEO, LIVE_STREAM | option `running_mode` | ON (IMAGE, images extraites par FFmpeg à 2 par seconde) | | le mode VIDEO éviterait une partie de la découpe, à vérifier |
| Model Maker | réentraîne un modèle sur nos images | bibliothèque mediapipe-model-maker | à vérifier | non relu à cette passe | |
| MediaPipe Studio | essai des tâches dans le navigateur | site web | à vérifier | non relu à cette passe | |
| Anciennes solutions (mp.solutions) | ancienne API | | à vérifier | statut non relu à cette passe | |
| Cadre (graphes et calculateurs) | pipelines sur mesure | .pbtxt + C++ | SANS OBJET | demande du code à nous | |

## Modules officiels déjà chez nous qui portent MediaPipe ou le même contrôle

| module | fonctionnalité | réglage | état | ce qu'il couvre du contrôle « jamais de texte sur un visage » |
|---|---|---|---|---|
| ComfyUI (registre, « ComfyUI sur RunPod (worker-comfyui) ») | détection de visage MediaPipe native (nœud Subgraph) : sorties `face_landmarks`, `bboxes`, `mask` (masque binaire des régions choisies) ; modèle dans models/detection/ ; version nightly peut être demandée | workflow JSON (configuration) | À ACTIVER | masque des visages par config ; croiser ce masque avec le masque du texte et en tirer un oui ou non demande un nœud de comparaison : la page ne le décrit pas (à vérifier dans les nœuds intégrés). ComfyUI tourne chez nous seulement sur RunPod : chaque passage est une dépense, OK d'Ocyan par lot |
| Langfuse (registre 34, évaluateurs 35) | évaluateur LLM-as-a-judge configuré dans l'interface, entrées multimodales (images) depuis le 01/09/2026, score booléen, numérique ou par catégorie | interface Langfuse, variables {{input}} {{output}} ; auto-hébergé : `LANGFUSE_EVALUATOR_MEDIA_*` | À ACTIVER | juge « texte sur un visage : oui/non » par config sur une image du rendu ; c'est un appel de modèle à chaque rendu (contraire au squelette [F-02]), non déterministe, et le modèle doit lire les images ; le refus du rendu reste à lire ailleurs (score lu par le flux) ; version de Langfuse figée chez nous à vérifier |

## Travaux maison que ce module peut reprendre

| pièce maison | fonctionnalité qui la remplace | preuve à obtenir |
|---|---|---|
| roles/production_flux/files/controle_visages.py | Non couverte par MediaPipe seul (bibliothèque appelée par code). Par config, deux pistes partielles : 1) ComfyUI, détection de visage MediaPipe native (masque) dans un workflow JSON, la comparaison avec le texte restant à trouver dans les nœuds intégrés, sur RunPod (dépense) ; 2) évaluateur image de Langfuse (appel de modèle à chaque rendu). Aucune des deux n'est prouvée aujourd'hui. | canari : rendu avec texte posé exprès sur un visage, refusé (code ou score) chaque jour |

## Ce que ce module ne fait pas

- MediaPipe ne se pilote pas par configuration : la page officielle des solutions ne décrit que des API par plateforme et
  un cadre C++ ; aucun outil en ligne de commande.
- Il ne compare pas un texte incrusté et un visage : il rend des rectangles, des points et des masques ; le croisement
  avec le texte est un calcul à faire ailleurs.
- Il n'est pas installé par le dépôt : sa version et son modèle ne sont pas figés (à reprendre dans le rôle qui le
  posera, avec la lecture des pannes connues de [R-15]).
