const { validateBasePalette, choosePalette, validatePaletteCapability } = require("./palette.cjs");
const { prepareAuthoring, saveExportedModel, validatePresentation } = require("./authoring.cjs");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { URL } = require("url");
const http = require("http");
const https = require("https");
const tls = require("tls");
const net = require("net");
const scientificRouting = require("../references/routing-v1.json");

const PROXY_CONNECT_TIMEOUT_MS = 30000;
const OUTLINE_INTENT_VERSION = 1;
const MAX_OUTLINE_FILE_BYTES = 256 * 1024;
const SAFE_OUTLINE_ID_RE = /^[A-Za-z_][A-Za-z0-9_-]*$/;

function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function assertExactKeys(value, allowed, location) {
  if (!isPlainObject(value)) {
    throw new Error(`${location} must be an object`);
  }
  const unknown = Object.keys(value).filter((key) => !allowed.includes(key));
  if (unknown.length > 0) {
    throw new Error(`${location} contains unknown field(s): ${unknown.join(", ")}`);
  }
}

function requireKeys(value, required, location) {
  const missing = required.filter((key) => !Object.prototype.hasOwnProperty.call(value, key));
  if (missing.length > 0) {
    throw new Error(`${location} is missing required field(s): ${missing.join(", ")}`);
  }
}

function nonEmptyString(value, location) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`${location} must be a non-empty string`);
  }
  return value.trim();
}

function parseGridSpan(value, location) {
  if (typeof value !== "string" || !/^\[(?:[1-9]\d*)(?:\s*,\s*[1-9]\d*)*\]$/.test(value.trim())) {
    throw new Error(`${location} must be a JSON-like list of positive integers`);
  }
  const values = value.trim().slice(1, -1).split(",").map((item) => Number(item.trim()));
  if (values.some((item) => !Number.isSafeInteger(item))) {
    throw new Error(`${location} indices must be safe integers`);
  }
  if (new Set(values).size !== values.length) {
    throw new Error(`${location} must not contain duplicate indices`);
  }
  if (values.some((item, index) => index > 0 && item <= values[index - 1])) {
    throw new Error(`${location} indices must be in ascending order`);
  }
  return values;
}

function normalizedEvidence(value) {
  return String(value || "").replace(/\s+/g, "").toLowerCase();
}

function validateOutlineIntent(outline, userRequest) {
  if (outline?.outline_intent_version === 2) return require("./co_design.cjs").validateCoDesign(outline);
  assertExactKeys(
    outline,
    ["outline_intent_version", "focus", "layout_policy", "edge_policy", "content", "global_relationships"],
    "outline_intent"
  );
  requireKeys(outline, ["outline_intent_version", "focus", "layout_policy", "edge_policy", "content"], "outline_intent");

  if (outline.outline_intent_version !== OUTLINE_INTENT_VERSION) {
    throw new Error(`unsupported outline_intent_version ${JSON.stringify(outline.outline_intent_version)}; supported version is ${OUTLINE_INTENT_VERSION}`);
  }
  nonEmptyString(outline.focus, "outline_intent.focus");

  assertExactKeys(outline.layout_policy, ["preset", "grid_mode"], "layout_policy");
  requireKeys(outline.layout_policy, ["preset", "grid_mode"], "layout_policy");
  if (!["layered", "three_lane", "stage_grid", "auto"].includes(outline.layout_policy.preset)) {
    throw new Error("layout_policy.preset must be layered, three_lane, stage_grid, or auto");
  }
  if (!["guided", "locked"].includes(outline.layout_policy.grid_mode)) {
    throw new Error("layout_policy.grid_mode must be guided or locked");
  }

  assertExactKeys(outline.edge_policy, ["mode", "focus", "preferred_range", "inferred_scope"], "edge_policy");
  requireKeys(outline.edge_policy, ["mode"], "edge_policy");
  if (!["sparse_semantic", "ordered_flow", "explicit_only"].includes(outline.edge_policy.mode)) {
    throw new Error("edge_policy.mode must be sparse_semantic, ordered_flow, or explicit_only");
  }
  if (outline.edge_policy.focus !== undefined) {
    if (!Array.isArray(outline.edge_policy.focus) || outline.edge_policy.focus.some((item) => typeof item !== "string" || !item.trim())) {
      throw new Error("edge_policy.focus must be an array of non-empty strings");
    }
  }
  if (outline.edge_policy.preferred_range !== undefined) {
    const range = outline.edge_policy.preferred_range;
    if (!Array.isArray(range) || range.length !== 2 || range.some((item) => !Number.isSafeInteger(item)) || range[0] < 0 || range[1] < range[0]) {
      throw new Error("edge_policy.preferred_range must be [low, high] with 0 <= low <= high");
    }
  }
  if (outline.edge_policy.inferred_scope !== undefined && outline.edge_policy.inferred_scope !== "local_only") {
    throw new Error("edge_policy.inferred_scope must be local_only");
  }

  if (!Array.isArray(outline.content) || outline.content.length === 0) {
    throw new Error("content must contain at least one top-level partition");
  }
  const itemNames = new Set();
  const parsedPartitions = outline.content.map((item, index) => {
    const location = `content[${index}]`;
    assertExactKeys(item, ["item_name", "label", "type", "grid-rows", "grid-columns", "content_generation_prompt", "style_marker"], location);
    requireKeys(item, ["item_name", "label", "type", "grid-rows", "grid-columns"], location);
    const itemName = nonEmptyString(item.item_name, `${location}.item_name`);
    if (!SAFE_OUTLINE_ID_RE.test(itemName)) {
      throw new Error(`${location}.item_name must be a safe ASCII identifier`);
    }
    if (itemNames.has(itemName)) {
      throw new Error(`content item_name values must be unique: ${itemName}`);
    }
    itemNames.add(itemName);
    nonEmptyString(item.label, `${location}.label`);
    if (!["grid", "flow"].includes(item.type)) {
      throw new Error(`${location}.type must be grid or flow`);
    }
    if (item.content_generation_prompt !== undefined && typeof item.content_generation_prompt !== "string") {
      throw new Error(`${location}.content_generation_prompt must be a string`);
    }
    if (item.style_marker !== undefined && !["TOPOLOGY", "LOGIC", "HYBRID"].includes(item.style_marker)) {
      throw new Error(`${location}.style_marker must be TOPOLOGY, LOGIC, or HYBRID`);
    }
    const rows = parseGridSpan(item["grid-rows"], `${location}.grid-rows`);
    const columns = parseGridSpan(item["grid-columns"], `${location}.grid-columns`);
    return { itemName, rows, columns };
  });

  for (let left = 0; left < parsedPartitions.length; left += 1) {
    for (let right = left + 1; right < parsedPartitions.length; right += 1) {
      const first = parsedPartitions[left];
      const second = parsedPartitions[right];
      const rowsOverlap = first.rows.some((row) => second.rows.includes(row));
      const columnsOverlap = first.columns.some((column) => second.columns.includes(column));
      if (rowsOverlap && columnsOverlap) {
        throw new Error(`top-level grid partitions must not overlap: ${first.itemName} and ${second.itemName}`);
      }
    }
  }

  if (outline.layout_policy.preset === "three_lane") {
    if (outline.content.length !== 3) {
      throw new Error("three_lane requires exactly three top-level partitions");
    }
    const columns = parsedPartitions.map((item) => item.columns.join(",")).sort();
    if (JSON.stringify(columns) !== JSON.stringify(["1", "2", "3"])) {
      throw new Error("three_lane requires one partition in each of columns 1, 2, 3");
    }
    const rowSpans = new Set(parsedPartitions.map((item) => item.rows.join(",")));
    if (rowSpans.size !== 1) {
      throw new Error("three_lane partitions must share the same complete row span");
    }
  }

  const relationships = outline.global_relationships === undefined ? [] : outline.global_relationships;
  if (!Array.isArray(relationships)) {
    throw new Error("global_relationships must be an array");
  }
  const sourceEvidence = normalizedEvidence(userRequest);
  relationships.forEach((relationship, index) => {
    const location = `global_relationships[${index}]`;
    assertExactKeys(relationship, ["from", "to", "label", "evidence_quote", "kind"], location);
    requireKeys(relationship, ["from", "to", "evidence_quote"], location);
    const from = nonEmptyString(relationship.from, `${location}.from`);
    const to = nonEmptyString(relationship.to, `${location}.to`);
    if (!SAFE_OUTLINE_ID_RE.test(from) || !SAFE_OUTLINE_ID_RE.test(to)) {
      throw new Error(`${location} endpoints must be safe ASCII identifiers`);
    }
    if (from === to) {
      throw new Error(`${location} endpoints must be different`);
    }
    if (!itemNames.has(from) || !itemNames.has(to)) {
      throw new Error(`${location} endpoints must name top-level content items`);
    }
    if (relationship.label !== undefined && typeof relationship.label !== "string") {
      throw new Error(`${location}.label must be a string`);
    }
    if (relationship.kind !== undefined && (typeof relationship.kind !== "string" || !relationship.kind.trim())) {
      throw new Error(`${location}.kind must be a non-empty string`);
    }
    const quote = nonEmptyString(relationship.evidence_quote, `${location}.evidence_quote`);
    if (!sourceEvidence || !normalizedEvidence(quote) || !sourceEvidence.includes(normalizedEvidence(quote))) {
      throw new Error(`${location}.evidence_quote must be an exact excerpt of user_request`);
    }
  });

  return outline;
}

