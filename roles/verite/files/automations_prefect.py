#!/usr/bin/env python3
"""Prefect Automations (module 348, Ocyan 16/12 21:03 « OKAY a tout ») : chaque flux Prefect en échec, planté, hors délai
ou en retard envoie un message ntfy, par la fonction intégrée de Prefect (Automations + bloc de notification officiel
CustomWebhookNotificationBlock). Remplace la pièce maison alarme_file_gelee (docs/PIECES_MAISON.md).

Colle seulement : enregistre deux blocs et deux automatisations par le SDK officiel de Prefect, idempotent (un passage
qui trouve l'automatisation la met à jour, il n'en crée pas une deuxième).
  - « echec-ou-retard-vers-ntfy » : tous les flux sauf le témoin, vers le sujet d'alerte d'Ocyan ;
  - « temoin-echec-vers-ntfy-canari » : le flux témoin temoin-echec (échoue exprès toutes les heures, rôle
    prefect_worker), vers un sujet à part (jamais le téléphone d'Ocyan). blackbox_exporter relit ce sujet (canari).

Accès ntfy lus dans l'environnement (posés par Ansible depuis ~/.config/empire/ntfy.env du VPS, jamais dans Git) :
  NTFY_BASE (adresse de ntfy vue du serveur Prefect), NTFY_SUJET, NTFY_AUTH (base64 de « utilisateur:mot de passe », vide
  si ntfy est ouvert).

  automations_prefect.py --appliquer   enregistre (PREFECT_API_URL vers le serveur)
  automations_prefect.py --tester      essai sans serveur ; imprime AUTOMATIONS_OK
"""
import os
import sys
from datetime import timedelta

FLUX_TEMOIN = "temoin-echec"
SUFFIXE_CANARI = "-canari-prefect"
EVENEMENTS = ["prefect.flow-run.Failed", "prefect.flow-run.Crashed", "prefect.flow-run.TimedOut",
              "prefect.flow-run.Late"]
SUJET_MESSAGE = "Prefect : {{ flow.name }} {{ flow_run.state.name }}"
CORPS_MESSAGE = ("Flux {{ flow.name }}, exécution {{ flow_run.name }} : {{ flow_run.state.name }} "
                 "à {{ flow_run.state.timestamp }}. {{ flow_run.state.message }}")


def bloc(base, sujet, auth, priorite):
    """Bloc officiel CustomWebhookNotificationBlock vers l'API JSON de ntfy (binwiederhier/ntfy, publication en JSON)."""
    from prefect.blocks.notifications import CustomWebhookNotificationBlock
    entetes = {"Authorization": "Basic {{auth}}"} if auth else {}
    return CustomWebhookNotificationBlock(
        name="ntfy",
        url=base.rstrip("/") + "/",
        method="POST",
        json_data={"topic": sujet, "title": "{{subject}}", "message": "{{body}}", "priority": priorite,
                   "tags": ["rotating_light"]},
        headers=entetes,
        secrets={"auth": auth} if auth else {},
        timeout=10,
        allow_private_urls=True,
    )


def automatisation(nom, id_bloc, temoin):
    from prefect.automations import Automation
    from prefect.events.actions import SendNotification
    from prefect.events.schemas.automations import EventTrigger, Posture
    nom_flux = FLUX_TEMOIN if temoin else "!" + FLUX_TEMOIN
    return Automation(
        name=nom,
        description="Géré par GitOps (rôle prefect_serveur, module 348). Ne pas modifier à la main.",
        trigger=EventTrigger(
            expect=set(["prefect.flow-run.Failed"] if temoin else EVENEMENTS),
            match={"prefect.resource.id": "prefect.flow-run.*"},
            match_related={"prefect.resource.role": "flow", "prefect.resource.name": nom_flux},
            posture=Posture.Reactive,
            threshold=1,
            within=timedelta(0),
        ),
        actions=[SendNotification(block_document_id=id_bloc, subject=SUJET_MESSAGE, body=CORPS_MESSAGE)],
    )


def enregistrer(nom, auto):
    from prefect.automations import Automation
    try:
        existante = Automation.read(name=nom)
    except ValueError:
        existante = None
    if existante is None:
        auto.create()
        return "créée"
    auto.id = existante.id
    auto.update()
    return "mise à jour"


def appliquer():
    base, sujet, auth = os.environ.get("NTFY_BASE", ""), os.environ.get("NTFY_SUJET", ""), os.environ.get("NTFY_AUTH", "")
    if not base or not sujet:
        raise SystemExit("NTFY_BASE ou NTFY_SUJET absent : rien enregistré")
    paires = [("ntfy-alertes", sujet, 4, "echec-ou-retard-vers-ntfy", False),
              ("ntfy-canari-prefect", sujet + SUFFIXE_CANARI, 1, "temoin-echec-vers-ntfy-canari", True)]
    for nom_bloc, sujet_bloc, priorite, nom_auto, temoin in paires:
        id_bloc = bloc(base, sujet_bloc, auth, priorite).save(nom_bloc, overwrite=True)
        etat = enregistrer(nom_auto, automatisation(nom_auto, id_bloc, temoin))
        print("AUTOMATION %s %s (bloc %s)" % (nom_auto, etat, nom_bloc))


def tester():
    import uuid
    ko = []
    b = bloc("http://127.0.0.1:1", "sujet", "dTpw", 4)
    args = b._build_request_args(body="corps", subject="titre")
    if args["json"]["topic"] != "sujet" or args["json"]["title"] != "titre" or args["json"]["message"] != "corps":
        ko.append("bloc json")
    if args["headers"].get("Authorization") != "Basic dTpw":
        ko.append("bloc accès")
    if "Authorization" in bloc("http://127.0.0.1:1", "s", "", 4)._build_request_args("c", "t")["headers"]:
        ko.append("bloc sans accès")
    a = automatisation("a", uuid.uuid4(), False).trigger
    t = automatisation("t", uuid.uuid4(), True).trigger
    if a.match_related.root.get("prefect.resource.name") != "!" + FLUX_TEMOIN or set(a.expect) != set(EVENEMENTS):
        ko.append("automatisation générale")
    if t.match_related.root.get("prefect.resource.name") != FLUX_TEMOIN or set(t.expect) != {"prefect.flow-run.Failed"}:
        ko.append("automatisation témoin")
    print("AUTOMATIONS_OK" if not ko else "AUTOMATIONS_KO " + ", ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if sys.argv[1:] == ["--appliquer"]:
        appliquer()
        sys.exit(0)
    raise SystemExit("usage : automations_prefect.py --appliquer | --tester")
