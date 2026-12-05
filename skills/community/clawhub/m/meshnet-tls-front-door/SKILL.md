---
name: meshnet-tls-front-door
description: Put a TLS front door on a loopback-only service and reach it from your other devices over NordVPN Meshnet (not Tailscale) — local CA, SANs that match the name you type, binding scoped to the Meshnet interface, and a verification that proves the handshake rather than the port.
---

# A TLS front door over Meshnet

Use when a service binds `127.0.0.1` for safety (an agent gateway, a dashboard, an MCP HTTP server) and you want HTTPS from your laptop and phone **without** exposing it to the LAN and **without** adding Tailscale.

Meshnet is the useful piece here: it gives every device you own a stable `100.64.0.0/10` address and a `<host>.nord` name, using the NordVPN account you may already have. No second mesh product, no second account, no subnet router.

## First run — make the bind choice yourself

Before anything listens, decide what the network behind this box actually is. The two options are not a right answer and a wrong answer; they are a trade that depends on who shares your subnet.

**Option A — bind the Meshnet address only.** `<mesh-ip>:18790`. Nothing on the LAN can reach it, even by accident. **Cost:** if Meshnet is off, signed out, or the address changes, the front door is gone until it is back. The service stays up on loopback; only your access to it dies.

**Option B — bind `0.0.0.0` and put the boundary elsewhere.** Reachable from every interface, including Wi-Fi. **Correct when:** the subnet is private and not shared — your own router, your own devices, no guests, no untrusted tenants. **The boundary is then:** authentication on the service itself plus Meshnet membership, not the bind address. **Do not do this** on a shared network, a guest VLAN, a co-working space, student housing, or anything where a device you do not control can reach the port.

**How to tell:** can anyone else's device reach this host's LAN address? If yes, Option A. If the only other devices are yours and the Wi-Fi password is not shared, Option B is defensible — and you should be able to say what the auth boundary is before you choose it.

Whichever you pick, write it down where the next person will find it. A bind address is a decision, and an undocumented one reads as an accident.

## The shape

```
client ──TLS──▶ [meshnet IP]:18790 ──plain──▶ 127.0.0.1:18789
                        (proxy)                    (service)
```

The proxy terminates TLS and forwards bytes. The service keeps binding loopback, which is the point: nothing new listens on the LAN.

Three artifacts:

1. **A local CA** — one keypair, trusted by your own devices only.
2. **A server cert with SANs for every name you will type** — `<host>.nord` *and* the `100.x` address, because you will use both.
3. **A tiny cert server** (optional) — serves the CA's *public* cert over HTTP so a phone can install it without a cable.

## Build it

```bash
# 1. Meshnet address (NordVPN's interface is nordlynx on Linux, a utun on macOS)
ip -4 addr show nordlynx | grep -oP 'inet \K[\d.]+'        # linux
# macOS: ifconfig | awk '/^utun/{iface=$1} /inet 100\./{print iface, $2}'

# 2. CA (once)
openssl req -x509 -newkey rsa:2048 -sha256 -days 3650 -nodes \
  -keyout ca.key -out ca.crt -subj "/CN=home mesh CA"

# 3. Server key + CSR + cert with SANs that match what you type
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr \
  -subj "/CN=gateway.nord"
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial \
  -days 825 -sha256 -out server.crt \
  -extfile <(printf "subjectAltName=DNS:gateway.nord,IP:100.64.0.12")
cat server.key server.crt > server.pem     # single file is convenient for node
```

**The SAN list is the whole trick.** A cert for `gateway.nord` presented on `https://100.64.0.12` fails even though the connection is the same machine. Put every name you will actually use in the SAN.

## Run the proxy — bound to the mesh, not the world

