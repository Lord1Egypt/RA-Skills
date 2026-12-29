const https = require("https");
const config = require("./config");

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

const MAX_RESPONSE_BYTES = 5 * 1024 * 1024;

function requestOnce(method, path, headers, body) {
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: config.HOST,
        path,
        method,
        headers,
        timeout: config.REQUEST_TIMEOUT_MS,
      },
      (res) => {
        let raw = "";
        let bytes = 0;
        res.setEncoding("utf8");
        res.on("data", (chunk) => {
          bytes += Buffer.byteLength(chunk);
          if (bytes > MAX_RESPONSE_BYTES) {
            req.destroy();
            reject(new Error("响应体超过安全上限，已终止读取"));
            return;
          }
          raw += chunk;
        });
        res.on("end", () => {
          let json = null;
          try {
            json = raw ? JSON.parse(raw) : null;
          } catch (err) {
            reject(new Error("响应不是 JSON"));
            return;
          }
          resolve({
            status: res.statusCode,
            headers: res.headers,
            json,
          });
        });
      },
    );
    req.on("timeout", () => {
      req.destroy(new Error("请求超时"));
    });
    req.on("error", reject);
    if (body) req.write(body);
    req.end();
  });
}

/**
 * @param {{ retryOn5xx?: boolean, retryOn429?: boolean }} [options]
 * 仅用于 GET 轮询的 5xx / 429 短退避。首次/履约 POST 不得自动重试：服务端可能已落单，再发会开第二笔。
 */
async function request(method, path, headers, body, options = {}) {
  const first = await requestOnce(method, path, headers, body);
  const retry5xx = options.retryOn5xx === true && first.status >= 500 && first.status <= 599;
  const retry429 = options.retryOn429 === true && first.status === 429;
  if (!retry5xx && !retry429) return first;
  await sleep(config.SERVER_RETRY_DELAY_MS);
  return requestOnce(method, path, headers, body);
}

function header(headers, name) {
  const wanted = name.toLowerCase();
  for (const key of Object.keys(headers || {})) {
    if (key.toLowerCase() === wanted) {
      const value = headers[key];
      return Array.isArray(value) ? value[0] || "" : value || "";
    }
  }
  return "";
}

function textField(value) {
  return typeof value === "string" ? value.trim() : "";
}

function pickTrace(res) {
  const json = res.json || {};
  return (
    textField(json.request_id) ||
    textField(json.trace_id) ||
    textField(header(res.headers, "x-request-id")) ||
    textField(header(res.headers, "x-trace-id")) ||
    ""
  );
}

function attachTrace(error, res) {
  const id = pickTrace(res);
  if (id) error.requestId = id;
  return error;
}

function statusCode(res) {
  if (res.status === 401 || res.status === 403) return "AUTH_ERROR";
  if (res.status === 429) return "RATE_LIMITED";
  return "";
}

function paymentFrom402(res) {
  const json = res.json || {};
  const trade = textField(header(res.headers, "x-out-trade-no")) || textField(json.out_trade_no);
  // Header 优先；兼容嵌套 WeixinPay、顶层 WeixinPay-Required / weixin_pay_required。
  const code =
    textField(header(res.headers, "weixinpay-required")) ||
    textField(json.WeixinPay && json.WeixinPay["WeixinPay-Required"]) ||
    textField(json["WeixinPay-Required"]) ||
    textField(json.weixin_pay_required);
  if (!trade || !code) {
    const error = new Error(
      trade
        ? "支付凭据不完整。保留这个单号，用相同参数加上 --out-trade-no 再执行一次，不要新开一笔"
        : "支付凭据不完整。不要马上再执行，马上再跑会再生成一笔订单",
    );
    error.code = "API_ERROR";
    if (trade) error.outTradeNo = trade;
    attachTrace(error, res);
    throw error;
  }
  return {
    paymentRequired: true,
    outTradeNo: trade,
    paymentCode: code,
    amount: textField(json.amount) || "0.20",
    requestId: pickTrace(res) || undefined,
  };
}

async function invoke(payload, outTradeNo) {
  const body = JSON.stringify(payload);
  const headers = {
    "Content-Type": "application/json",
    "Content-Length": Buffer.byteLength(body),
  };
  if (outTradeNo) headers["X-Out-Trade-No"] = outTradeNo;
  // POST 不自动重试 5xx：无单号时服务端可能已创建订单，重试会开第二笔。
  const res = await request("POST", config.INVOKE_PATH, headers, body, { retryOn5xx: false });
  if (res.status === 402) return paymentFrom402(res);
  const httpCode = statusCode(res);
  if (httpCode || res.status !== 200 || !res.json || res.json.code !== "SUCCESS") {
    const fallback = outTradeNo
      ? `支付确认失败 HTTP ${res.status}`
      : `下单失败 HTTP ${res.status}`;
    const error = responseError(res, fallback);
    if (httpCode) error.code = httpCode;
    if (!outTradeNo && res.status >= 500 && res.status <= 599) {
      error.code = "API_ERROR";
      error.message =
        `${error.message || fallback}。下单请求未自动重试；不要立即用相同参数再跑，可能已生成订单。若未出现支付码，稍后再新开一笔`;
    }
    throw error;
  }
  return {
    paymentRequired: false,
    content: res.json.content,
    outTradeNo:
      textField(res.json.out_trade_no) ||
      textField(header(res.headers, "x-out-trade-no")) ||
      textField(outTradeNo),
    requestId: pickTrace(res) || undefined,
  };
}

function responseError(res, fallback) {
  const body = res.json || {};
  const error = new Error(body.message || body.errmsg || fallback);
  error.code = statusCode(res) || body.code || "API_ERROR";
  error.status = res.status;
  if (body.out_trade_no) error.outTradeNo = body.out_trade_no;
  attachTrace(error, res);
  return error;
}

async function pollTask(outTradeNo, taskId) {
  const path = `${config.TASK_PATH}?id=${encodeURIComponent(taskId)}`;
  for (let i = 0; i < config.POLL_ATTEMPTS; i += 1) {
    const res = await request("GET", path, { "X-Out-Trade-No": outTradeNo }, null, {
      retryOn5xx: true,
      retryOn429: true,
    });
    const code = res.json && res.json.code;
    if (res.status === 200 && code === "PENDING") {
      if (i < config.POLL_ATTEMPTS - 1) await sleep(config.POLL_INTERVAL_MS);
      continue;
    }
    if (res.status === 200 && code === "SUCCESS") return res.json;
    const httpCode = statusCode(res);
    const error = responseError(res, `查询失败 HTTP ${res.status}`);
    if (httpCode) error.code = httpCode;
    else if (!error.code || error.code === "API_ERROR") error.code = code || "TASK";
    throw error;
  }
  const error = new Error(
    `结果仍在处理中（已等待 ${config.POLL_ATTEMPTS} 次，约 ${Math.round((config.POLL_ATTEMPTS * config.POLL_INTERVAL_MS) / 1000)} 秒）。请用同一 --out-trade-no 再查一次`,
  );
  error.code = "PENDING";
  throw error;
}

module.exports = { invoke, pollTask, paymentFrom402, pickTrace, statusCode };
