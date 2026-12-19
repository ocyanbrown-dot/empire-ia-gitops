### falcosidekick en image Docker officielle, tenu à sa part de CPU (FOCUS point 3, #239)

- Job falcosidekick en deux groupes : image officielle falcosecurity/falcosidekick (empreinte figée) avec
  cpu_hard_limit sur les machines de Falco qui ont Docker (le VPS), binaire officiel en raw_exec gardé sinon.
- Config rendue dans /secrets en 0600 à l'utilisateur 1234 de l'image ; même texte pour les deux groupes.
- Essai Nomad 2.1.1 + Docker du 19/12 09:46Z : sortie Webhook active, alerte Warning reçue par un faux Gatus avec le
  jeton, quota CFS posé. Ancien chemin gardé : le rôle falco relance l'unité tant que 127.0.0.1:2801/healthz ne répond
  pas.
