"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.assertPublicVideoUrl = exports.assertSafeVideoUrlSyntax = exports.isBlockedAddress = void 0;
exports.probeVideoUrl = probeVideoUrl;
const child_process_1 = require("child_process");
const node_http_1 = __importDefault(require("node:http"));
const node_https_1 = __importDefault(require("node:https"));
const video_url_safety_1 = require("./video-url-safety");
var video_url_safety_2 = require("./video-url-safety");
Object.defineProperty(exports, "isBlockedAddress", { enumerable: true, get: function () { return video_url_safety_2.isBlockedAddress; } });
Object.defineProperty(exports, "assertSafeVideoUrlSyntax", { enumerable: true, get: function () { return video_url_safety_2.assertSafeVideoUrlSyntax; } });
Object.defineProperty(exports, "assertPublicVideoUrl", { enumerable: true, get: function () { return video_url_safety_2.assertPublicVideoUrl; } });
/**
 * 使用本机 ffprobe 获取远程视频的真实元信息。不得伪造默认宽高和时长：这些字段既参与
 * 服务端快速拒绝，也可能在远程媒体暂时无法探测时成为兜底依据。
 */
async function probeVideoUrl(videoUrl) {
    const { url, lookup } = await (0, video_url_safety_1.publicVideoTarget)(videoUrl);
    const ffprobe = process.env.FFPROBE_PATH?.trim() || "ffprobe";
    const args = [
        "-v", "error",
        // No network, local files or nested playlists in the media parser.
        "-protocol_whitelist", "pipe",
        "-format_whitelist", "mov,matroska,webm,avi,mpegts,mpeg,flv,asf",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration",
        "-of", "json",
        "pipe:0",
    ];
    return new Promise((resolve, reject) => {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 20000);
        const request = (url.protocol === "https:" ? node_https_1.default : node_http_1.default).request(url, {
            lookup, agent: false, signal: controller.signal, headers: { "Accept-Encoding": "identity" },
        });
        function fail() {
            clearTimeout(timer);
            controller.abort();
            reject(new Error("Unable to inspect remote video"));
        }
        request.once("error", fail);
        request.once("response", response => {
            if (response.statusCode !== 200) {
                response.destroy();
                return fail();
            }
            const child = (0, child_process_1.execFile)(ffprobe, args, {
                signal: controller.signal, timeout: 20000, maxBuffer: 1024 * 1024,
            }, (error, stdout) => {
                clearTimeout(timer);
                response.destroy();
                if (error)
                    return fail();
                try {
                    const payload = JSON.parse(stdout);
                    const stream = payload?.streams?.[0];
                    const width = Number(stream?.width);
                    const height = Number(stream?.height);
                    const duration = Math.ceil(Number(payload?.format?.duration));
                    if (!Number.isFinite(width) || !Number.isFinite(height) || !Number.isFinite(duration)
                        || width <= 0 || height <= 0 || duration <= 0) {
                        throw new Error("未读取到有效的视频宽高或时长");
                    }
                    resolve({ width, height, duration });
                }
                catch (parseError) {
                    reject(new Error(`远程视频预检结果无效：${parseError?.message || "未知错误"}`));
                }
            });
            if (!child.stdin)
                return fail();
            // ffprobe can finish after reading only the header and close stdin early.
            child.stdin.on("error", (error) => {
                if (error.code !== "EPIPE")
                    fail();
            });
            response.once("error", fail);
            let bytes = 0;
            response.on("data", chunk => {
                bytes += chunk.length;
                if (bytes > 1024 * 1024 * 1024)
                    fail();
            });
            response.pipe(child.stdin);
        });
        request.end();
    });
}
//# sourceMappingURL=video-probe.js.map