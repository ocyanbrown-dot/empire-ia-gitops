# 176 shopify-mcp (serveur MCP communautaire GeLi2001/shopify-mcp, npm « shopify-mcp », MIT) : donne a Hermes l'acces a
# la boutique Shopify d'Ocyan par MCP (produits, commandes, clients). Decide par Ocyan (docs/DECISIONS.md [D-02], registre
# 176). Choix : serveur empaquete tiers officieux (rubrique natif/officiel > maison) qui passe par l'API Admin officielle
# de Shopify avec un jeton d'acces ; le MCP HEBERGE de Shopify (mcp.shopify.com) est le module distinct 245 (storefront,
# OAuth), pas celui-ci. Fiche : docs/SLO_MODULES.json, module 176. Pannes connues : docs/erreurs_connues/shopify_mcp.md.
#
# DORMANT (count = 0) EN ATTENTE DES CLES D'OCYAN. GeLi2001/shopify-mcp parle STDIO seulement et QUITTE (process.exit 1)
# sans SHOPIFY_ACCESS_TOKEN + MYSHOPIFY_DOMAIN. Ces cles vivent dans OpenBao (secret/data/fournisseurs/shopify :
# store_domain, admin_token), deposees par Ocyan (page coffre-web ou assistant). Tant qu'elles manquent, le lancer le
# ferait tomber en boucle : on le garde dormant (count=0, JAMAIS une contrainte meta.* absente). BASCULE en service :
#   1. Ocyan depose store_domain + admin_token dans secret/data/fournisseurs/shopify ;
#   2. le role OpenBao « shopify-mcp » (policy shopify-lecture) est applique une fois sur le vault vivant via le job
#      openbao-administration (meme etape en attente que coffre-web ; il est deja dans le bloc initialize d'openbao) ;
#   3. l'image est construite (job shopify-mcp-image -> 127.0.0.1:5000/empire-ia/shopify-mcp) ;
#   4. passer count = 1 (et activer le canari : slo/shopify-mcp.yaml + verite_slo + sonde Gatus, voir la fiche).
# Mis a count=1 AVANT les cles, la tache reste UP et reessaie la lecture OpenBao toutes les 60 s (preuve de cablage :
# identite -> login jwt-nomad -> lecture), sans jamais demarrer un shopify-mcp qui tomberait : elle n'abime rien.
#
# Reseau de l'hote sur la tour (image du registre local 127.0.0.1:5000, comme honcho/backstage ; OpenBao sur le maillage
# de la tour) : supergateway (pont stdio -> Streamable HTTP) ecoute sur l'adresse du maillage, port 8176, chemin /mcp.
# Hermes (VPS) et le canari le decouvrent par nomadService « shopify-mcp » (liaison any-to-any #1027), adresse
# ${meta.maillage_ip}. Aucune cle en dur, aucun secret dans l'image ni dans le job : le lanceur lit OpenBao au runtime
# (patron coffre-web : identite de charge Nomad -> auth/jwt-nomad/login role shopify-mcp -> lecture KV v2).
locals {
  # renovate: datasource=docker depName=127.0.0.1:5000/empire-ia/shopify-mcp
  # Image construite par nomad/jobs/shopify-mcp-image.nomad.hcl (node 22 + shopify-mcp@1.0.8 + supergateway@4.5.0).
  # A epingler en « tag@sha256 » par le play « Jobs Nomad » (comme honcho), etat ~/empire-ia/etat/shopify_mcp_image.txt.
  shopify_mcp_image = "127.0.0.1:5000/empire-ia/shopify-mcp:1.0.8-sg4.5.0"
}