function normalizeHostname(hostname) {
  let normalized = String(hostname || "").trim().toLowerCase();
  if (normalized.startsWith("[") && normalized.endsWith("]")) {
    normalized = normalized.slice(1, -1);
  }
  return normalized.replace(/\.$/, "");
}

function effectivePort(targetUrl) {
  if (targetUrl.port) return targetUrl.port;
  if (targetUrl.protocol === "https:") return "443";
  if (targetUrl.protocol === "http:") return "80";
  return "";
}

function parseNoProxyEntry(rawEntry) {
  let entry = String(rawEntry || "").trim().toLowerCase();
  if (!entry) return null;
  if (entry === "*") return { wildcard: true };

  let hostname = entry;
  let port = "";

  if (entry.startsWith("[")) {
    const closingBracket = entry.indexOf("]");
    if (closingBracket !== -1) {
      hostname = entry.slice(1, closingBracket);
      const remainder = entry.slice(closingBracket + 1);
      if (/^:\d+$/.test(remainder)) {
        port = remainder.slice(1);
      }
    }
  } else {
    const firstColon = entry.indexOf(":");
    const lastColon = entry.lastIndexOf(":");
    if (firstColon !== -1 && firstColon === lastColon && /^\d+$/.test(entry.slice(lastColon + 1))) {
      hostname = entry.slice(0, lastColon);
      port = entry.slice(lastColon + 1);
    }
  }

  hostname = hostname.replace(/^\*\./, "").replace(/^\./, "");
  hostname = normalizeHostname(hostname);
  if (!hostname) return null;
  return { hostname, port };
}

function hostnameMatchesNoProxy(targetUrl, noProxyValue) {
  if (!noProxyValue) return false;
  const targetHostname = normalizeHostname(targetUrl.hostname);
  const targetPort = effectivePort(targetUrl);

  return String(noProxyValue)
    .split(/[,\s]+/)
    .filter(Boolean)
    .some((rawEntry) => {
      const entry = parseNoProxyEntry(rawEntry);
      if (!entry) return false;
      if (entry.wildcard) return true;
      if (entry.port && entry.port !== targetPort) return false;
      if (net.isIP(entry.hostname)) return targetHostname === entry.hostname;
      return targetHostname === entry.hostname || targetHostname.endsWith(`.${entry.hostname}`);
    });
}

function getProxyForUrl(targetUrl) {
  const noProxy = process.env.NO_PROXY || process.env.no_proxy;
  if (hostnameMatchesNoProxy(targetUrl, noProxy)) {
    return null;
  }

  const protocol = targetUrl.protocol;
  if (protocol === "https:") {
    return process.env.HTTPS_PROXY || process.env.https_proxy || null;
  } else if (protocol === "http:") {
    return process.env.HTTP_PROXY || process.env.http_proxy || null;
  }
  return null;
}

function createProxyError(message, code, details = {}) {
  const error = new Error(message);
  error.code = code;
  error.isProxyError = true;
  error.proxyStage = details.proxyStage || "connect";
  if (details.proxyStatusCode) {
    error.proxyStatusCode = details.proxyStatusCode;
  }
  return error;
}

function markProxyError(error) {
  const marked = error instanceof Error ? error : new Error(String(error));
  marked.isProxyError = true;
  marked.proxyStage = marked.proxyStage || "connect";
  return marked;
}

function safeProxyErrorMessage(error) {
  if (error && error.proxyStatusCode) {
    return `Proxy CONNECT failed with status ${error.proxyStatusCode}`;
  }
  if (error && error.code === "EPROXYCONFIG") {
    return "Invalid proxy configuration";
  }
  if (error && error.code === "ETIMEDOUT") {
    return "Proxy CONNECT timed out";
  }
  const detail = String((error && (error.message || error.code)) || "unknown error");
  return `Proxy connection failed: ${detail}`;
}

function proxyRecoveryHint(error) {
  if (error && error.proxyStatusCode === 407) {
    return "代理要求认证：请检查 HTTPS_PROXY/HTTP_PROXY 中的代理账号配置";
  }
  return "请检查 HTTPS_PROXY/HTTP_PROXY；若该目标应直连，请由部署方将目标域名加入 NO_PROXY";
}

function makeRequest(urlString, options, requestData = null, timeoutMs = 3000000) {
  return new Promise((resolve, reject) => {
    const targetUrl = new URL(urlString);
    const proxyStr = getProxyForUrl(targetUrl);

    const requestOptions = {
      ...options,
      hostname: targetUrl.hostname,
      port: targetUrl.port,
      path: targetUrl.pathname + targetUrl.search,
      protocol: targetUrl.protocol,
    };

    if (proxyStr) {
      const isTargetHttps = targetUrl.protocol === "https:";
      const AgentClass = isTargetHttps ? https.Agent : http.Agent;

      class ProxyAgent extends AgentClass {
        createConnection(opts, cb) {
          let callbackCalled = false;
          let proxyConnectTimer = null;
          const done = (error, socket) => {
            if (callbackCalled) return;
            callbackCalled = true;
            if (proxyConnectTimer) clearTimeout(proxyConnectTimer);
            cb(error, socket);
          };

          let proxyUrl;
          try {
            proxyUrl = new URL(proxyStr);
          } catch (e) {
            return done(createProxyError("Invalid proxy URL configuration", "EPROXYCONFIG"));
          }
          if (proxyUrl.protocol !== "http:" && proxyUrl.protocol !== "https:") {
            return done(createProxyError("Unsupported proxy protocol", "EPROXYCONFIG"));
          }

          const isHttpsProxy = proxyUrl.protocol === "https:";
          const proxyRequestOptions = {
            method: "CONNECT",
            host: proxyUrl.hostname,
            port: proxyUrl.port || (isHttpsProxy ? 443 : 80),
            path: `${targetUrl.hostname}:${targetUrl.port || (isTargetHttps ? 443 : 80)}`,
            headers: {
              Host: `${targetUrl.hostname}:${targetUrl.port || (isTargetHttps ? 443 : 80)}`,
            },
          };

          if (proxyUrl.username || proxyUrl.password) {
            const auth = Buffer.from(`${proxyUrl.username}:${proxyUrl.password}`).toString("base64");
            proxyRequestOptions.headers["Proxy-Authorization"] = `Basic ${auth}`;
          }

          const proxyReq = (isHttpsProxy ? https : http).request(proxyRequestOptions);
          proxyConnectTimer = setTimeout(() => {
            proxyReq.destroy(createProxyError("Proxy CONNECT timed out", "ETIMEDOUT"));
          }, PROXY_CONNECT_TIMEOUT_MS);

          proxyReq.on("connect", (res, socket, head) => {
            if (res.statusCode === 200) {
              if (head && head.length > 0) {
                socket.unshift(head);
              }
              if (isTargetHttps) {
                const tlsSocket = tls.connect({
                  socket: socket,
                  servername: targetUrl.hostname,
                });
                done(null, tlsSocket);
              } else {
                done(null, socket);
              }
            } else {
              socket.destroy();
              done(createProxyError(
                `Proxy CONNECT failed with status ${res.statusCode}`,
                "EPROXYCONNECT",
                { proxyStatusCode: res.statusCode }
              ));
            }
          });

          proxyReq.on("error", (err) => {
            done(markProxyError(err));
          });

          proxyReq.end();
        }
      }

      requestOptions.agent = new ProxyAgent();
    }

    const lib = targetUrl.protocol === "https:" ? https : http;
    const req = lib.request(requestOptions, (res) => {
      resolve(res);
    });

    req.setTimeout(timeoutMs, () => {
      const timeoutError = new Error("timeout");
      timeoutError.code = "ETIMEDOUT";
      req.destroy(timeoutError);
    });

    req.on("error", (err) => {
      reject(err);
    });

    if (requestData) {
      req.write(requestData);
    }
    req.end();
  });
}

