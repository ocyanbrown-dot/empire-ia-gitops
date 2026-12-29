"""NIVEAU 1 : capteur StackStorm (tour) abonne au bus NATS du VPS ; regles fixes, zero modele. Protocole texte NATS, stdlib seule.
Jeton : fichier nats.token a cote du pack (jamais journalise) ; adresse du bus : nats.hote (ecrit par scripts/nats_rebrancher.py), defaut 100.64.0.1.
Panne du bus = reconnexion toutes les 10 s et trace dans le journal du capteur ; jamais d'arret silencieux."""
import json, os, socket, time
from st2reactor.sensor.base import Sensor

ICI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class GesteNatsSensor(Sensor):
    def setup(self):
        self._stop = False
        self._log = self.sensor_service.get_logger("GesteNatsSensor")

    def _lire(self, nom, defaut=""):
        try: return open(os.path.join(ICI, nom)).read().strip() or defaut
        except Exception: return defaut

    def run(self):
        while not self._stop:
            try:
                s = socket.create_connection((self._lire("nats.hote", "100.64.0.1"), 4222), timeout=8); s.settimeout(30); s.recv(4096)
                s.sendall(("CONNECT " + json.dumps({"auth_token": self._lire("nats.token"), "verbose": False}) + "\r\nSUB empire.gestes.> 1\r\nPING\r\n").encode())
                self._log.info("abonne a empire.gestes.>"); buf = b""
                while not self._stop:
                    try: morceau = s.recv(65536)
                    except socket.timeout: s.sendall(b"PING\r\n"); continue
                    if not morceau: raise ConnectionError("bus ferme")
                    buf += morceau
                    while b"\r\n" in buf:
                        ligne, reste = buf.split(b"\r\n", 1)
                        if ligne.startswith(b"PING"): s.sendall(b"PONG\r\n"); buf = reste; continue
                        if ligne.startswith(b"MSG "):
                            taille = int(ligne.split()[-1])
                            if len(reste) < taille + 2: break
                            corps = reste[:taille]; buf = reste[taille + 2:]
                            try: payload = json.loads(corps.decode())
                            except Exception: payload = {"id": "illisible", "geste": "?", "nouveau": corps[:80].decode("utf-8", "replace")}
                            self.sensor_service.dispatch(trigger="empire.geste_change", payload={k: payload.get(k) for k in ("id", "geste", "ancien", "nouveau")})
                            self._log.info("geste_change %s -> %s" % (payload.get("geste"), payload.get("nouveau")))
                            continue
                        buf = reste
            except Exception as e:
                self._log.warning("bus injoignable (%s) : nouvel essai dans 10 s" % type(e).__name__); time.sleep(10)

    def cleanup(self): self._stop = True
    def add_trigger(self, trigger): pass
    def update_trigger(self, trigger): pass
    def remove_trigger(self, trigger): pass