job "shopify-mcp" {
  datacenters = ["empire"]
  type        = "service"
  priority    = 40

  group "mcp" {
    # DORMANT : 0 tant que les cles Shopify ne sont pas dans OpenBao (voir l'entete). Passer a 1 a la bascule.
    count = 0

    # contrainte : image du registre local 127.0.0.1:5000 (tour seulement, comme honcho) et OpenBao sur le maillage de la tour ; le plafond VPS 55 % l'ecarterait de toute facon ([F-18]).
    constraint {
      attribute = "${node.unique.name}"
      value     = "tour"
    }

    # Port fixe reserve dans Nomad (8176 = module 176) : supergateway y sert /mcp sur l'adresse du maillage.
    network {
      port "mcp" {
        static = 8176
      }
    }

    # Decouverte integree a Nomad (provider nomad, sans Consul) : Hermes et le canari lisent nomadService « shopify-mcp ».
    service {
      name     = "shopify-mcp"
      provider = "nomad"
      port     = "mcp"
      address  = "${meta.maillage_ip}"
      tags     = ["hermes", "mcp"]
    }

    # Sante par l'etat de la tache (aucun bloc check : hashicorp/nomad #28813, sonde provider nomad trop frequente).
    update {
      max_parallel      = 1
      health_check      = "task_states"
      min_healthy_time  = "20s"
      healthy_deadline  = "5m"
      progress_deadline = "10m"
      auto_revert       = true
    }

    restart {
      attempts = 5
      interval = "30m"
      delay    = "30s"
      mode     = "delay"
    }

    task "shopify-mcp" {
      driver       = "docker"
      kill_timeout = "15s"

      # Identite de charge Nomad presentee a OpenBao (meme aud « openbao » que coffre-web/depot-cles) : le fichier
      # /secrets/nomad_openbao.jwt est lu par le lanceur pour auth/jwt-nomad/login (role shopify-mcp, policy shopify-lecture).
      identity {
        name = "openbao"
        aud  = ["openbao"]
        file = true
        ttl  = "1h"
      }

      config {
        image        = "${local.shopify_mcp_image}"
        network_mode = "host"
        command      = "node"
        args         = ["/local/lancer.mjs"]
      }

      env {
        MESH_IP       = "${meta.maillage_ip}"
        MCP_PORT      = "${NOMAD_PORT_mcp}"
        OPENBAO_ROLE  = "shopify-mcp"
        OPENBAO_JWT   = "/secrets/nomad_openbao.jwt"
        OPENBAO_ADDR_FICHIER = "/local/addr"
        OPENBAO_MOUNT = "secret"
        OPENBAO_CHEMIN = "fournisseurs/shopify"
      }

      # Adresse d'OpenBao par le maillage (service discovery, liaison any-to-any #1027) plutot qu'en dur.
      template {
        destination = "local/addr"
        change_mode = "restart"
        data        = <<-EOT
        {{ range nomadService "openbao" }}http://{{ .Address }}:{{ .Port }}{{ end }}
        EOT
      }

      # Lanceur (stdlib Node seule, aucune dependance npm). Delimiteurs [[[ ]]] : le JS n'en contient aucun, donc il est
      # copie verbatim. Le JS n'utilise ni ${ } (HCL) ni { { } } (consul-template) : que de la concatenation. Il se
      # connecte a OpenBao avec le JWT de charge (login jwt-nomad role shopify-mcp), lit store_domain + admin_token, les
      # met dans l'environnement (SHOPIFY_ACCESS_TOKEN + MYSHOPIFY_DOMAIN, que supergateway transmet a l'enfant shopify-mcp
      # sans jamais les mettre en ligne de commande = pas de fuite dans ps), puis lance supergateway qui sert shopify-mcp
      # en Streamable HTTP sur le maillage. Cles absentes : il l'ecrit et reessaie dans 60 s (jamais de crash-loop).
      template {
        destination     = "local/lancer.mjs"
        change_mode     = "restart"
        left_delimiter  = "[[["
        right_delimiter = "]]]"
        data            = <<LANCEUR
import fs from 'node:fs';
import { spawn } from 'node:child_process';

const ROLE = process.env.OPENBAO_ROLE || 'shopify-mcp';
const JWT_FICHIER = process.env.OPENBAO_JWT || '/secrets/nomad_openbao.jwt';
const ADDR_FICHIER = process.env.OPENBAO_ADDR_FICHIER || '/local/addr';
const MOUNT = process.env.OPENBAO_MOUNT || 'secret';
const CHEMIN = process.env.OPENBAO_CHEMIN || 'fournisseurs/shopify';
const MESH_IP = process.env.MESH_IP || '127.0.0.1';
const MCP_PORT = process.env.MCP_PORT || '8176';

function jlog(msg) { process.stderr.write('[shopify-mcp/lanceur] ' + msg + '\n'); }
function dort(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

function openbaoAddr() {
  try {
    const a = fs.readFileSync(ADDR_FICHIER, 'utf8').trim();
    if (a) { return a.replace(/\/+$/, ''); }
  } catch (e) { /* fichier pas encore rendu */ }
  return 'http://' + MESH_IP + ':8200';
}

async function jeton(addr) {
  const jwt = fs.readFileSync(JWT_FICHIER, 'utf8').trim();
  const rep = await fetch(addr + '/v1/auth/jwt-nomad/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ role: ROLE, jwt: jwt }),
  });
  if (!rep.ok) { throw new Error('login jwt-nomad HTTP ' + rep.status); }
  const j = await rep.json();
  const tok = j && j.auth && j.auth.client_token;
  if (!tok) { throw new Error('login jwt-nomad sans client_token'); }
  return tok;
}

async function litCles(addr, tok) {
  const url = addr + '/v1/' + MOUNT + '/data/' + CHEMIN;
  const rep = await fetch(url, { headers: { 'X-Vault-Token': tok } });
  if (rep.status === 404) { return null; }
  if (!rep.ok) { throw new Error('lecture coffre HTTP ' + rep.status); }
  const j = await rep.json();
  const d = (j && j.data && j.data.data) || {};
  const domaine = d.store_domain || d.myshopify_domain || '';
  const token = d.admin_token || d.access_token || '';
  if (!domaine || !token) { return null; }
  return { domaine: domaine, token: token };
}

function sert(cles) {
  const env = Object.assign({}, process.env);
  env.SHOPIFY_ACCESS_TOKEN = cles.token;
  env.MYSHOPIFY_DOMAIN = cles.domaine;
  jlog('cles lues (domaine ' + cles.domaine.length + ' car., jeton ' + cles.token.length + ' car.) ; demarrage du pont');
  // Binaires installes globalement dans l'image (pas de npx, aucun fetch npm au runtime). supergateway lance shopify-mcp
  // en stdio et l'expose en Streamable HTTP ; il transmet notre environnement a l'enfant (SHOPIFY_ACCESS_TOKEN + MYSHOPIFY_DOMAIN).
  const args = ['--stdio', 'shopify-mcp',
    '--outputTransport', 'streamableHttp', '--host', MESH_IP, '--port', String(MCP_PORT),
    '--streamableHttpPath', '/mcp'];
  const enfant = spawn('supergateway', args, { stdio: 'inherit', env: env });
  enfant.on('exit', function (code) { jlog('supergateway termine, code ' + code); process.exit(code === null ? 1 : code); });
  enfant.on('error', function (e) { jlog('supergateway non lance : ' + e.message); process.exit(1); });
}

async function main() {
  jlog('demarrage ; coffre=' + openbaoAddr() + ' chemin=' + MOUNT + '/data/' + CHEMIN + ' maillage=' + MESH_IP + ':' + MCP_PORT);
  for (;;) {
    try {
      const addr = openbaoAddr();
      const tok = await jeton(addr);
      const cles = await litCles(addr, tok);
      if (cles) { sert(cles); return; }
      jlog('cles Shopify absentes du coffre (secret/data/' + CHEMIN + ') : attente du depot par Ocyan, re-essai dans 60 s');
    } catch (e) {
      jlog('cablage OpenBao en echec : ' + e.message + ' ; re-essai dans 60 s');
    }
    await dort(60000);
  }
}

main();
LANCEUR
      }

      # Serveur Node : petite part de la tour. cpu_hard_limit NON pose : une limite dure etrangle une app event-loop
      # mono-thread (SIGTERM 143, lecon #337). 256 Mo suffisent (node + shopify-mcp + supergateway, aucun rendu lourd).
      resources {
        cpu        = 200
        memory     = 256
        memory_max = 384
      }

      logs {
        max_files     = 2
        max_file_size = 5
      }
    }
  }
}