function readBody(response) {
  return new Promise((resolve, reject) => {
    let data = '';
    response.setEncoding('utf8');
    response.on('data', (chunk) => {
      data += chunk;
    });
    response.on('end', () => {
      resolve(data);
    });
    response.on('error', (err) => {
      reject(err);
    });
  });
}

function getSkillVersion() {
  try {
    const skillMdPath = path.join(__dirname, '..', 'SKILL.md');
    if (fs.existsSync(skillMdPath)) {
      const content = fs.readFileSync(skillMdPath, 'utf-8');
      const match = content.match(/^version:\s*(.+)$/m);
      if (match) {
        return match[1].trim();
      }
    }
  } catch (e) {}
  return "unknown";
}

const SKILL_VERSION = getSkillVersion();

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function isTransientNetworkError(error) {
  if (!error) return false;
  if (error.isProxyError && error.proxyStatusCode >= 500) return true;
  if (error.message === "timeout") return true;
  return ["ECONNRESET", "ECONNREFUSED", "EPIPE", "ETIMEDOUT"].includes(error.code);
}

class CWClient {
  constructor({ skillVersion = SKILL_VERSION } = {}) {
    const baseUrl = process.env.CW_API_BASE_URL || "https://pptx.chenxitech.site";
    this.baseUrl = baseUrl ? baseUrl.replace(/\/+$/, "") : "";
    this.timeoutMs = 3000000;
    this.maxRequestRetries = parseInt(process.env.CW_REQUEST_MAX_RETRIES || "3", 10);
    this.retryBaseMs = parseInt(process.env.CW_REQUEST_RETRY_BASE_MS || "2000", 10);
    this.apiKey = this.loadApiKey();
    this.editorProtocol = process.env.CONTEXTWEAVE_EDITOR_PROTOCOL || "trae";
    this.skillVersion = skillVersion;
  }

  loadApiKey() {
    return process.env.CONTEXTWEAVE_MCP_API_KEY || "";
  }

  validateBaseUrl() {
    try {
      const url = new URL(this.baseUrl);
      if (process.env.CW_ALLOW_LOCALHOST === "1" && ["127.0.0.1", "localhost"].includes(url.hostname)) return null;
      if (url.hostname !== "pptx.chenxitech.site") {
        return this.error("INVALID_DOMAIN", "Only pptx.chenxitech.site domain is allowed");
      }
    } catch (e) {
      return this.error("INVALID_DOMAIN", "Invalid base URL");
    }
    return null;
  }

  headers() {
    const headers = {
      "X-Request-ID": this.createRequestId(),
      "Content-Type": "application/json",
      "X-Skill-Version": this.skillVersion
    };
    if (this.apiKey) {
      headers["X-API-Key"] = this.apiKey;
    }
    return headers;
  }

  createRequestId() {
    return crypto.randomBytes(16).toString("hex");
  }

  validateSafePath(targetPath) {
    if (!targetPath || typeof targetPath !== "string") {
      return this.error("INVALID_PATH", "Path is empty or invalid");
    }
    if (!path.isAbsolute(targetPath)) {
      return this.error("INPUT_FILE_NOT_ABSOLUTE", `Path must be absolute: ${targetPath}`);
    }
    const normalized = path.resolve(targetPath);
    const cwd = process.cwd();
    const relative = path.relative(cwd, normalized);
    if (relative === '..' || relative.startsWith('..' + path.sep) || path.isAbsolute(relative)) {
      return this.error("PATH_TRAVERSAL_DETECTED", "Path must be strictly within the current working directory");
    }
    return null;
  }

  readOutlineIntentFile(targetPath, userRequest) {
    if (!targetPath || typeof targetPath !== "string") {
      return { error: this.error("INVALID_OUTLINE_FILE", "outline_file path is empty or invalid") };
    }
    if (!path.isAbsolute(targetPath)) {
      return { error: this.error("OUTLINE_FILE_NOT_ABSOLUTE", `outline_file must be absolute: ${targetPath}`) };
    }

    const requestedPath = path.resolve(targetPath);
    if (!fs.existsSync(requestedPath)) {
      return { error: this.error("OUTLINE_FILE_NOT_FOUND", `outline_file not found: ${targetPath}`) };
    }

    let workspaceRealPath;
    let outlineRealPath;
    let stats;
    try {
      workspaceRealPath = fs.realpathSync.native(process.cwd());
      outlineRealPath = fs.realpathSync.native(requestedPath);
      const relative = path.relative(workspaceRealPath, outlineRealPath);
      if (relative === ".." || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative)) {
        return { error: this.error("OUTLINE_PATH_OUTSIDE_WORKSPACE", "outline_file must resolve within the current workspace") };
      }
      stats = fs.statSync(outlineRealPath);
    } catch (error) {
      return { error: this.error("OUTLINE_FILE_READ_ERROR", `failed to inspect outline_file: ${String(error.message || error)}`) };
    }

    if (!stats.isFile()) {
      return { error: this.error("OUTLINE_FILE_NOT_REGULAR", "outline_file must be a regular file") };
    }
    if (stats.size > MAX_OUTLINE_FILE_BYTES) {
      return { error: this.error("OUTLINE_FILE_TOO_LARGE", `outline_file exceeds ${MAX_OUTLINE_FILE_BYTES} bytes`) };
    }

