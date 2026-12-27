"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.UnsafeVideoUrlError = void 0;
exports.isBlockedAddress = isBlockedAddress;
exports.assertSafeVideoUrlSyntax = assertSafeVideoUrlSyntax;
exports.publicVideoTarget = publicVideoTarget;
exports.assertPublicVideoUrl = assertPublicVideoUrl;
const dns_1 = require("dns");
const net_1 = require("net");
class UnsafeVideoUrlError extends Error {
}
exports.UnsafeVideoUrlError = UnsafeVideoUrlError;
function isBlockedAddress(address) {
    const family = (0, net_1.isIP)(address);
    if (!family || address.includes("%"))
        return true;
    if (family === 6) {
        // Canonicalise compressed and padded forms before checking reserved prefixes.
        const value = new URL("http://[" + address + "]/").hostname.slice(1, -1);
        return !/^[23]/.test(value) || /^(2001:(:|db8:|2:)|2002:|3fff:)/.test(value);
    }
    const [a, b] = address.split(".").map(Number);
    return a === 0 || a === 10 || a === 127 || a >= 224
        || (a === 100 && b >= 64 && b <= 127)
        || (a === 169 && b === 254)
        || (a === 172 && b >= 16 && b <= 31)
        || (a === 192 && (b === 0 || b === 168))
        || (a === 198 && (b === 18 || b === 19 || b === 51))
        || (a === 203 && b === 0);
}
function assertSafeVideoUrlSyntax(videoUrl) {
    const parsed = new URL(videoUrl);
    if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password || parsed.hash || videoUrl.includes('\\')) {
        throw new UnsafeVideoUrlError("Only unauthenticated public HTTP(S) video URLs are allowed");
    }
    const hostname = parsed.hostname.toLowerCase().replace(/^\[|\]$/g, "").replace(/\.$/, "");
    if (hostname === "localhost" || hostname.endsWith(".localhost") || hostname.endsWith(".local") || hostname.endsWith(".internal")) {
        throw new UnsafeVideoUrlError("Local and private video URLs are not allowed");
    }
    if ((0, net_1.isIP)(hostname) && isBlockedAddress(hostname)) {
        throw new UnsafeVideoUrlError("The video URL must resolve only to public network addresses");
    }
    return parsed;
}
// Keep the URL hostname for Host and TLS verification. Only the checked IP may be dialled.
async function publicVideoTarget(videoUrl) {
    const url = assertSafeVideoUrlSyntax(videoUrl);
    const hostname = url.hostname.replace(/^\[|\]$/g, "");
    const family = (0, net_1.isIP)(hostname);
    const records = family ? [{ address: hostname, family }] : await dns_1.promises.lookup(hostname, { all: true, verbatim: true });
    if (!records.length || records.some(r => isBlockedAddress(r.address) || (0, net_1.isIP)(r.address) !== r.family)) {
        throw new UnsafeVideoUrlError("The video URL must resolve only to public network addresses");
    }
    const { address, family: selectedFamily } = records[0];
    const lookup = (_host, options, callback) => {
        if (options.all)
            callback(null, [{ address, family: selectedFamily }]);
        else
            callback(null, address, selectedFamily);
    };
    return { url, lookup };
}
async function assertPublicVideoUrl(videoUrl) {
    await publicVideoTarget(videoUrl);
}
//# sourceMappingURL=video-url-safety.js.map