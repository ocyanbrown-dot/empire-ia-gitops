#!/usr/bin/env python3
"""Prefect Automations (module 348, Ocyan 16/12 21:03 « OKAY a tout ») : chaque flux Prefect en échec, planté, hors délai
ou en retard envoie un message ntfy, par la fonction intégrée de Prefect (Automations + bloc de notification officiel
CustomWebhookNotificationBlock). Remplace la pièce maison alarme_file_gelee (docs/PIECES_MAISON.md).

Colle seulement : enregistre deux blocs et deux automatisations par le SDK officiel de Prefect, idempotent (un passage
qui trouve l'automatisation la met à jour, il n'en crée pas une deuxième).
  - « echec-ou-retard-vers-ntfy » : tous les flux sauf le témoin, vers le sujet d'alerte d'Ocyan ;
  - « temoin-echec-vers-ntfy-canari » : le flux témoin temoin-echec (échoue exprès toutes les heures, rôle
    prefect_worker), vers un sujet à part (jamais le téléphone d'Ocyan). blackbox_exporter relit ce sujet (canari).

Reprise (19/12, coordination 01:49Z) : deux automatisations officielles de plus, sans ntfy, pour les seules exécutions
dont le déploiement porte l'étiquette « reprise » (canari et fuites-depot du rôle prefect_worker ; la chaîne du Reel
n'est pas touchée, F-11) :
  - « reprise-sans-battement-vers-crashed » : recette officielle « detect zombie flows » de Prefect ; une exécution qui
    n'envoie plus de battement de cœur (PREFECT_FLOWS_HEARTBEAT_FREQUENCY = 60 s dans le job Nomad prefect-worker)
    ni aucun autre événement pendant 5 min (5 battements ; la doc demande au moins 3, marge pour les faux positifs
    connus #16459 et #20887) passe en Crashed. C'est le cas d'un worker tué par Nomad sans fin propre ;
  - « reprise-crashed-vers-scheduled » : une exécution passée en Crashed PAR la première automatisation (message
    « Aucun battement de cœur… ») est replanifiée (état Scheduled « Reprise », même exécution) ; le worker libre
    suivant la reprend, ses tâches déjà finies sont relues dans le stockage partagé des résultats. Au plus 2 reprises :
    prefect.run-count de l'événement doit valoir 1 ou 2. Un Crashed d'une autre cause (code qui ne se charge pas,
    processus sorti en erreur) n'est jamais replanifié : il bouclait (essai local du 19/12, #10211) ; il s'arrête en
    Crashed et l'automatisation « echec-ou-retard-vers-ntfy » le dit.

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
ETIQUETTE_REPRISE = "reprise"
BATTEMENT_S = 60  # PREFECT_FLOWS_HEARTBEAT_FREQUENCY du job nomad/jobs/prefect-worker.nomad.hcl
SILENCE_S = 5 * BATTEMENT_S
REPRISES_MAX = 2
# Début du message posé par l'automatisation sans battement : seul ce Crashed-là est replanifié (essai local du 19/12 :
# un Crashed de chargement, avant Running, garde prefect.run-count à 0 ou à sa valeur et bouclait toutes les 10 s).
MESSAGE_SANS_BATTEMENT = "Aucun battement de cœur"
NOM_ZOMBIE = "reprise-sans-battement-vers-crashed"
NOM_REPLANIFIER = "reprise-crashed-vers-scheduled"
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


def _lies_reprise():
    return {"prefect.resource.role": "tag", "prefect.resource.id": "prefect.tag." + ETIQUETTE_REPRISE}


def automatisation_sans_battement():
    """Recette officielle « detect zombie flows » de Prefect, limitée aux exécutions étiquetées « reprise »."""
    from prefect.automations import Automation
    from prefect.client.schemas.objects import StateType
    from prefect.events.actions import ChangeFlowRunState
    from prefect.events.schemas.automations import EventTrigger, Posture
    return Automation(
        name=NOM_ZOMBIE,
        description="Géré par GitOps (rôle verite, reprise). Ne pas modifier à la main.",
        trigger=EventTrigger(
            after={"prefect.flow-run.heartbeat"},
            expect={"prefect.flow-run.*"},
            match={"prefect.resource.id": "prefect.flow-run.*"},
            match_related=_lies_reprise(),
            for_each={"prefect.resource.id"},
            posture=Posture.Proactive,
            threshold=1,
            within=timedelta(seconds=SILENCE_S),
        ),
        actions=[ChangeFlowRunState(state=StateType.CRASHED,
                                    message="%s depuis %d s : worker coupé (reprise)." % (MESSAGE_SANS_BATTEMENT,
                                                                                          SILENCE_S))],
    )


def automatisation_replanifier():
    """Une exécution Crashed étiquetée « reprise » est replanifiée, au plus REPRISES_MAX fois."""
    from prefect.automations import Automation
    from prefect.client.schemas.objects import StateType
    from prefect.events.actions import ChangeFlowRunState
    from prefect.events.schemas.automations import EventTrigger, Posture
    return Automation(
        name=NOM_REPLANIFIER,
        description="Géré par GitOps (rôle verite, reprise). Ne pas modifier à la main.",
        trigger=EventTrigger(
            expect={"prefect.flow-run.Crashed"},
            match={"prefect.resource.id": "prefect.flow-run.*",
                   "prefect.state-message": MESSAGE_SANS_BATTEMENT + "*",
                   "prefect.run-count": [str(n) for n in range(1, REPRISES_MAX + 1)]},
            match_related=_lies_reprise(),
            posture=Posture.Reactive,
            threshold=1,
            within=timedelta(0),
        ),
        actions=[ChangeFlowRunState(state=StateType.SCHEDULED, name="Reprise",
                                    message="Replanifiée après un arrêt (reprise après la dernière tâche finie).")],
    )


def definition(auto):
    """Ce qui compte d'une automatisation, sans les identifiants tirés au hasard (le déclencheur en a un)."""
    d = auto.model_dump(mode="json", include={"name", "description", "enabled", "trigger", "actions",
                                               "actions_on_trigger", "actions_on_resolve"})
    d.get("trigger", {}).pop("id", None)
    return d