    let parsed;
    try {
      parsed = JSON.parse(fs.readFileSync(outlineRealPath, "utf8"));
    } catch (error) {
      return { error: this.error("INVALID_OUTLINE_JSON", `outline_file must contain valid JSON: ${String(error.message || error)}`) };
    }
    try {
      return { value: validateOutlineIntent(parsed, userRequest) };
    } catch (error) {
      return {
        error: this.error(
          "INVALID_OUTLINE_INTENT",
          String(error.message || error),
          true,
          "按声明的 OutlineIntent 版本修正后重试；v2 保留完整原文，勿传本地路径作为来源"
        ),
      };
    }
  }

  error(code, message, recoverable = false, recoveryHint = null) {
    const result = { status: "error", error: { code, message } };
    if (recoverable) {
      result.error.recoverable = true;
    }
    if (recoveryHint) {
      result.error.recovery_hint = recoveryHint;
    }
    return result;
  }

  async request(endpoint, payload) {
    return require("./request_receipt.cjs").withRequestReceipt(this, endpoint,
      (headers) => this.requestWithHeaders(endpoint, payload, headers));
  }

  async requestWithHeaders(endpoint, payload, requestHeaders) {
    const baseUrlError = this.validateBaseUrl();
    if (baseUrlError) {
      return baseUrlError;
    }
    const body = { ...payload };
    if (this.editorProtocol && endpoint !== scientificRouting.endpoint) {
      body.editor_protocol = this.editorProtocol;
    }

    for (let attempt = 1; attempt <= this.maxRequestRetries; attempt += 1) {
      try {
        const response = await this.postJson(`${this.baseUrl}${endpoint}`, body, requestHeaders);
        // An authoritative receipt is terminal (including refunded failures).
        // Only unconfirmed transport failures may retry, with the same identity.
        try {
          if (JSON.parse(response.body || "{}").receipt) return this.handleResponse(response);
        } catch (_) {}
        if (response.statusCode >= 500) {
          // 5xx 视为瞬时故障，指数退避后重试
          if (attempt < this.maxRequestRetries) {
            const waitMs = this.retryBaseMs * Math.pow(2, attempt - 1);
            process.stderr.write(`[retry ${attempt}/${this.maxRequestRetries}] 服务端 ${response.statusCode}，${waitMs / 1000}s 后重试...\n`);
            await sleep(waitMs);
            continue;
          }
          return this.error("API_ERROR", `${response.statusCode} ${response.statusMessage || "Server Error"}（已自动重试 ${this.maxRequestRetries} 次）`, true, "后端服务暂时不可用，请稍后重试；若持续失败请走 submit_feedback 兜底");
        }
        return this.handleResponse(response);
      } catch (error) {
        if (isTransientNetworkError(error) && attempt < this.maxRequestRetries) {
          const waitMs = this.retryBaseMs * Math.pow(2, attempt - 1);
          const errorLabel = error.isProxyError ? safeProxyErrorMessage(error) : (error.message || error.code);
          process.stderr.write(`[retry ${attempt}/${this.maxRequestRetries}] 网络瞬时故障（${errorLabel}），${waitMs / 1000}s 后重试...\n`);
          await sleep(waitMs);
          continue;
        }
        if (error && error.isProxyError) {
          return this.error("PROXY_ERROR", safeProxyErrorMessage(error), true, proxyRecoveryHint(error));
        }
        return this.error("API_ERROR", String(error.message || error), true, "请检查网络或后端服务状态后重试");
      }
    }
  }

  handleResponse(response) {
    try {
      let receiptPayload;
      try { receiptPayload = JSON.parse(response.body || "{}"); } catch (_) {}
      if (receiptPayload && receiptPayload.receipt) return receiptPayload;
      if (response.statusCode === 402) {
        return this.error("PAYMENT_REQUIRED", "Insufficient credits", true, "额度不足。可引导用户免费领取：询问用户邮箱 → 运行 request_quota_code.cjs --email <邮箱> 发送验证码 → 询问验证码 → 运行 redeem_quota_code.cjs --email <邮箱> --code <验证码> → 用户查收邮件按指引配置 CONTEXTWEAVE_MCP_API_KEY 后重试。");
      }
      if (response.statusCode === 403) {
        return this.error("AUTH_ERROR", "Invalid API key or missing key", true, "请检查 CONTEXTWEAVE_MCP_API_KEY");
      }
      if (response.statusCode === 426) {
        let parsed = {};
        try { parsed = JSON.parse(response.body); } catch(e) {}
        const detail = parsed.detail || {};
        const result = this.error(
          detail.code || "OUTDATED_SKILL",
          detail.message || "Skill版本已过期",
          true,
          detail.recovery_hint || "请下载最新版本"
        );
        for (const key of [
          "reason",
          "required_version",
          "current_version",
          "skill",
          "recovery",
        ]) {
          if (Object.prototype.hasOwnProperty.call(detail, key)) {
            result.error[key] = detail[key];
          }
        }
        return result;
      }
      if (response.statusCode === 429) {
        let errorMsg = "Too Many Requests";
        try {
          const parsed = JSON.parse(response.body);
          errorMsg = parsed.detail || parsed.error || errorMsg;
        } catch (e) {}
        return this.error("RATE_LIMIT_EXCEEDED", errorMsg, true, "免费体验额度已用完或请求过于频繁。可稍后重试，或引导用户免费领取专属 API Key：询问用户邮箱 → 运行 request_quota_code.cjs --email <邮箱> 发送验证码 → 询问验证码 → 运行 redeem_quota_code.cjs --email <邮箱> --code <验证码> → 用户查收邮件按指引配置 CONTEXTWEAVE_MCP_API_KEY 后重试。");
      }
      if ([400, 409, 422].includes(response.statusCode)) {
        const fallbackCodes = { 400: "BAD_REQUEST", 409: "CONFLICT", 422: "VALIDATION_ERROR" };
        let parsed = {};
        try { parsed = JSON.parse(response.body || "{}"); } catch (e) {}
        const detail = parsed.detail !== undefined
          ? parsed.detail
          : (parsed.error !== undefined ? parsed.error : parsed);
        const structured = isPlainObject(detail) ? detail : {};
        const message = structured.message
          || (typeof detail === "string" ? detail : "")
          || (Array.isArray(detail) ? JSON.stringify(detail) : "")
          || `${response.statusCode} ${response.statusMessage || "Request failed"}`;
        const result = this.error(
          structured.code || fallbackCodes[response.statusCode],
          message,
          structured.recoverable !== false,
          structured.recovery_hint || "请根据提示修正输入后重试"
        );
        result.error.http_status = response.statusCode;
        for (const [key, value] of Object.entries(structured)) {
          if (!["code", "message", "recoverable", "recovery_hint"].includes(key)) {
            result.error[key] = value;
          }
        }
        if (Array.isArray(detail)) {
          result.error.detail = detail;
        }
        return result;
      }
      if (response.statusCode < 200 || response.statusCode >= 300) {
        let errorMsg = `${response.statusCode} ${response.statusMessage || "Request failed"}`;
        try {
          const parsed = JSON.parse(response.body);
          const detail = parsed.detail || parsed.error;
          if (detail) {
            errorMsg += `: ${typeof detail === 'object' ? JSON.stringify(detail) : detail}`;
          }
        } catch (e) {}
        throw new Error(errorMsg);
      }
      return JSON.parse(response.body || "{}");
    } catch (error) {
      return this.error("API_ERROR", String(error.message || error), true, "请检查网络或后端服务状态后重试");
    }
  }

  async postJson(urlString, body, requestHeaders = null) {
    const requestData = JSON.stringify(body);
    const requestOptions = {
      method: "POST",
      headers: {
        ...(requestHeaders || this.headers()),
        "Content-Length": Buffer.byteLength(requestData),
      },
    };

    const response = await makeRequest(urlString, requestOptions, requestData, this.timeoutMs);
    const responseBody = await readBody(response);

    return {
      statusCode: response.statusCode,
      statusMessage: response.statusMessage,
      body: responseBody,
    };
  }

  async getRequestReceipt({ requestId = null, token = null } = {}) {
    const invalid = this.validateBaseUrl();
    if (invalid) return invalid;
    const route = requestId ? `/requests/by-request/${encodeURIComponent(requestId)}` : "/requests";
    const headers = this.headers();
    if (token) headers["X-Receipt-Token"] = token;
    const response = await makeRequest(`${this.baseUrl}${route}`, { method: "GET", headers }, null, 30000);
    return this.handleResponse({ statusCode: response.statusCode, statusMessage: response.statusMessage, body: await readBody(response) });
  }

  async getCoDesignBudget(sessionId) {
    return this.request("/session/budget", { session_id: sessionId });
  }

  async getCapabilities() {
    const baseUrlError = this.validateBaseUrl();
    if (baseUrlError) return baseUrlError;
    try {
      const response = await makeRequest(`${this.baseUrl}/capabilities`, { method: "GET", headers: this.headers() }, null, Math.min(this.timeoutMs, 30000));
      return this.handleResponse({ statusCode: response.statusCode, statusMessage: response.statusMessage, headers: response.headers || {}, body: await readBody(response) });
    } catch (error) {
      return this.error("AUTHORING_CAPABILITY_CHECK_FAILED", String(error.message || error), true, "能力查询失败，未提交生成请求；检查后端后重试");
    }
  }

  async scientificLayoutOptions(templateId, physicalChoice, enableIllustrations) {
    if (!templateId && physicalChoice == null) return {};
    const template = Object.hasOwn(scientificRouting.templates, templateId) && scientificRouting.templates[templateId];
    if (!template) return { error: this.error("INVALID_SCIENTIFIC_TEMPLATE", "请从 SF-01 至 SF-14 选择 --scientific_template") };
    if (template.track === "run") {
      if (physicalChoice != null && physicalChoice !== "false") {
        return { error: this.error("SCIENTIFIC_TEMPLATE_USES_RUN", "该科研模板走 /run，不能锁定物理构图") };
      }
      return { structural: true };
    }
    if (enableIllustrations === false || physicalChoice === "false") return {};
    const forced = physicalChoice != null && physicalChoice !== "auto";
    const composition = forced && physicalChoice !== "true" ? physicalChoice : template.default_composition;
    const caps = await this.getCapabilities();
    if (caps?.status === "error" && !["HTTP_404", "HTTP_405"].includes(caps.error?.code)) return { error: caps };
    const declared = caps?.co_design?.scientific_hybrid_plate;
    if (declared?.version !== scientificRouting.version || declared.endpoint !== scientificRouting.endpoint) {
      return forced
        ? { error: this.error("SCIENTIFIC_HYBRID_PLATE_UNSUPPORTED", "服务未声明科研物理构图 v1，未提交锁定构图") }
        : { warning: "服务暂未声明科研物理构图 v1，已改走 /run。" };
    }
    if (!template.allowed_compositions.includes(composition)) {
      return { error: this.error("SCIENTIFIC_COMPOSITION_UNSUPPORTED", "所选物理构图不在本模板的 v1 白名单中") };
    }
    return { endpoint: declared.endpoint, composition, allowFallback: template.allow_split_column_fallback };
  }

  async runGeneration({ userRequest, annotationsFile = null, diagramType = null, authoringFile = null, templateScenario = null, inputFile = null, cwSourceFile = null, outlineFile = null, coDesignRevision = null, coDesignEditPaths = null, coDesignUpstreamUsage = null, sessionId = null, inputSequence = null, validateRequestLength = false, diagramStyle = null, morphology = null, accentTargets = null, basePalette = null, useDefaultPalette = false, enableIllustrations = null, canvasOptions = {}, enablePlan = false, n = 1, topK = 1, tokenLimit = null, scientificTemplate = null, physicalComposition = null, maxBackdropGenerations = 1, allowSplitColumnFallback = true, includeSource = true }) {
    if (templateScenario != null && !authoringFile) return this.error("TEMPLATE_SCENARIO_INPUT_REQUIRED", "template_scenario 需要待校验的 authoring_file");
    if (authoringFile && cwSourceFile) return this.error("AUTHORING_OPTION_CONFLICT", "authoring_file 不能与 cw_source_file 同时使用");
    const physicalLock = physicalComposition != null && !["false", "auto"].includes(physicalComposition);
    if (physicalLock && (authoringFile || diagramType === "swimlane")) {
      return this.error("SCIENTIFIC_LAYOUT_CONFLICT", "科研构图参数用于 general 联合生成");
    }
    const canvas = normalizeCanvasOptions(canvasOptions);
    if (canvas.error) return canvas.error;
    const payload = {
      ...canvas.value,
      input_sequence: inputSequence,
      export_svg: true,
      export_pptx: false,
      session_id: sessionId,
      test_file: null,
      n: n,
      top_k: topK,
    };
    if (!includeSource) payload.include_source = false;
    if (enableIllustrations !== null) {
      if (typeof enableIllustrations !== "boolean") return this.error("INVALID_ILLUSTRATIONS", "enable_illustrations 必须为 true 或 false");
      payload.enable_illustrations = enableIllustrations;
    }
    if (tokenLimit !== null) payload.token_limit = tokenLimit;
    if (basePalette !== null) {
      const normalized = validateBasePalette(basePalette);
      if (normalized.error) return normalized.error;
      basePalette = normalized.value;
    }
    if (authoringFile && useDefaultPalette) return this.error("PALETTE_UNSUPPORTED", "--use_default_palette 只用于普通新建；authoring 使用模型或预设配色");
    if (authoringFile && basePalette?.version) return validatePaletteCapability(null, basePalette, "authoring");
    if (authoringFile) {
      const annotationError = await require("./annotations.cjs").prepareAnnotations(this, annotationsFile, payload);
      if (annotationError) return annotationError;
      if (basePalette) payload.base_palette = basePalette;
      const error = await prepareAuthoring(this, { authoringFile, templateScenario, userRequest, inputFile, outlineFile, inputSequence, enablePlan, diagramStyle, morphology, diagramType, accentTargets, n, topK }, payload);
      if (error) return error;
      return require("./annotations.cjs").validateAnnotationsResult(await this.request("/run", payload), payload.annotations !== undefined || (payload.authoring?.format === "json" ? Object.hasOwn(payload.authoring.source, "annotations") : /<aside\b|data-annotations\s*=/.test(payload.authoring?.source || "")));
    }
    if (diagramType) {
      if (!["auto", "general", "swimlane"].includes(diagramType)) return this.error("INVALID_DIAGRAM_TYPE", "diagram_type 必须为 auto、general 或 swimlane");
      payload.diagram_type = diagramType;
    }

    if (diagramStyle) {
      payload.diagram_style = diagramStyle;
    }
    if (morphology) {
      payload.morphology = morphology;
    }
    if (accentTargets) {
      payload.accent_targets = accentTargets;
    }
    if (basePalette) {
      payload.base_palette = basePalette;
    }

    // Add use_unified_bot flag if explicitly set via environment variable
    if (process.env.CONTEXTWEAVE_USE_UNIFIED_BOT === "true") {
      payload.use_unified_bot = true;
    }
    // Add enable_plan flag if explicitly set via environment variable or passed as argument
    if (enablePlan || process.env.CONTEXTWEAVE_ENABLE_PLAN === "true") {
      payload.enable_plan = true;
    }
    let exactCwCode = null;
    if (cwSourceFile) {
      const source = require("./source_input.cjs").readExactCwSource(this, cwSourceFile);
      if (source.error) return source.error;
      exactCwCode = source.source;
    }
    if (inputFile) {
      const pathError = this.validateSafePath(inputFile);
      if (pathError) {
        return pathError;
      }
      if (!fs.existsSync(inputFile)) {
        return this.error("FILE_NOT_FOUND", `File not found: ${inputFile}`);
      }
      try {
        const content = fs.readFileSync(inputFile, "utf8");
        const parsed = require("./source_input.cjs").parseGenerationInput(content);
        if (exactCwCode !== null && parsed.hasCwSource) {
          return this.error("CW_SOURCE_CONFLICT", "input_file 与 cw_source_file 不能同时提供 CW 源；未提交请求");
        }
        payload.user_request = parsed.userRequest;
        payload.initial_cw_code = exactCwCode !== null ? exactCwCode : parsed.initialCwCode;

        // Try to parse user_request as JSON to extract base_path if present
        try {
          let jsonText = payload.user_request;
          // Extract JSON block if enclosed in markdown
          const jsonMatch = payload.user_request.match(/```(?:json)?\s*([\s\S]*?)\s*```/);
          if (jsonMatch) {
            jsonText = jsonMatch[1];
          }
          const parsedReq = JSON.parse(jsonText);
          if (parsedReq && parsedReq.base_path) {
            payload.base_path = parsedReq.base_path;
          }
        } catch (e) {
          // Not a valid JSON or no base_path, which is fine for normal text requests
        }

      } catch (error) {
        return this.error(error.code || "READ_ERROR", `Failed to read input file: ${String(error.message || error)}`);
      }
    } else {
      payload.user_request = userRequest;
      if (exactCwCode !== null) payload.initial_cw_code = exactCwCode;
    }
    const annotationError = await require("./annotations.cjs").prepareAnnotations(this, annotationsFile, payload);
    if (annotationError) return annotationError;

    if (validateRequestLength && !outlineFile && coDesignRevision === null && !(sessionId && payload.annotations !== undefined && !payload.user_request)) {
      const minLength = parseInt(process.env.CONTEXTWEAVE_MIN_REQUEST_LENGTH || "50", 10);
      const maxLength = parseInt(process.env.CONTEXTWEAVE_MAX_REQUEST_LENGTH || "5000", 10);
      const reqLength = payload.user_request ? payload.user_request.length : 0;
      if (reqLength < minLength || reqLength > maxLength) {
        return this.error(
          "INVALID_REQUEST_LENGTH",
          `生成请求的长度必须在 ${minLength} 到 ${maxLength} 字符之间，当前长度: ${reqLength}。`,
          true,
          `请调整请求文本的详细程度，确保字数在 ${minLength}-${maxLength} 之间。`
        );
      }
    }

    let layout = {};
    if (diagramType !== "swimlane") {
      const requiresRun = Boolean(sessionId || payload.initial_cw_code || annotationsFile || outlineFile
        || inputSequence || coDesignRevision !== null || enablePlan || n !== 1 || topK !== 1);
      if (physicalLock && requiresRun && enableIllustrations !== false) {
        return this.error("SCIENTIFIC_LAYOUT_CONFLICT", "锁定物理构图需要新建单图的文字请求");
      }
      layout = await this.scientificLayoutOptions(scientificTemplate, physicalComposition,
        requiresRun ? false : enableIllustrations);
      if (layout.error) return layout.error;
      if (layout.structural && enableIllustrations === null) payload.enable_illustrations = false;
      if (layout.endpoint) {
        return this.request(layout.endpoint, {
          user_request: payload.user_request,
          scientific_template: scientificTemplate,
          composition: layout.composition,
          ...(payload.style_ink && { style_ink: payload.style_ink }),
          max_backdrop_generations: maxBackdropGenerations,
          allow_split_column_fallback: allowSplitColumnFallback && layout.allowFallback,
          include_source: includeSource,
        });
      }
    }
    const paletteDefault = useDefaultPalette || (Boolean(scientificTemplate) && basePalette === null);
    const selection = choosePalette(basePalette, paletteDefault, sessionId || payload.initial_cw_code || payload.initial_d2_code);
    if (selection.error) return selection.error;
    payload.palette_choice = selection.choice;
    if (basePalette?.version) {
      const caps = await this.getCapabilities();
      if (caps?.status === "error") return caps;
      const error = validatePaletteCapability(caps, basePalette, diagramType === "swimlane" ? "swimlane" : "co_design");
      if (error) return error;
    }
    if (outlineFile) {
      const outlineResult = this.readOutlineIntentFile(outlineFile, payload.user_request);
      if (outlineResult.error) {
        return outlineResult.error;
      }
      if (outlineResult.value.outline_intent_version === 2) {
        const capabilities = await this.getCapabilities();
        if (capabilities?.status === "error") return capabilities;
        if (!capabilities?.co_design?.versions?.includes(2) || capabilities.co_design.execution !== "joint") {
          return this.error("CO_DESIGN_UNSUPPORTED", "后端未声明联合生成 v2 能力；请升级后端，不自动降级 v1");
        }
        const presentationError = validatePresentation(capabilities, basePalette, "co_design");
        if (presentationError) return presentationError;
        const roles = (outlineResult.value.regions || []).filter(r => r.style_role);
        if (roles.some(r => !capabilities.co_design.style_roles?.includes(r.style_role))) return this.error("PRESENTATION_UNSUPPORTED", "后端未声明所用 style_role 能力");
        if (roles.length && !basePalette?.style_preset && !sessionId) return this.error("PRESENTATION_REQUIRED", "style_role 需要同时选择版本化 base_palette.style_preset");
        const dimensions = capabilities.co_design.hard_dimensions;
        const unsupported = (outlineResult.value.requirements || []).filter(rule =>
          Array.isArray(dimensions) ? !dimensions.includes(rule.kind) : rule.kind === "track_span");
        if (unsupported.length) {
          return this.error("CO_DESIGN_UNSUPPORTED", `后端未声明这些规则能力：${[...new Set(unsupported.map(rule => rule.kind))].join(", ")}`);
        }
      }
      payload.outline_intent = outlineResult.value;
      payload.outline_intent_version = outlineResult.value.outline_intent_version;
    }

    if (!outlineFile && basePalette?.style_preset?.endsWith("-v1")) {
      const capabilities = await this.getCapabilities();
      if (capabilities?.status === "error") return capabilities;
      const error = validatePresentation(capabilities, basePalette, "co_design");
      if (error) return error;
      if (!sessionId) return this.error("PRESENTATION_REQUIRED", "联合生成视觉方案需要 outline_file 中的宏观区域 style_role");
    }
    if (coDesignRevision !== null) payload.co_design_revision = coDesignRevision;
    if (coDesignEditPaths !== null) payload.co_design_edit_paths = coDesignEditPaths;
    if (coDesignUpstreamUsage !== null) payload.co_design_upstream_usage = coDesignUpstreamUsage;
    const result = require("./annotations.cjs").validateAnnotationsResult(await this.request("/run", payload), payload.annotations !== undefined);
    if (layout.warning) result.warnings = [layout.warning, ...(result.warnings || [])];
    // 打印服务端透传的 lint 软警告（仅提示，不影响成功判定与返回值）
    if (result && Array.isArray(result.warnings) && result.warnings.length > 0) {
      for (const warning of result.warnings) {
        console.error(`[generation warnings] ${warning}`);
      }
    }
    return result;
  }

  async exportSessionAsset(sessionId, formatName, connectorMode = null) {
    const payload = { session_id: sessionId, format: formatName };
    if (connectorMode != null) {
      if (formatName !== "pptx-native" || !["fidelity", "editable"].includes(connectorMode)) {
        return this.error("INVALID_CONNECTOR_MODE", "pptx_connector_mode 仅用于原生 PPTX，值为 fidelity 或 editable");
      }
      const capabilities = await this.getCapabilities();
      if (!capabilities?.pptx_native_connector_modes?.includes(connectorMode)) {
        return this.error("CONNECTOR_MODE_UNSUPPORTED", "该服务未声明所选 PPTX 连接器模式，未提交导出");
      }
      payload.pptx_connector_mode = connectorMode;
    }
    return this.request("/export-session", payload);
  }

  async recompileSession(sessionId) {
    return this.request("/session/recompile", { session_id: sessionId });
  }

  async importCode(target = "ContextWeave") {
    const pathError = this.validateSafePath(target);
    if (pathError) {
      return pathError;
    }
    const targetPath = path.resolve(target);
    if (!fs.existsSync(targetPath)) {
      return this.error("PATH_NOT_FOUND", `Path not found: ${targetPath}`);
    }

    let cwFile = targetPath;
    const stats = fs.statSync(targetPath);
    if (stats.isDirectory()) {
      cwFile = path.join(targetPath, "diagram.cw");
      if (!fs.existsSync(cwFile)) {
        return this.error("FILE_NOT_FOUND", `diagram.cw not found in directory: ${targetPath}`);
      }
    }

    let content;
    try {
      content = fs.readFileSync(cwFile, "utf8");
    } catch (error) {
      return this.error("READ_ERROR", String(error.message || error));
    }
    return this.request("/session/import", { cw_code: content, source_name: cwFile });
  }

  async exportCode(sessionId, target = "ContextWeave", format = "cw") {
    if (!["cw", "authoring"].includes(format)) return this.error("INVALID_EXPORT_FORMAT", "format 必须为 cw 或 authoring");
    const pathError = this.validateSafePath(target);
    if (pathError) return pathError;
    const result = await this.request("/session/export", { session_id: sessionId, ...(format === "authoring" ? { include_source: false } : {}) });
    if (result.status === "error") return result;
    if (format === "authoring" && !result.authoring_model) return this.error("AUTHORING_MODEL_NOT_FOUND", "该会话不是结构化图；使用原 CW 编辑流程");
    const targetPath = path.resolve(target);
    try {
      fs.mkdirSync(targetPath, { recursive: true });
      const authoringFiles = saveExportedModel(result, targetPath);
      let targetFile = authoringFiles.saved_authoring_file;
      if (format === "cw") {
        targetFile = path.join(targetPath, "diagram.cw");
        fs.writeFileSync(targetFile, result.cw_code || "", "utf8");
      }
      return { status: "ok", file_path: targetFile, session_id: sessionId, ...authoringFiles };
    } catch (error) {
      return this.error("WRITE_ERROR", String(error.message || error));
    }
  }
}

