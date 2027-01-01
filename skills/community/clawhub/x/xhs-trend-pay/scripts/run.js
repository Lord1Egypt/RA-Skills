const config = require("./config");
const { invoke, pollTask } = require("./pay");
const {
  parseNoteUrl,
  parseProfileUrl,
  isBareAmbiguous24Id,
  assertExpiredAt,
  defaultExpiredAt,
  NOTE_URL_MESSAGE,
  PROFILE_URL_MESSAGE,
  BARE_24_ID_MESSAGE,
} = require("./url");

const VALUE_REQUIRED_KEYS = new Set(["keyword", "url", "out_trade_no", "expired_at"]);
const { normalizeKeyword, keywordError } = require("./keyword");

const JSON_ARG_KEYS = new Set([
  "keyword",
  "url",
  "type",
  "sort",
  "time",
  "limit",
  "expired_at",
  "expire",
  "out_trade_no",
  "dry_run",
]);

function parseArgs(argv, spec) {
  const values = { ...spec.defaults };
  const args = argv.slice(2);
  if (args.includes("--help") || args.includes("-h")) return { help: true, values };
  if (args.includes("--version") || args.includes("-V")) return { version: true, values };
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (arg === "--json-args") {
      const raw = args[i + 1];
      if (raw == null || raw === "") {
        const error = new Error("--json-args 需要一段 JSON 对象");
        error.code = "INVALID_ARGS";
        throw error;
      }
      let parsed;
      try {
        parsed = JSON.parse(raw);
      } catch (err) {
        const error = new Error("--json-args 不是合法 JSON");
        error.code = "INVALID_ARGS";
        throw error;
      }
      if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
        const error = new Error("--json-args 需要是 JSON 对象，例如 {\"keyword\":\"露营装备\"}");
        error.code = "INVALID_ARGS";
        throw error;
      }
      for (const key of Object.keys(parsed)) {
        if (key === "__proto__" || key === "constructor" || key === "prototype") continue;
        if (!JSON_ARG_KEYS.has(key)) continue;
        values[key] = parsed[key];
      }
      i += 1;
      continue;
    }
    if (!arg.startsWith("--")) continue;
    const key = arg.slice(2).replace(/-/g, "_");
    const next = args[i + 1];
    if (next == null || next.startsWith("--")) {
      values[key] = true;
      continue;
    }
    values[key] = next;
    i += 1;
  }
  if (values.expire != null && values.expire !== "" && (values.expired_at == null || values.expired_at === "")) {
    values.expired_at = values.expire;
  }
  for (const key of VALUE_REQUIRED_KEYS) {
    if (values[key] === true) {
      const flag = `--${key.replace(/_/g, "-")}`;
      const error = new Error(`${flag} 需要参数值`);
      error.code = "INVALID_ARGS";
      throw error;
    }
  }
  for (const key of Object.keys(values)) {
    if (spec.numbers && spec.numbers.includes(key) && values[key] !== "" && values[key] != null) {
      values[key] = takeInt(values[key]);
    }
  }
  return { help: false, values };
}

function takeInt(value) {
  if (typeof value === "number") return value;
  if (typeof value === "string" && /^-?\d+$/.test(value.trim())) return Number(value.trim());
  return value;
}

function runeCount(text) {
  return [...text].length;
}

function validatePayload(spec, payload) {
  for (const [key, rule] of Object.entries(spec.rules || {})) {
    const value = payload[key];
    if (rule.kind === "string") {
      if (typeof value !== "string") {
        return { code: "INVALID_ARGS", message: `${rule.label}必须是字符串` };
      }
      const count = runeCount(value);
      if (count < rule.minRunes || count > rule.maxRunes) {
        return { code: "INVALID_ARGS", message: `${rule.label}需要 ${rule.minRunes} 到 ${rule.maxRunes} 个字符` };
      }
      continue;
    }
    if (rule.kind !== "int") continue;
    if (!Number.isInteger(value)) {
      return { code: "INVALID_ARGS", message: `${rule.flag} 需要整数` };
    }
    if (rule.oneOf && !rule.oneOf.includes(value)) {
      return { code: "INVALID_ARGS", message: `${rule.flag} 只能是 ${rule.oneOf.join("、")}` };
    }
    if (rule.planLimit && rule.max != null && value > rule.max) {
      return {
        code: "PLAN_LIMIT",
        message: `${spec.limitText} 更多数据请到 https://www.guaikei.com 用手机号注册并开通 TOKEN`,
      };
    }
    if ((rule.min != null && value < rule.min) || (rule.max != null && value > rule.max)) {
      return { code: "INVALID_ARGS", message: `${rule.flag} 需要是 ${rule.min} 到 ${rule.max} 的整数` };
    }
  }
  return null;
}

