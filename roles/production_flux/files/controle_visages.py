#!/usr/bin/env python3
"""Texte à l'écran jamais sur un visage (règle d'Ocyan, 17/12 02:05 : « LE TEXTE EST SUR LEURS VISAGE. DU TEXTE DOIT
TOUJOURS ÊTRE CENTRÉ ET LAISSER LE VIEWER VOIR L'EXPRESSION FACIALE DES ACTEURS »).

Modules officiels : MediaPipe Face Detector (google-ai-edge/mediapipe, modèle blaze_face_short_range.tflite) et FFmpeg.
Ce fichier n'est que de la colle : il lit les images, demande les visages à MediaPipe, compare des rectangles.

  controle_visages.py zones PROPRE.mp4                 -> JSON : visages image par image + bande de texte centrée libre
                                                           (l'étape 7, Remotion, pose le texte dans cette bande)
  controle_visages.py controle RENDU.mp4 PROPRE.mp4    -> le texte (différence rendu - propre) touche-t-il un visage ?
                                                           code 0 = hors visages, 1 = touche un visage (rendu refusé),
                                                           2 = non mesurable ; pousse la sonde Gatus reel-texte-hors-visages
  controle_visages.py --tester                         -> essais sans vidéo ; imprime VISAGES_OK
"""
import json
import os
import subprocess
import sys

HOME = os.path.expanduser("~")
MODELE = os.environ.get("VISAGES_MODELE", os.path.join(HOME, "empire-ia/vole/modeles/blaze_face_short_range.tflite"))
POINTEUR = os.path.join(HOME, ".config/empire/gatus_pointer.sh")
LARGEUR, HAUTEUR, IPS = 540, 960, 2          # images lues à 2 par seconde, en 540x960 (9:16)
SEUIL_DIFF = 40                               # un pixel du rendu qui diffère de plus de 40 sur 255 = pixel de texte
TOLERANCE = 0.005                             # au-delà de 0,5 % de la boîte d'un visage couverte : le texte touche le visage
MARGE = 0.04                                  # marge autour d'un visage (4 % de la hauteur de l'image)


def images(video):
    """Rend des tableaux RGB 960x540 (numpy) à 2 images par seconde, lus par FFmpeg."""
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-vf", "fps=%d,scale=%d:%d" % (IPS, LARGEUR, HAUTEUR),
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    taille = LARGEUR * HAUTEUR * 3
    while True:
        b = p.stdout.read(taille)
        if len(b) < taille:
            break
        yield np.frombuffer(b, dtype=np.uint8).reshape(HAUTEUR, LARGEUR, 3)
    p.wait()


def detecteur():
    import mediapipe as mp
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision
    opts = vision.FaceDetectorOptions(base_options=mpt.BaseOptions(model_asset_path=MODELE), min_detection_confidence=0.5)
    det = vision.FaceDetector.create_from_options(opts)

    def visages(img):
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=img.copy()))
        out = []
        for d in r.detections:
            b = d.bounding_box
            out.append([b.origin_x / LARGEUR, b.origin_y / HAUTEUR, (b.origin_x + b.width) / LARGEUR,
                        (b.origin_y + b.height) / HAUTEUR])
        return out
    return visages


def bande_libre(boites, hauteur=0.16, pas=0.01):
    """Bande horizontale de texte (y0, y1 en fraction de la hauteur) la plus proche du centre qui ne croise aucun visage
    (avec marge), sur toutes les images. None si aucune n'existe (le texte doit alors suivre les plans, segment par segment)."""
    interdit = [(max(0.0, b[1] - MARGE), min(1.0, b[3] + MARGE)) for b in boites]
    zone_sure = (0.10, 0.80)  # hors de la barre du haut et des boutons d'Instagram en bas
    candidats = []
    y = zone_sure[0]
    while y + hauteur <= zone_sure[1] + 1e-9:
        y1 = y + hauteur
        if all(y1 <= a or y >= b for a, b in interdit):
            candidats.append((abs((y + y1) / 2 - 0.5), round(y, 3), round(y1, 3)))
        y += pas
    if not candidats:
        return None
    candidats.sort()
    return [candidats[0][1], candidats[0][2]]


