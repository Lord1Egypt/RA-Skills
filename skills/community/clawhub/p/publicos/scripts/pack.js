// Take everything your account hosts on its social server out in one file: channels, posts, comments,
// lists, files and the home page. The file is a pack another social server can take in (the app: Account >
// "Take my data with me" > "Bring a file in"), and it opens as a plain tar.
//   node pack.js [--out=<path>]     -> writes publicos-my-data-<day>.tar and prints what the server signed
// A server makes a limited number of packs for an account a month (ours: 2); asking again the same day
// gives the same pack and costs nothing. The server answers PACK_LIMIT with the day the next one can be made.
// It holds private things (private channels and files, your lists): keep it as you would keep the account.
const fs = require('fs');
const crypto = require('crypto');
const { sspUrl, fetchSame, assertPublic } = require('./chain.js');
const { sortKeys, wallet, UA } = require('./envelope.js');

function arg(name, dflt) { const a = process.argv.find(x => x.startsWith(`--${name}=`)); return a ? a.slice(name.length + 3) : dflt; }

// One signed POST; the answer as bytes (a block is not text).
async function signedPost(server, path, action, data) {
  const key = wallet();
  const env = { action, data: sortKeys(data), nonce: crypto.randomBytes(16).toString('hex'), session: key.address,
    target: `POST ${new URL(server).host}${path}`, timestamp: Math.floor(Date.now() / 1000) };
  env.signature = await key.signMessage(JSON.stringify(sortKeys(env)));
  const res = await fetchSame(server + path, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': UA }, body: JSON.stringify(env) });
  return { status: res.status, bytes: Buffer.from(await res.arrayBuffer()) };
}

(async () => {
  const account = process.env.PUBLICOS_ACCOUNT;
  if (!account) throw new Error('set PUBLICOS_ACCOUNT');
  const out = arg('out', `publicos-my-data-${new Date().toISOString().slice(0, 10)}.tar`);
  if (fs.existsSync(out)) throw new Error(`${out} is already there: move it away, or choose another name with --out=`);
  const server = await sspUrl(account); // your own social server, from the chain (PUBLICOS_SSP overrides)
  await assertPublic(server);
  const made = await signedPost(server, `/api/${account}/pack`, 'pack_account', { account_address: account });
  if (made.status !== 200) { console.log(made.status, made.bytes.toString().slice(0, 300)); process.exit(1); }
  const index = JSON.parse(JSON.parse(made.bytes.toString()).index);
  const part = out + '.part'; // it gets its name only when it is whole
  const file = fs.openSync(part, 'w', 0o600);
  let size = 0;
  for (let n = 0; n < index.blocks.length; n++) {
    const b = await signedPost(server, `/api/${account}/pack/block`, 'pack_block', { account_address: account, pack: index.pack, n });
    if (b.status !== 200) { console.log(b.status, b.bytes.toString().slice(0, 300)); process.exit(1); }
    if (crypto.createHash('sha256').update(b.bytes).digest('hex') !== index.blocks[n]) throw new Error(`block ${n} is not the one the server listed`);
    fs.writeSync(file, b.bytes); size += b.bytes.length;
  }
  // The end of the file: what the server signed, its length as 8 hex digits, and the mark.
  fs.writeSync(file, Buffer.concat([made.bytes, Buffer.from(made.bytes.length.toString(16).padStart(8, '0') + 'PPK1', 'ascii')]));
  fs.closeSync(file);
  fs.renameSync(part, out);
  console.log(`${out}: ${size} bytes in ${index.blocks.length} block(s), pack ${index.pack}, signed by ${index.ssp} on ${index.created_at}`);
})().catch(e => { console.error(e.message); process.exit(1); });