function print(data) {
  process.stdout.write(`${JSON.stringify(data)}\n`);
}

const PASS_CODES = new Set([
  "INVALID_ARGS",
  "PLAN_LIMIT",
  "AUTH_ERROR",
  "RATE_LIMITED",
  "EXPIRED",
  "CANCELLED",
  "BODY_MISMATCH",
  "NOT_FOUND",
  "WXPAY",
  "TASK",
  "CONSUMED",
  "FAILED",
  "PENDING",
  "BAD_REQUEST",
]);

function withTrace(body, requestId) {
  if (requestId) body.request_id = requestId;
  return body;
}

function publicCode(code) {
  return PASS_CODES.has(code) ? code : "API_ERROR";
}

function objectHasData(value, depth = 0) {
  if (depth > 8) return false;
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  return Object.keys(value).some((key) => {
    const item = value[key];
    if (typeof item === "string") return item.trim() !== "";
    if (Array.isArray(item)) return item.length > 0;
    if (item && typeof item === "object") return objectHasData(item, depth + 1);
    return item != null;
  });
}

function describeResult(action, content) {
  if (content == null || (Array.isArray(content) && content.length === 0)) {
    return { status: "empty", error_code: "NO_MATCH", message: "没有匹配结果" };
  }
  if (
    content &&
    typeof content === "object" &&
    !Array.isArray(content) &&
    typeof content.error === "string" &&
    content.error.trim()
  ) {
    return { status: "error", error_code: "FAILED", message: content.error.trim() };
  }
  if (action === "xhs_search" || action === "xhs_comment") {
    if (!Array.isArray(content)) {
      if (typeof content === "object" && !objectHasData(content)) {
        return { status: "empty", error_code: "NO_MATCH", message: "没有匹配结果" };
      }
      return { status: "error", error_code: "API_ERROR", message: "结果格式无法识别" };
    }
    return { status: "success", error_code: "OK", message: "ok" };
  }
  if (action === "xhs_detail") {
    if (!objectHasData(content)) {
      return { status: "empty", error_code: "NO_MATCH", message: "没有匹配结果" };
    }
    return { status: "success", error_code: "OK", message: "ok" };
  }
  if (action === "xhs_post" && content && typeof content === "object" && !Array.isArray(content)) {
    const notes = Array.isArray(content.note) ? content.note : [];
    if (notes.length === 0 && !objectHasData(content.user)) {
      return { status: "empty", error_code: "NO_MATCH", message: "没有匹配结果" };
    }
    return { status: "success", error_code: "OK", message: "ok" };
  }
  return { status: "error", error_code: "API_ERROR", message: "结果格式无法识别" };
}

async function main(spec) {
  let outTradeNo = "";
  try {
    await run(spec, (value) => {
      outTradeNo = value || outTradeNo;
    });
  } catch (err) {
    const body = {
      status: "error",
      error_code: publicCode(err.code),
      message: err.message,
    };
    const trade = err.outTradeNo || outTradeNo;
    if (trade) body.out_trade_no = trade;
    print(withTrace(body, err.requestId));
    process.exitCode = 1;
  }
}