def part_couverte(masque, boite):
    """Part (0 à 1) de la boîte d'un visage couverte par des pixels de texte."""
    x0, y0 = int(boite[0] * LARGEUR), int(boite[1] * HAUTEUR)
    x1, y1 = int(boite[2] * LARGEUR), int(boite[3] * HAUTEUR)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(LARGEUR, x1), min(HAUTEUR, y1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    zone = masque[y0:y1, x0:x1]
    return float(zone.sum()) / zone.size


def zones(propre):
    visages = detecteur()
    par_image, toutes = [], []
    for i, img in enumerate(images(propre)):
        b = visages(img)
        par_image.append({"t": round(i / IPS, 2), "visages": [[round(v, 3) for v in x] for x in b]})
        toutes.extend(b)
    res = {"video": propre, "images": len(par_image), "images_avec_visage": sum(1 for x in par_image if x["visages"]),
           "bande_texte": bande_libre(toutes), "par_image": par_image,
           "modele": "MediaPipe Face Detector, " + os.path.basename(MODELE)}
    print(json.dumps(res, ensure_ascii=False))
    return 0


def controle(rendu, propre):
    import numpy as np
    visages = detecteur()
    pire, n = {"part": 0.0}, 0
    for i, (a, b) in enumerate(zip(images(rendu), images(propre))):
        n += 1
        masque = (np.abs(a.astype(np.int16) - b.astype(np.int16)).max(axis=2) > SEUIL_DIFF)
        for v in visages(b):
            p = part_couverte(masque, v)
            if p > pire["part"]:
                pire = {"part": round(p, 4), "t": round(i / IPS, 2), "visage": [round(x, 3) for x in v]}
    if n == 0:
        res = {"statut": "NON MESURABLE", "cause": "aucune image lue (FFmpeg) dans %s ou %s" % (rendu, propre)}
        code = 2
    elif pire["part"] > TOLERANCE:
        res = {"statut": "REFUSÉ", "cause": "le texte couvre %.1f %% d'un visage à %.1f s" % (100 * pire["part"], pire["t"]),
               "pire": pire}
        code = 1
    else:
        res = {"statut": "OK", "cause": "texte hors visages sur %d images" % n, "pire": pire}
        code = 0
    res.update(rendu=rendu, propre=propre)
    print(json.dumps(res, ensure_ascii=False))
    if os.path.exists(POINTEUR) and code != 2:
        subprocess.run(["sh", POINTEUR, "reel-texte-hors-visages", "true" if code == 0 else "false"], capture_output=True, timeout=20)
    return code


def tester():
    import numpy as np
    ko = []
    # Visage au centre (y 0.35 à 0.60) : la bande doit passer au-dessus ou au-dessous, jamais dessus.
    b = bande_libre([[0.3, 0.35, 0.7, 0.60]])
    if b is None or not (b[1] <= 0.35 - MARGE + 1e-9 or b[0] >= 0.60 + MARGE - 1e-9):
        ko.append("bande_evite_visage:%s" % b)
    # Aucun visage : la bande est centrée.
    b = bande_libre([])
    if b is None or abs((b[0] + b[1]) / 2 - 0.5) > 0.011:
        ko.append("bande_centree:%s" % b)
    # Visages partout : pas de bande (il faut placer par plan), jamais une bande sur un visage.
    if bande_libre([[0, 0.1, 1, 0.5], [0, 0.45, 1, 0.85]]) is not None:
        ko.append("aucune_bande")
    # Texte dessiné sur la moitié d'un visage : couvert ; texte ailleurs : pas couvert.
    m = np.zeros((HAUTEUR, LARGEUR), dtype=bool)
    m[int(0.40 * HAUTEUR):int(0.45 * HAUTEUR), :] = True
    if part_couverte(m, [0.3, 0.35, 0.7, 0.60]) <= TOLERANCE:
        ko.append("texte_sur_visage_vu")
    if part_couverte(m, [0.3, 0.60, 0.7, 0.80]) > TOLERANCE:
        ko.append("texte_hors_visage")
    print("VISAGES_OK" if not ko else "VISAGES_KO " + " ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--tester"]:
        sys.exit(tester())
    if len(a) == 2 and a[0] == "zones":
        sys.exit(zones(a[1]))
    if len(a) == 3 and a[0] == "controle":
        sys.exit(controle(a[1], a[2]))
    print(__doc__)
    sys.exit(2)
