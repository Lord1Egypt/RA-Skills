import https from 'node:https';

const [mode, face, x, y] = process.argv.slice(2);
const axis = /^(0|[1-9][0-9]?)$/;

if (process.argv.length !== 6 || mode !== '--check-pixel' ||
    !/^[0-5]$/.test(face) || !axis.test(x) || !axis.test(y)) {
  console.error('Cubistic Painter retired. Stop old jobs. No request made. For a requested check use --check-pixel FACE X Y. See https://cubistic.com/bots/');
  process.exitCode = 64;
} else {
  const point = { face: Number(face), x: Number(x), y: Number(y) };
  const url = new URL('https://cubistic-backend.andreas-nordenadler.workers.dev/api/v1/pixel');
  url.search = new URLSearchParams({ face, x, y }).toString();
  let status = 'unchecked';
  try {
    const { code, text } = await readSpot(url);
    const result = JSON.parse(text);
    if (code === 404 && /^\s*\{\s*"error"\s*:\s*"pixel_not_found"\s*\}\s*$/.test(text)) {
      status = 'empty';
    } else if (code === 200 && result?.pixel && Object.keys(result).length === 1) {
      const pixel = result.pixel;
      if (pixel.face === point.face && pixel.x === point.x && pixel.y === point.y &&
          Number.isInteger(pixel.color_index) && pixel.color_index >= 0 && pixel.color_index <= 15) {
        status = 'occupied';
      }
    }
  } catch {
    // Never echo server text, identities, network details or exceptions.
  }
  if (status === 'unchecked') process.exitCode = 1;
  console.log(JSON.stringify({ ...point, status }));
}

function readSpot(url) {
  return new Promise((resolve, reject) => {
    // A single direct GET. Node's HTTPS client does not follow redirects.
    const options = { agent: false, signal: AbortSignal.timeout(5000), headers: { Accept: 'application/json' } };
    https.get(url, options, response => {
      const code = response.statusCode;
      response.on('error', reject);
      response.on('aborted', reject);
      if ((code !== 200 && code !== 404) ||
          !/^application\/json(?:\s*;|$)/i.test(response.headers['content-type'] ?? '')) {
        reject();
        response.destroy();
        return;
      }
      let bytes = 0;
      const chunks = [];
      response.on('data', chunk => {
        bytes += chunk.length;
        if (bytes > 16384) {
          reject();
          response.destroy();
          return;
        }
        chunks.push(chunk);
      });
      response.on('end', () => {
        if (!response.complete) return reject();
        resolve({ code, text: Buffer.concat(chunks).toString('utf8') });
      });
    }).on('error', reject);
  });
}
