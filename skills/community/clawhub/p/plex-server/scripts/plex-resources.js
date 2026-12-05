'use strict';
/**
 * Parsing of the plex.tv resources list (https://plex.tv/api/resources) and the choice of the
 * connection that setup stores. Pure functions, no I/O.
 *
 * Every <Connection> is read from inside its own <Device> element, so a server's address can
 * never come from another device in the list. HTTPS connections are preferred; a plain-HTTP
 * connection is only returned when the caller explicitly allows it, because the Plex token
 * travels in a request header and plain HTTP exposes it to anyone on the network path.
 */

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };

// Named entities and decimal/hex character references, in one pass (so "&amp;#45;" stays "&#45;").
function decodeEntities(value) {
  return value.replace(/&(?:(amp|lt|gt|quot|apos)|#(\d{1,7})|#[xX]([0-9A-Fa-f]{1,6}));/g, (m, name, dec, hex) => {
    if (name) return ENTITIES[name];
    const cp = dec !== undefined ? Number(dec) : parseInt(hex, 16);
    return cp > 0 && cp <= 0x10FFFF ? String.fromCodePoint(cp) : m;
  });
}

// name="value" pairs of one XML start tag, in any order.
function attributes(tagBody) {
  const attrs = {};
  for (const m of tagBody.matchAll(/([A-Za-z_][\w.-]*)="([^"]*)"/g)) attrs[m[1]] = decodeEntities(m[2]);
  return attrs;
}

/**
 * Owned Plex Media Server devices, in the order plex.tv lists them, each with its own connections.
 * @returns {{index:number,name:string,product:string,version:string,platform:string,
 *   connections:{protocol:string,address:string,port:string,uri:string,local:boolean,relay:boolean}[]}[]}
 */
function parseResources(xml) {
  const servers = [];
  const deviceRe = /<Device\b([^>]*?)(?:\/>|>([\s\S]*?)<\/Device>)/g;
  for (const m of String(xml).matchAll(deviceRe)) {
    const device = attributes(m[1]);
    const provides = (device.provides || '').split(',');
    if (!provides.includes('server') || device.owned !== '1') continue;
    const connections = [];
    for (const c of (m[2] || '').matchAll(/<Connection\b([^>]*?)\/?>/g)) {
      const a = attributes(c[1]);
      if (!a.uri || !a.address) continue;
      connections.push({
        protocol: (a.protocol || (a.uri.startsWith('https:') ? 'https' : 'http')).toLowerCase(),
        address: a.address,
        port: a.port || '',
        uri: a.uri,
        local: a.local === '1',
        relay: a.relay === '1'
      });
    }
    servers.push({
      index: servers.length,
      name: device.name || 'unknown',
      product: device.product || 'unknown',
      version: device.productVersion || 'unknown',
      platform: device.platform || 'unknown',
      connections
    });
  }
  return servers;
}

/**
 * The connection setup should store for one server: HTTPS first (local, then remote, then relay),
 * and plain HTTP (local, then remote) only when allowHttp is true. Returns null when nothing fits.
 */
function chooseConnection(server, { allowHttp = false } = {}) {
  const conns = server.connections.filter(c => c.uri.startsWith(`${c.protocol}://`));
  const rank = (c) => (c.relay ? 2 : c.local ? 0 : 1);
  const byRank = (list) => [...list].sort((x, y) => rank(x) - rank(y));
  const https = byRank(conns.filter(c => c.protocol === 'https'));
  if (https.length) return https[0];
  if (!allowHttp) return null;
  const http = byRank(conns.filter(c => c.protocol === 'http' && !c.relay));
  return http[0] || null;
}

module.exports = { parseResources, chooseConnection };