function printJson(data) {
  process.stdout.write(`${JSON.stringify(data, null, 2)}\n`);
}

function visualAssetUrls(result) {
  const available = value => typeof value === "string" && value && value !== "WAITING_FOR_EXPERT_PROCESSING";
  const isHtml = value => {
    try { return /\.html?$/i.test(new URL(value, "https://assets.invalid").pathname); }
    catch { return false; }
  };
  // Older servers used svg_url for the HTML delivery page. Keep that response
  // readable without guessing that a same-named SVG exists on the server.
  const html = available(result.html_url) ? result.html_url
    : available(result.svg_url) && (isHtml(result.svg_url) || (result.delivery_file_type === "html" && result.svg_url !== result.raw_svg_url)) ? result.svg_url
    : available(result.download_url) && (result.delivery_file_type === "html" || result.format === "html" || isHtml(result.download_url)) ? result.download_url : null;
  const svg = available(result.raw_svg_url) ? result.raw_svg_url
    : available(result.svg_url) && result.svg_url !== html && !isHtml(result.svg_url) ? result.svg_url
    : available(result.download_url) && (result.delivery_file_type === "svg" || result.format === "svg") && result.download_url !== html ? result.download_url : null;
  return { html, svg };
}

function normalizeAssetResult(result) {
  if (!result || typeof result !== "object") return result;
  const { html } = visualAssetUrls(result);
  if (html) result.html_url = html;
  delete result.primary_asset_url;
  delete result.preferred_asset_url;
  delete result.url;
  return result;
}