function buildPayload(spec, values) {
  const missing = (spec.required || []).filter((key) => values[key] == null || values[key] === "");
  if (missing.length) {
    return { error: { code: "INVALID_ARGS", message: `缺少 ${missing.join(", ")}` } };
  }
  let bodyFields;
  try {
    bodyFields = spec.body(values);
  } catch (err) {
    return { error: { code: err.code || "INVALID_ARGS", message: err.message } };
  }
  const payload = {
    skill_id: config.SKILL_ID,
    skill_version: config.SKILL_VERSION,
    action: spec.action,
    ...bodyFields,
  };
  if (typeof payload.keyword === "string") {
    payload.keyword = normalizeKeyword(payload.keyword);
    const bad = keywordError(payload.keyword);
    if (bad) return { error: { code: "INVALID_ARGS", message: bad } };
  }
  if (typeof payload.url === "string") payload.url = payload.url.trim();
  if (spec.urlKind === "profile" || spec.urlKind === "note") {
    if (isBareAmbiguous24Id(payload.url)) {
      return { error: { code: "INVALID_ARGS", message: BARE_24_ID_MESSAGE } };
    }
    const parsedUrl = spec.urlKind === "profile" ? parseProfileUrl(payload.url) : parseNoteUrl(payload.url);
    if (!parsedUrl) {
      return {
        error: {
          code: "INVALID_ARGS",
          message: spec.urlKind === "profile" ? PROFILE_URL_MESSAGE : NOTE_URL_MESSAGE,
        },
      };
    }
    payload.url = parsedUrl;
  }
  if (spec.action === "xhs_comment") {
    try {
      let expired = assertExpiredAt(payload.expired_at);
      if (expired === undefined) expired = defaultExpiredAt();
      payload.expired_at = expired;
    } catch (err) {
      return { error: { code: err.code || "INVALID_ARGS", message: err.message } };
    }
  }
  const invalid = validatePayload(spec, payload);
  if (invalid) return { error: invalid };
  return { payload };
}

async function run(spec, trackTrade) {
  const parsed = parseArgs(process.argv, spec);
  if (parsed.version) {
    process.stdout.write(`${config.SKILL_VERSION}\n`);
    return;
  }
  if (parsed.help) {
    process.stdout.write(
      `一次查询 0.20 元 + 约 10–20 秒。先 --dry-run 可免费验参数，不会下单。\n${spec.help}\n`,
    );
    return;
  }
  const values = parsed.values;
  trackTrade(values.out_trade_no || "");
  const reject = (code, message) => {
    const body = { status: "error", error_code: code, message };
    if (values.out_trade_no) body.out_trade_no = values.out_trade_no;
    print(body);
    process.exitCode = 1;
  };
  const built = buildPayload(spec, values);
  if (built.error) {
    reject(built.error.code, built.error.message);
    return;
  }
  const payload = built.payload;
  if (values.dry_run === true) {
    print({
      status: "dry_run",
      error_code: "OK",
      message: "仅校验参数，未发起支付",
      request: payload,
    });
    return;
  }
  const paid = await invoke(payload, values.out_trade_no || "");
  trackTrade(paid.outTradeNo || values.out_trade_no || "");
  if (paid.paymentRequired) {
    print(
      withTrace(
        {
          status: "payment_required",
          error_code: "PAYMENT_REQUIRED",
          message: "需要微信支付后才能获取内容",
          out_trade_no: paid.outTradeNo,
          "WeixinPay-Required": paid.paymentCode,
          weixin_pay_required: paid.paymentCode,
          amount: paid.amount,
          currency: "CNY",
          request: payload,
        },
        paid.requestId,
      ),
    );
    return;
  }
  const task = paid.content || {};
  if (!task.task_id) {
    print(
      withTrace(
        {
          status: "error",
          error_code: "API_ERROR",
          message: "支付已确认，但没有可查询的任务",
          out_trade_no: paid.outTradeNo,
          request: payload,
        },
        paid.requestId,
      ),
    );
    process.exitCode = 1;
    return;
  }
  const result = await pollTask(paid.outTradeNo, task.task_id);
  const content = result.content;
  const described = describeResult(spec.action, content);
  print(
    withTrace(
      {
        status: described.status,
        error_code: described.error_code,
        message: described.message,
        out_trade_no: paid.outTradeNo,
        task_id: task.task_id,
        request: payload,
        results: content,
      },
      paid.requestId || (result && (result.request_id || result.trace_id)),
    ),
  );
  if (described.status === "error") process.exitCode = 1;
}

function start(spec) {
  main(spec).catch((err) => {
    print({ status: "error", error_code: publicCode(err.code), message: err.message });
    process.exitCode = 1;
  });
}

module.exports = {
  start,
  takeInt,
  parseArgs,
  validatePayload,
  buildPayload,
  describeResult,
  publicCode,
};