def enregistrer(nom, auto):
    """Crée, ou met à jour seulement si la définition a changé. Une mise à jour donne un nouvel identifiant au
    déclencheur et le serveur perd alors ce qu'il attendait (essai local du 19/12) : une exécution coupée juste avant un
    passage d'Ansible n'aurait jamais été vue sans battement."""
    from prefect.automations import Automation
    try:
        existante = Automation.read(name=nom)
    except ValueError:
        existante = None
    if existante is None:
        auto.create()
        return "créée"
    if definition(existante) == definition(auto):
        return "inchangée"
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
    for nom_auto, fabrique in ((NOM_ZOMBIE, automatisation_sans_battement), (NOM_REPLANIFIER, automatisation_replanifier)):
        print("AUTOMATION %s %s (reprise)" % (nom_auto, enregistrer(nom_auto, fabrique())))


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
    if definition(automatisation_sans_battement()) != definition(automatisation_sans_battement()):
        ko.append("définition stable")
    z = automatisation_sans_battement()
    if (z.trigger.posture.value != "Proactive" or set(z.trigger.after) != {"prefect.flow-run.heartbeat"}
            or z.trigger.within.total_seconds() < 3 * BATTEMENT_S or z.actions[0].state.value != "CRASHED"
            or z.trigger.match_related.root.get("prefect.resource.id") != "prefect.tag.reprise"):
        ko.append("automatisation sans battement")
    r = automatisation_replanifier()
    if (set(r.trigger.expect) != {"prefect.flow-run.Crashed"} or r.actions[0].state.value != "SCHEDULED"
            or r.trigger.match.root.get("prefect.run-count") != ["1", "2"]
            or r.trigger.match.root.get("prefect.state-message") != MESSAGE_SANS_BATTEMENT + "*"
            or r.trigger.match_related.root.get("prefect.resource.id") != "prefect.tag.reprise"):
        ko.append("automatisation de replanification")
    print("AUTOMATIONS_OK" if not ko else "AUTOMATIONS_KO " + ", ".join(ko))
    return 0 if not ko else 3


if __name__ == "__main__":
    if sys.argv[1:] == ["--tester"]:
        sys.exit(tester())
    if sys.argv[1:] == ["--appliquer"]:
        appliquer()
        sys.exit(0)
    raise SystemExit("usage : automations_prefect.py --appliquer | --tester")