```js
// tls-proxy.js — terminate TLS, forward to loopback
const tls = require('tls'), net = require('net'), fs = require('fs');
const PEM = process.env.PEM || './server.pem';
const LISTEN_HOST = process.env.LISTEN_HOST;
if (!LISTEN_HOST) throw new Error('set LISTEN_HOST to your mesh address (or 0.0.0.0 — see First run)');
const LISTEN_PORT = 18790, TARGET_HOST = '127.0.0.1', TARGET_PORT = 18789;

const server = tls.createServer({ key: fs.readFileSync(PEM), cert: fs.readFileSync(PEM) }, (client) => {
  const upstream = net.connect(TARGET_PORT, TARGET_HOST);
  upstream.on('connect', () => { client.pipe(upstream); upstream.pipe(client); });
  upstream.on('error', () => client.destroy());
  client.on('error', () => upstream.destroy());
});

// A handshake failure that prints nothing is indistinguishable from a client that never connected.
server.on('tlsClientError', (e, s) => {
  console.error(`[tls] handshake failed ${s?.remoteAddress}: ${e.code || e.message}`);
});

server.listen(LISTEN_PORT, LISTEN_HOST, () => {
  console.log(`listening https://${LISTEN_HOST}:${LISTEN_PORT} -> ${TARGET_HOST}:${TARGET_PORT}`);
});
```

Invoke the Meshnet address explicitly. `0.0.0.0` works and is the usual copy-paste, and it silently exposes the service on every interface including Wi-Fi — the failure looks like success.

Run it as a user service with `Restart=always`, and **order it after the mesh interface**: binding to a `100.x` address that does not exist yet fails at boot, and a crash loop at boot looks like "the proxy is broken" when the real cause is ordering.

## Trust the CA on the clients

Copy `ca.crt` to each device and install it as a trusted root (iOS: AirDrop the `.crt` and enable it under Certificate Trust Settings; macOS: Keychain, set to Always Trust; Linux: `/usr/local/share/ca-certificates/` + `update-ca-certificates`).

For phones, a one-file HTTP server on the mesh is easier than a cable:

```js
// cert-server.js — serves the PUBLIC cert only
const server = require('http').createServer((req, res) => {
  const p = require('path').join(__dirname, 'pub', req.url === '/' ? 'index.html' : req.url);
  if (!p.startsWith(require('path').join(__dirname, 'pub'))) { res.writeHead(404); return res.end(); }
  require('fs').createReadStream(p).on('error', () => { res.writeHead(404); res.end(); }).pipe(res);
});

// Same rule as the proxy: a hardcoded placeholder fails with EADDRNOTAVAIL on every other host.
const CERT_HOST = process.env.CERT_HOST;
if (!CERT_HOST) throw new Error('set CERT_HOST to the mesh address this cert server should bind');

server.listen(18791, CERT_HOST);
```

**Never serve `ca.key`.** Only the public `.crt` belongs on that endpoint.

## Verify the handshake, not the port

```bash
# 1. Does it answer with a trusted chain at the name you will use?
curl -sS --cacert ca.crt https://gateway.nord:18790/ -o /dev/null -w '%{http_code}\n'   # expect 200

# 2. Does the cert actually name that host?
openssl s_client -connect gateway.nord:18790 -servername gateway.nord -CAfile ca.crt </dev/null 2>/dev/null \
  | openssl x509 -noout -ext subjectAltName

# 3. Negative control: a client with an EMPTY trust store must fail
#    --cacert /dev/null forces that. Without it the curl uses the system store, which already
#    trusts your CA if you followed the install step — so the check passes for exactly the
#    reader who did the setup right, and its failure branch would prove nothing either.
curl -sS --cacert /dev/null https://gateway.nord:18790/ -o /dev/null -w '%{http_code}\n' || echo 'untrusted: refused (correct)'
```

A port check (`nc -z`) proves a socket exists, not that TLS works — a proxy with the wrong SAN or an expired cert still accepts TCP.

## Failure modes worth knowing

- **Bound `0.0.0.0` on a shared subnet** — reachable from the whole LAN, not just the mesh, and the page still loads, so nothing looks wrong. Correct on a private subnet with an auth boundary; exposure everywhere else. See First run.
- **SAN mismatch** — cert for `<host>.nord`, URL uses the `100.x` IP (or vice versa). Add both to the SAN.
- **`.nord` does not resolve** — Meshnet names resolve only on devices in the same mesh; a device that is signed out resolves nothing. Fall back to the IP, which must be in the SAN.
- **Meshnet address changed** — reissue the cert, or use the name and keep the IP as a secondary SAN. Do not disable verification to make it work.
- **Proxy starts before the interface** — bind fails, `Restart=always` loops. Order the unit after the mesh service, or retry binding with backoff.
- **CA private key on a web server** — anyone who fetches it can mint trusted certs for your mesh. Serve only the `.crt`.

## Done when

`curl --cacert ca.crt https://<name>:<port>/` returns the service's real response from a second device on the mesh, the SAN list contains every name you used, the proxy binds the `100.x` address, and a client with an empty trust store is refused.
