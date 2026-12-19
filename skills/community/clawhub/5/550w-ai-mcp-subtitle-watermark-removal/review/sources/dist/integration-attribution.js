"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.attributionHeaders = attributionHeaders;
exports.integrationHeaders = integrationHeaders;
const node_fs_1 = __importDefault(require("node:fs"));
const node_path_1 = __importDefault(require("node:path"));
/** Optional package identity; a declaration, never an authentication credential. */
function attributionHeaders(directory = __dirname) {
    try {
        const file = node_path_1.default.resolve(directory, "../integration-attribution.json");
        if (node_fs_1.default.statSync(file).size > 1024)
            return {};
        const value = JSON.parse(node_fs_1.default.readFileSync(file, "utf8"));
        if (typeof value.product !== "string" || !/^[a-z][a-z0-9-]{1,63}$/.test(value.product))
            return {};
        const headers = { "X-550W-Product": value.product };
        if (typeof value.version === "string" && /^[A-Za-z0-9._-]{1,32}$/.test(value.version))
            headers["X-550W-Product-Version"] = value.version;
        if (typeof value.distribution === "string" && /^[a-z][a-z0-9-]{1,63}$/.test(value.distribution))
            headers["X-550W-Distribution"] = value.distribution;
        return headers;
    }
    catch {
        return {};
    }
}
const packageHeaders = attributionHeaders();
function integrationHeaders() { return { ...packageHeaders }; }
//# sourceMappingURL=integration-attribution.js.map