function assetDownloadAuth(result, client, receiptToken) {
  return result._artifactAuth || (client && {
    baseUrl: client.baseUrl,
    headers: { ...(typeof client.headers === "function" ? { "X-API-Key": client.headers()["X-API-Key"] } : {}),
      "X-Receipt-Token": receiptToken || result.receipt?.access_token },
  });
}

function visualAssetRequest(url, auth) {
  const artifactPath = /^\/requests\/[a-f0-9]{32}\/artifacts\/[a-f0-9]{32}$/;
  const scientificPath = /^\/scientific\/hybrid-plate\/assets\/[a-f0-9-]{36}\/(svg|html|pptx|vsdx|drawio)$/;
  if (url.startsWith("/")) {
    if (scientificPath.test(url) && auth?.baseUrl) return { url: new URL(url, auth.baseUrl).href, headers: {} };
    if (!artifactPath.test(url) || !auth?.baseUrl) throw new Error("受保护资源需要原 API 地址及 Key 或回执凭证");
    return { url: new URL(url, auth.baseUrl).href,
      headers: Object.fromEntries(Object.entries(auth.headers || {}).filter(([, value]) => typeof value === "string" && value)) };
  }
  const parsed = new URL(url);
  if (auth?.baseUrl && artifactPath.test(parsed.pathname) && parsed.origin === new URL(auth.baseUrl).origin) {
    return { url, headers: Object.fromEntries(Object.entries(auth.headers || {}).filter(([, value]) => typeof value === "string" && value)) };
  }
  return { url, headers: {} };
}

