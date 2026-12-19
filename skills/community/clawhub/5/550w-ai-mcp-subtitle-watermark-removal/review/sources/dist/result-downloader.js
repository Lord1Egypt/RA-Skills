"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.DownloadError = void 0;
exports.downloadResult = downloadResult;
const node_fs_1 = __importDefault(require("node:fs"));
const node_path_1 = __importDefault(require("node:path"));
const node_http_1 = __importDefault(require("node:http"));
const node_https_1 = __importDefault(require("node:https"));
const node_dns_1 = require("node:dns");
const node_net_1 = require("node:net");
const node_crypto_1 = require("node:crypto");
const node_stream_1 = require("node:stream");
const promises_1 = require("node:stream/promises");
const video_probe_1 = require("./video-probe");
class DownloadError extends Error {
    constructor(code, retryable = false) {
        super(code);
        this.code = code;
        this.retryable = retryable;
    }
}
exports.DownloadError = DownloadError;
const formats = {
    'image/jpeg': '.jpg', 'image/png': '.png', 'image/webp': '.webp',
    'video/mp4': '.mp4', 'video/quicktime': '.mov',
};
function fail(code, retry = false) { throw new DownloadError(code, retry); }
function safeUrl(raw) {
    try {
        return (0, video_probe_1.assertSafeVideoUrlSyntax)(raw);
    }
    catch {
        return fail('RESULT_URL_UNSAFE');
    }
}
function validHeader(file, mime) {
    const fd = node_fs_1.default.openSync(file, 'r');
    try {
        const stat = node_fs_1.default.fstatSync(fd);
        const head = Buffer.alloc(16), tail = Buffer.alloc(12);
        node_fs_1.default.readSync(fd, head, 0, 16, 0);
        if (stat.size >= 12)
            node_fs_1.default.readSync(fd, tail, 0, 12, stat.size - 12);
        if (mime === 'image/jpeg')
            return head[0] === 255 && head[1] === 216 && tail[10] === 255 && tail[11] === 217;
        if (mime === 'image/png')
            return head.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])) && tail.subarray(4, 8).toString() === 'IEND';
        if (mime === 'image/webp')
            return head.subarray(0, 4).toString() === 'RIFF' && head.subarray(8, 12).toString() === 'WEBP' && head.readUInt32LE(4) + 8 === stat.size;
        return head.subarray(4, 8).toString() === 'ftyp';
    }
    finally {
        node_fs_1.default.closeSync(fd);
    }
}
async function attempt(input, signal) {
    let url = safeUrl(input.resultUrl);
    for (let redirect = 0; redirect <= 3; redirect++) {
        const hostname = url.hostname.replace(/^\[|\]$/g, '');
        const records = (0, node_net_1.isIP)(hostname) ? [{ address: hostname, family: (0, node_net_1.isIP)(hostname) }] : await node_dns_1.promises.lookup(hostname, { all: true, verbatim: true });
        if (!records.length || records.some(r => (0, video_probe_1.isBlockedAddress)(r.address)))
            fail('RESULT_URL_UNSAFE');
        if (signal.aborted)
            fail('DOWNLOAD_TIMEOUT', true);
        // Pin the validated address into this connection, including every redirect (DNS rebinding safe).
        const address = records[0];
        const response = await new Promise((resolve, reject) => {
            const req = (url.protocol === 'https:' ? node_https_1.default : node_http_1.default).request(url, {
                method: 'GET', signal, headers: { 'User-Agent': '550W-Media/1.0', 'Accept': 'image/*,video/mp4,video/quicktime', 'Accept-Encoding': 'identity' },
                lookup: ((_host, options, callback) => options.all
                    ? callback(null, [address]) : callback(null, address.address, address.family)),
            }, resolve);
            const connectTimer = setTimeout(() => req.destroy(new DownloadError('DOWNLOAD_CONNECT_TIMEOUT', true)), 10000);
            req.on('socket', socket => {
                if (!socket.connecting)
                    clearTimeout(connectTimer);
                else
                    socket.once(url.protocol === 'https:' ? 'secureConnect' : 'connect', () => clearTimeout(connectTimer));
            });
            req.once('close', () => clearTimeout(connectTimer));
            req.setTimeout(15000, () => req.destroy(new DownloadError('DOWNLOAD_IDLE_TIMEOUT', true)));
            req.once('error', reject);
            req.end();
        });
        const status = response.statusCode || 0;
        if (status >= 300 && status < 400) {
            const location = response.headers.location;
            response.destroy();
            if (!location || redirect === 3)
                fail('RESULT_REDIRECT_INVALID');
            const next = safeUrl(new URL(location, url).href);
            if (url.protocol === 'https:' && next.protocol !== 'https:')
                fail('RESULT_URL_UNSAFE');
            url = next;
            continue;
        }
        if (status !== 200) {
            response.destroy();
            fail(status === 401 || status === 403 ? 'RESULT_ACCESS_DENIED' : status === 404 || status === 410 ? 'RESULT_EXPIRED_OR_MISSING' : 'RESULT_HTTP_ERROR', status === 429 || status >= 500);
        }
        const mime = String(response.headers['content-type'] || '').split(';')[0].trim().toLowerCase();
        const extension = formats[mime];
        if (!extension) {
            response.destroy();
            fail('RESULT_FORMAT_UNSUPPORTED');
        }
        const target = node_path_1.default.join(node_path_1.default.dirname(input.outputPath), node_path_1.default.basename(input.outputPath, node_path_1.default.extname(input.outputPath)) + extension);
        if (node_fs_1.default.existsSync(target)) {
            response.destroy();
            fail('OUTPUT_EXISTS');
        }
        const maximum = mime.startsWith('image/') ? 50 * 1024 * 1024 : 1024 * 1024 * 1024;
        const expected = response.headers['content-length'] === undefined ? null : Number(response.headers['content-length']);
        if (expected !== null && (!Number.isSafeInteger(expected) || expected < 1 || expected > maximum)) {
            response.destroy();
            fail('RESULT_SIZE_INVALID');
        }
        const temporary = node_path_1.default.join(node_path_1.default.dirname(target), '.550w-download-' + (0, node_crypto_1.randomUUID)() + '.part');
        let bytes = 0;
        let delivery;
        try {
            const measure = new node_stream_1.Transform({ transform(chunk, _encoding, callback) {
                    bytes += chunk.length;
                    callback(bytes > maximum ? new DownloadError('RESULT_SIZE_INVALID') : null, chunk);
                } });
            await (0, promises_1.pipeline)(response, measure, node_fs_1.default.createWriteStream(temporary, { flags: 'wx', mode: 0o600 }), { signal });
            if (!bytes || (expected !== null && expected !== bytes))
                fail('RESULT_INCOMPLETE', true);
            if (!validHeader(temporary, mime))
                fail('RESULT_CONTENT_INVALID');
            // link is atomic and refuses overwriting a file created while the download was in flight.
            node_fs_1.default.linkSync(temporary, target);
            delivery = { saved: true, filePath: target, contentType: mime, bytes, resultUrl: input.resultUrl };
            return delivery;
        }
        finally {
            // Host permissions can deny cleanup after the final file is already committed.
            // Never turn a successful delivery (or the original failure) into a cleanup error.
            try {
                node_fs_1.default.rmSync(temporary, { force: true });
            }
            catch {
                if (delivery)
                    Object.assign(delivery, { cleanupPending: true, temporaryPath: temporary, warningCode: 'TEMP_CLEANUP_DENIED' });
            }
        }
    }
    return fail('RESULT_REDIRECT_INVALID');
}
async function downloadResult(input) {
    if (!input || typeof input.resultUrl !== 'string' || input.resultUrl.length > 16384 || typeof input.outputPath !== 'string' || !node_path_1.default.isAbsolute(input.outputPath))
        fail('DOWNLOAD_INPUT_INVALID');
    safeUrl(input.resultUrl);
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 120000);
    try {
        for (let retry = 0; retry < 2; retry++) {
            try {
                return { ...await attempt(input, controller.signal), attempts: retry + 1 };
            }
            catch (error) {
                const e = error;
                const retryable = error instanceof DownloadError ? error.retryable : ['ECONNRESET', 'ETIMEDOUT', 'EPIPE', 'ERR_STREAM_PREMATURE_CLOSE'].includes(e.code || '');
                if (retry || !retryable || controller.signal.aborted)
                    throw error;
            }
        }
        return fail('DOWNLOAD_FAILED');
    }
    finally {
        clearTimeout(timer);
    }
}
//# sourceMappingURL=result-downloader.js.map