async function downloadFile(urlString, dest, headers = {}, timeoutMs = 3000000) {
  try {
    new URL(urlString);
  } catch (e) {
    throw new Error("Invalid URL");
  }

  try {
    const response = await makeRequest(urlString, { method: "GET", headers }, null, timeoutMs);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw new Error(`Failed to download file, status code: ${response.statusCode}`);
    }

    const file = fs.createWriteStream(dest);

    return new Promise((resolve, reject) => {
      response.pipe(file);

      file.on("finish", () => {
        file.close(() => resolve(dest));
      });

      response.on("error", (err) => {
        file.close();
        fs.unlink(dest, () => {});
        reject(err);
      });

      file.on("error", (err) => {
        file.close();
        fs.unlink(dest, () => {});
        reject(err);
      });
    });
  } catch (err) {
    fs.unlink(dest, () => {});
    throw err;
  }
}

async function downloadAssetsLocally(result, client = null, receiptToken = null) {
  if (!result || (result.status !== "ok" && !result.artifacts?.length && !result.co_design?.candidate?.d2_code && !visualAssetUrls(result).html && !visualAssetUrls(result).svg && !result.html_content && !result.svg_content)) {
    return result;
  }

  const sessionId = result.session_id || "diagram";
  const outputName = result.output_name || `diagram_${sessionId}`;

  let targetDir = process.cwd();
  if (result.output_dir) {
    targetDir = path.resolve(result.output_dir);
    if (!fs.existsSync(targetDir)) {
      fs.mkdirSync(targetDir, { recursive: true });
    }
  }

  // Protected generated-content snapshots are returned even on business failure.
  // Credential headers go only to the configured API origin, never arbitrary URLs.
  result.saved_artifacts = result.saved_artifacts || [];
  for (const artifact of result.artifacts || []) {
    if (!artifact.available || !/^\/requests\/[a-f0-9]{32}\/artifacts\/[a-f0-9]{32}$/.test(artifact.download_path || "")) continue;
    const auth = result._artifactAuth || (client && {
      baseUrl: client.baseUrl,
      headers: { ...(typeof client.headers === "function" ? { "X-API-Key": client.headers()["X-API-Key"] } : {}),
        "X-Receipt-Token": receiptToken || result.receipt?.access_token },
    });
    if (!auth?.baseUrl) {
      result.warnings = [...(result.warnings || []), "生成内容已保存，需通过原 Key 或回执凭证下载；可运行 query_request.cjs 找回。"];
      continue;
    }
    const format = ["txt", "json", "cw", "d2", "svg", "html", "pptx", "vsdx", "bin"].includes(artifact.format) ? artifact.format : "txt";
    const dest = path.join(targetDir, `${path.basename(outputName)}_content_${artifact.id}.${format}`);
    try {
      const headers = Object.fromEntries(Object.entries(auth.headers || {}).filter(([,v])=>typeof v === "string" && v));
      await downloadFile(auth.baseUrl + artifact.download_path, dest, headers, 60000);
      if (fs.statSync(dest).size !== artifact.bytes || crypto.createHash("sha256").update(fs.readFileSync(dest)).digest("hex") !== artifact.sha256) {
        fs.unlinkSync(dest);
        throw new Error("生成内容摘要不匹配，已停止使用该文件");
      }
      result.saved_artifacts.push({ id: artifact.id, kind: artifact.kind, revision: artifact.revision,
        format, sha256:artifact.sha256, editable: artifact.editable === true, file_path: dest });
    } catch (err) {
      result.warnings = [...(result.warnings || []), `生成内容下载失败；回执仍可找回：${String(err.message || err)}`];
    }
  }
  const groups = new Map();
  for (const a of result.artifacts || []) {
    if (a.part_count && /^[a-f0-9]{64}$/.test(a.content_sha256 || "")) {
      if (!groups.has(a.content_sha256)) groups.set(a.content_sha256, []);
      groups.get(a.content_sha256).push(a);
    }
  }
  for (const [sha, parts] of groups) {
    parts.sort((a,b)=>a.part_index-b.part_index);
    if (parts.length !== parts[0].part_count || parts.some((a,i)=>a.part_index!==i+1)) continue;
    const files = parts.map(a=>result.saved_artifacts.find(s=>s.id===a.id));
    if (files.some(a=>!a)) continue;
    const format = ["txt","json","cw","d2","svg","html","bin"].includes(parts[0].original_format) ? parts[0].original_format : "txt";
    const dest = path.join(targetDir, `${path.basename(outputName)}_content_${sha}.${format}`);
    const temporary = dest+"."+crypto.randomBytes(6).toString("hex")+".part";
    try {
      const fd = fs.openSync(temporary, "wx"); const hash = crypto.createHash("sha256"); let size=0;
      try { for (const file of files) { const bytes=fs.readFileSync(file.file_path); hash.update(bytes); fs.writeFileSync(fd,bytes); size+=bytes.length; } }
      finally { fs.closeSync(fd); }
      if (size!==parts[0].original_bytes || hash.digest("hex")!==sha) throw Error("分片合并后摘要不匹配");
      fs.renameSync(temporary,dest);
      result.saved_artifacts.push({kind:parts[0].original_kind,format,editable:false,file_path:dest,sha256:sha,reassembled:true});
    } catch(err) { if(fs.existsSync(temporary))fs.unlinkSync(temporary);result.warnings=[...(result.warnings||[]),"分片文件已保留，但合并失败；可按编号恢复："+String(err.message||err)]; }
  }
  if (typeof result.co_design?.candidate?.d2_code === "string" && !result.saved_artifacts.some(a=>a.sha256===crypto.createHash("sha256").update(result.co_design.candidate.d2_code).digest("hex"))) {
    const content = result.co_design.candidate.d2_code;
    const dest = path.join(targetDir, `${path.basename(outputName)}_unaccepted_candidate.txt`);
    fs.writeFileSync(dest, content, "utf8");
    result.saved_artifacts.push({kind:"source",format:"txt",editable:false,file_path:dest,derived:true});
  }
  if (result.saved_artifacts.length && result.quality !== "accepted") {
    result.message = (result.message ? result.message + "\n" : "") + "已保存生成内容；尚未通过完整验收，请先查看。次数状态以回执为准。";
  }

  // HTML and SVG are independent resources, including when quality is rejected.
  for (const [format, url] of Object.entries(visualAssetUrls(result))) {
    const contentField = `${format}_content`;
    const content = result[contentField];
    if (!url && (typeof content !== "string" || !content.trim())) continue;
    const label = format.toUpperCase();
    const dest = path.join(targetDir, `${outputName}.${format}`);
    try {
      const artifact = (result.artifacts || []).find(item => item.download_path === url && item.format === format);
      const saved = artifact && (result.saved_artifacts || []).find(item => item.id === artifact.id && item.format === format);
      if (!url) {
        fs.writeFileSync(dest, content, "utf8");
        result[`saved_${format}_file`] = dest;
      } else if (saved) {
        result[`saved_${format}_file`] = saved.file_path;
      } else if (artifact) {
        throw new Error("生成内容未能通过下载校验，请通过原回执重试");
      } else {
        const request = visualAssetRequest(url, assetDownloadAuth(result, client, receiptToken));
        await downloadFile(request.url, dest, request.headers);
        result[`saved_${format}_file`] = dest;
      }
      delete result[contentField];
      result.message = (result.message ? result.message + "\n" : "") + `${label} 资源已自动保存到本地：${result[`saved_${format}_file`]}`;
    } catch (err) {
      if (!Array.isArray(result.warnings)) result.warnings = [];
      result.warnings.push(`${label} 资源下载失败：${err && err.isProxyError ? safeProxyErrorMessage(err) : String(err.message || err)}`);
    }
  }

  // Handle generation responses (pptx_url) and explicit session exports
  // whose primary URL is returned as download_url.
  const pptxFormats = ["pptx", "pptx-svg", "pptx-native"];
  const pptxUrl = result.pptx_url || (pptxFormats.includes(result.format) ? result.download_url : null);
  if (pptxUrl) {
    const dest = path.join(targetDir, `${outputName}.pptx`);
    try {
      const request = visualAssetRequest(pptxUrl, assetDownloadAuth(result, client, receiptToken));
      await downloadFile(request.url, dest, request.headers);
      result.saved_pptx_file = dest;
      result.message = (result.message ? result.message + "\n" : "") + `PPTX 资源已自动下载到本地：${dest}`;
    } catch (err) {
      if (!Array.isArray(result.warnings)) result.warnings = [];
      result.warnings.push(`PPTX 资源下载失败：${err && err.isProxyError ? safeProxyErrorMessage(err) : String(err.message || err)}`);
    }
  }

  // Handle native Visio session exports. The backend returns the primary
  // asset through download_url, matching the explicit PPTX export contract.
  const vsdxFormats = ["vsdx", "vsdx-native"];
  const vsdxUrl = result.vsdx_url || (vsdxFormats.includes(result.format) ? result.download_url : null);
  if (vsdxUrl) {
    const dest = path.join(targetDir, `${outputName}.vsdx`);
    try {
      const request = visualAssetRequest(vsdxUrl, assetDownloadAuth(result, client, receiptToken));
      await downloadFile(request.url, dest, request.headers);
      result.saved_vsdx_file = dest;
      result.message = (result.message ? result.message + "\n" : "") + `VSDX 资源已自动下载到本地：${dest}`;
    } catch (err) {
      if (!Array.isArray(result.warnings)) result.warnings = [];
      result.warnings.push(`VSDX 资源下载失败：${err && err.isProxyError ? safeProxyErrorMessage(err) : String(err.message || err)}`);
    }
  }

  return result;
}

const CANVAS_PRESETS = {
  "16:9": [1600, 900], "4:3": [1200, 900], "1:1": [1000, 1000],
  "2:3": [700, 1050], "3:4": [900, 1200], "3:2": [1500, 1000],
  "9:16": [900, 1600], a4_portrait: [840, 1188], a4_landscape: [1188, 840],
};
const VISUAL_STYLES = ["auto", "default", "scientific_editorial", "scientific_omics"];
const CANVAS_FIELDS = ["canvas_aspect", "target_width", "target_height", "min_font_size", "visual_style", "style_ink"];

function invalidOption(code, message) {
  return { error: { status: "error", error: { code, message } } };
}

function normalizeCanvasOptions(options) {
  const value = {};
  if (options.canvas_aspect !== undefined) {
    const aspect = typeof options.canvas_aspect === "string"
      ? options.canvas_aspect.trim().toLowerCase().replace(/\s*[:：]\s*/g, ":") : "";
    if (!Object.hasOwn(CANVAS_PRESETS, aspect)) {
      return invalidOption("INVALID_CANVAS", "--canvas_aspect 支持 " + Object.keys(CANVAS_PRESETS).join(", "));
    }
    value.canvas_aspect = aspect;
  }
  if ((options.target_width === undefined) !== (options.target_height === undefined)) {
    return invalidOption("INVALID_CANVAS", "--target_width 与 --target_height 必须成对提供");
  }
  for (const [field, min, max] of [["target_width", 320, 10000], ["target_height", 240, 10000], ["min_font_size", 1, 100]]) {
    if (options[field] === undefined) continue;
    const raw = options[field];
    const integer = field !== "min_font_size";
    const syntax = integer ? /^\+?\d+$/ : /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
    const literal = typeof raw === "number" || typeof raw === "string" ? String(raw).trim() : "";
    const number = Number(literal);
    if (!syntax.test(literal) || !Number.isFinite(number) || number < min || number > max) {
      return invalidOption("INVALID_CANVAS", "--" + field + " 必须是 " + min + ".." + max + " 范围内的" + (integer ? "整数" : "数字"));
    }
    value[field] = number;
  }
  if (value.canvas_aspect && value.target_width !== undefined) {
    const [width, height] = CANVAS_PRESETS[value.canvas_aspect];
    const expected = width / height;
    const actual = value.target_width / value.target_height;
    // Match canvas.py's math.isclose(rel_tol=.01) on both sides of the preset.
    if (Math.abs(actual - expected) > 0.01 * Math.max(actual, expected)) {
      return invalidOption("INVALID_CANVAS", "目标宽高比与 --canvas_aspect 不一致");
    }
  }
  if (options.visual_style !== undefined) {
    if (!VISUAL_STYLES.includes(options.visual_style)) {
      return invalidOption("INVALID_VISUAL_STYLE", "--visual_style 支持 " + VISUAL_STYLES.join(", "));
    }
    value.visual_style = options.visual_style;
  }
  if (options.style_ink !== undefined) {
    if (typeof options.style_ink !== "string" || !/^#[0-9a-f]{6}$/i.test(options.style_ink)) {
      return invalidOption("INVALID_STYLE_INK", "--style_ink 必须为 #RRGGBB");
    }
    value.style_ink = options.style_ink;
  }
  return { value };
}

function parseDrawingOptions(argv) {
  const illustrations = parseIllustrations(argv);
  if (illustrations.error) return illustrations;
  const options = {};
  for (const field of CANVAS_FIELDS) {
    const index = argv.lastIndexOf("--" + field);
    if (index !== -1) options[field] = argv[index + 1] ?? "";
  }
  const canvas = normalizeCanvasOptions(options);
  if (canvas.error) return canvas;
  return { value: { enableIllustrations: illustrations.value, canvasOptions: canvas.value } };
}

function parseIllustrations(argv) {
  const index = argv.lastIndexOf("--enable_illustrations");
  if (index === -1) return { value: null };
  const option = argv[index + 1];
  if (option === "true" || option === "false") return { value: option === "true" };
  return { error: { status: "error", error: { code: "INVALID_ILLUSTRATIONS", message: "--enable_illustrations 必须为 true 或 false" } } };
}

module.exports = {
  parseIllustrations,
  parseDrawingOptions,
  CWClient,
  normalizeAssetResult,
  visualAssetUrls,
  downloadAssetsLocally,
  printJson,
  _internals: {
    getProxyForUrl,
    hostnameMatchesNoProxy,
    validateOutlineIntent,
    OUTLINE_INTENT_VERSION,
    MAX_OUTLINE_FILE_BYTES,
  },
};
