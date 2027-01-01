const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const {
  takeInt,
  parseArgs,
  buildPayload,
  describeResult,
  publicCode,
} = require("../scripts/run");
const {
  parseNoteUrl,
  parseProfileUrl,
  isBareAmbiguous24Id,
  assertExpiredAt,
  defaultExpiredAt,
  BARE_24_ID_MESSAGE,
} = require("../scripts/url");
const { paymentFrom402, statusCode, pickTrace } = require("../scripts/pay");
const config = require("../scripts/config");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

const searchSpec = {
  action: "xhs_search",
  limitText: "付费版笔记搜索最多 16 条。",
  required: ["keyword"],
  numbers: ["type", "sort", "time", "limit"],
  defaults: { type: 0, sort: 0, time: 0, limit: 16, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    type: { kind: "int", flag: "--type", oneOf: [0, 1, 2] },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1, 2, 3, 4] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 16, planLimit: true },
  },
  body(values) {
    return {
      keyword: values.keyword,
      type: values.type,
      sort: values.sort,
      time: values.time,
      limit: values.limit,
    };
  },
};

const postSpec = {
  action: "xhs_post",
  urlKind: "profile",
  limitText: "付费版博主笔记最多 16 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 300 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 16, planLimit: true },
  },
  defaults: { limit: 10, out_trade_no: "" },
  body(values) {
    return { url: values.url, limit: values.limit };
  },
};

const detailSpec = {
  action: "xhs_detail",
  urlKind: "note",
  required: ["url"],
  numbers: [],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
  },
  defaults: { out_trade_no: "" },
  body(values) {
    return { url: values.url };
  },
};

const commentSpec = {
  action: "xhs_comment",
  urlKind: "note",
  limitText: "付费版笔记评论最多 9 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 9, planLimit: true },
  },
  defaults: { limit: 9, out_trade_no: "", expired_at: "" },
  body(values) {
    const out = { url: values.url, limit: values.limit };
    if (values.expired_at != null && values.expired_at !== "") out.expired_at = values.expired_at;
    return out;
  },
};

function dryRun(script, args) {
  const result = spawnSync(process.execPath, [path.join(root, "scripts", script), ...args], {
    encoding: "utf8",
    cwd: root,
  });
  const line = (result.stdout || "").trim().split(/\r?\n/).pop() || "";
  let json = null;
  try {
    json = JSON.parse(line);
  } catch (_) {
    json = null;
  }
  return { status: result.status, json, stderr: result.stderr || "" };
}

describe("takeInt", () => {
  it("keeps only whole-number strings", () => {
    assert.equal(takeInt("10"), 10);
    assert.equal(takeInt("10.5"), "10.5");
    assert.equal(takeInt(true), true);
  });
});

describe("parseArgs", () => {
  it("rejects broken --json-args", () => {
    assert.throws(
      () => parseArgs(["node", "x", "--json-args", "{bad"], searchSpec),
      (err) => err.code === "INVALID_ARGS",
    );
  });

  it("sets dry_run from a bare flag", () => {
    const parsed = parseArgs(["node", "x", "--keyword", "露营", "--dry-run"], searchSpec);
    assert.equal(parsed.values.dry_run, true);
    assert.equal(parsed.values.keyword, "露营");
  });

  it("maps --expire to expired_at", () => {
    const parsed = parseArgs(["node", "x", "--url", "a", "--expire", "30"], commentSpec);
    assert.equal(parsed.values.expired_at, "30");
  });

  it("rejects bare --out-trade-no without a value", () => {
    assert.throws(
      () => parseArgs(["node", "x", "--keyword", "露营", "--out-trade-no"], searchSpec),
      (err) => err.code === "INVALID_ARGS" && /out-trade-no/.test(err.message),
    );
  });

  it("rejects bare --url without a value", () => {
    assert.throws(
      () => parseArgs(["node", "x", "--url", "--dry-run"], detailSpec),
      (err) => err.code === "INVALID_ARGS" && /--url/.test(err.message),
    );
  });

  it("ignores prototype pollution keys in --json-args", () => {
    const parsed = parseArgs(
      [
        "node",
        "x",
        "--json-args",
        '{"keyword":"露营","__proto__":{"polluted":true},"constructor":{"polluted":true},"evil":1}',
      ],
      searchSpec,
    );
    assert.equal(parsed.values.keyword, "露营");
    assert.equal(parsed.values.evil, undefined);
    assert.equal({}.polluted, undefined);
  });
});

describe("buildPayload", () => {
  it("rejects empty keyword before payment", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: "   " });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("rejects link-like keyword", () => {
    const built = buildPayload(searchSpec, {
      ...searchSpec.defaults,
      keyword: "https://www.xiaohongshu.com/explore/1",
    });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("rejects plan limit before payment", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: "露营", limit: 17 });
    assert.equal(built.error.code, "PLAN_LIMIT");
  });

  it("rejects illegal enum before payment", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: "露营", sort: 9 });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("builds a search request body", () => {
    const built = buildPayload(searchSpec, {
      ...searchSpec.defaults,
      keyword: " 露营装备 ",
      limit: 5,
      sort: 2,
      type: 2,
      time: 2,
    });
    assert.equal(built.payload.keyword, "露营装备");
    assert.equal(built.payload.limit, 5);
    assert.equal(built.payload.sort, 2);
    assert.equal(built.payload.action, "xhs_search");
  });

  it("rejects a note URL for post", () => {
    const built = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa",
    });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("normalizes a profile URL for post", () => {
    const built = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "https://xiaohongshu.com/user/profile/66a8aaaaaaaaaaaaaaaaaaaa?xsec_token=abc",
    });
    assert.equal(
      built.payload.url,
      "https://www.xiaohongshu.com/user/profile/66a8aaaaaaaaaaaaaaaaaaaa?xsec_token=abc",
    );
    assert.equal(built.payload.limit, 10);
  });

  it("rejects a profile URL for detail", () => {
    const built = buildPayload(detailSpec, {
      ...detailSpec.defaults,
      url: "https://www.xiaohongshu.com/user/profile/66a8aaaaaaaaaaaaaaaaaaaa",
    });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("fills default expired_at for comment", () => {
    const built = buildPayload(commentSpec, {
      ...commentSpec.defaults,
      url: "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa",
    });
    assert.equal(built.payload.action, "xhs_comment");
    assert.match(built.payload.expired_at, /^\d{4}-\d{2}-\d{2} 00:00:00$/);
  });

  it("keeps days expired_at as string", () => {
    const built = buildPayload(commentSpec, {
      ...commentSpec.defaults,
      url: "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa",
      expired_at: "30",
    });
    assert.equal(built.payload.expired_at, "30");
  });

  it("rejects bare 24-hex id before payment", () => {
    const detail = buildPayload(detailSpec, {
      ...detailSpec.defaults,
      url: "66a8aaaaaaaaaaaaaaaaaaaa",
    });
    assert.equal(detail.error.code, "INVALID_ARGS");
    assert.equal(detail.error.message, BARE_24_ID_MESSAGE);
    const post = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "66a8aaaaaaaaaaaaaaaaaaaa",
    });
    assert.equal(post.error.code, "INVALID_ARGS");
    assert.equal(post.error.message, BARE_24_ID_MESSAGE);
  });
});

describe("url", () => {
  it("parses note and profile inputs", () => {
    assert.equal(parseNoteUrl("hello"), "");
    assert.equal(isBareAmbiguous24Id("66a8aaaaaaaaaaaaaaaaaaaa"), true);
    assert.equal(parseNoteUrl("66a8aaaaaaaaaaaaaaaaaaaa"), "");
    assert.equal(parseProfileUrl("66a8aaaaaaaaaaaaaaaaaaaa"), "");
    assert.equal(parseProfileUrl("66a8aaaaaaaaaaaaaaaaaaaaaaaab"), "66a8aaaaaaaaaaaaaaaaaaaaaaaab");
    assert.equal(parseNoteUrl("https://www.xiaohongshu.com/user/profile/66a8aaaaaaaaaaaaaaaaaaaa"), "");
    assert.equal(parseProfileUrl("https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa"), "");
    assert.ok(parseNoteUrl("https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa"));
  });

  it("validates expired_at", () => {
    assert.equal(assertExpiredAt("30"), "30");
    assert.equal(assertExpiredAt("2024-01-01 12:00:00"), "2024-01-01 12:00:00");
    assert.match(defaultExpiredAt(), /^\d{4}-\d{2}-\d{2} 00:00:00$/);
    assert.throws(() => assertExpiredAt("1794687827"), (err) => err.code === "INVALID_ARGS");
  });
});

describe("describeResult", () => {
  it("maps empty arrays to NO_MATCH", () => {
    assert.equal(describeResult("xhs_search", []).error_code, "NO_MATCH");
  });

  it("maps content.error to FAILED for all actions", () => {
    assert.equal(describeResult("xhs_post", { error: "账号不存在" }).error_code, "FAILED");
    assert.equal(describeResult("xhs_detail", { error: "笔记不存在" }).error_code, "FAILED");
    assert.equal(describeResult("xhs_search", { error: "失败" }).error_code, "FAILED");
  });

  it("maps empty object for search to NO_MATCH", () => {
    assert.equal(describeResult("xhs_search", {}).error_code, "NO_MATCH");
  });

  it("maps detail with fields to OK", () => {
    assert.equal(describeResult("xhs_detail", { title: "a", liked_count: "0" }).error_code, "OK");
  });

  it("maps post with note list to OK", () => {
    assert.equal(
      describeResult("xhs_post", { user: { nickname: "a" }, note: [{ id: "1" }] }).error_code,
      "OK",
    );
  });
});

describe("publicCode", () => {
  it("keeps known codes and collapses the rest", () => {
    assert.equal(publicCode("INVALID_ARGS"), "INVALID_ARGS");
    assert.equal(publicCode("EXPIRED"), "EXPIRED");
    assert.equal(publicCode("CONFIG"), "API_ERROR");
  });
});

describe("paymentFrom402", () => {
  it("rejects a 402 without credentials", () => {
    assert.throws(
      () => paymentFrom402({ headers: {}, json: {} }),
      (err) => err.code === "API_ERROR",
    );
  });

  it("reads header credentials", () => {
    const paid = paymentFrom402({
      headers: { "weixinpay-required": "code", "x-out-trade-no": "S1" },
      json: { amount: "0.20" },
    });
    assert.equal(paid.paymentCode, "code");
    assert.equal(paid.outTradeNo, "S1");
  });

  it("reads top-level WeixinPay-Required when header is missing", () => {
    const paid = paymentFrom402({
      headers: {},
      json: {
        out_trade_no: "S2",
        amount: "0.20",
        "WeixinPay-Required": "top-code",
      },
    });
    assert.equal(paid.paymentCode, "top-code");
    assert.equal(paid.outTradeNo, "S2");
  });

  it("reads weixin_pay_required when header and nested fields are missing", () => {
    const paid = paymentFrom402({
      headers: {},
      json: {
        out_trade_no: "S3",
        amount: "0.20",
        weixin_pay_required: "snake-code",
      },
    });
    assert.equal(paid.paymentCode, "snake-code");
    assert.equal(paid.outTradeNo, "S3");
  });

  it("prefers header when header and body disagree", () => {
    const paid = paymentFrom402({
      headers: { "weixinpay-required": "header-code", "x-out-trade-no": "S4" },
      json: {
        out_trade_no: "S4",
        "WeixinPay-Required": "body-code",
        WeixinPay: { "WeixinPay-Required": "nested-code" },
        weixin_pay_required: "snake-code",
      },
    });
    assert.equal(paid.paymentCode, "header-code");
    assert.equal(paid.outTradeNo, "S4");
  });
});

describe("http status mapping", () => {
  it("maps auth and rate limits", () => {
    assert.equal(statusCode({ status: 401 }), "AUTH_ERROR");
    assert.equal(statusCode({ status: 403 }), "AUTH_ERROR");
    assert.equal(statusCode({ status: 429 }), "RATE_LIMITED");
    assert.equal(statusCode({ status: 500 }), "");
  });

  it("picks request ids when present", () => {
    assert.equal(pickTrace({ headers: {}, json: { request_id: "r1" } }), "r1");
    assert.equal(pickTrace({ headers: { "x-trace-id": "t1" }, json: {} }), "t1");
    assert.equal(pickTrace({ headers: {}, json: {} }), "");
  });
});

describe("5xx retry policy", () => {
  it("documents POST no-retry and GET poll 5xx/429 retry via pay.js source contract", () => {
    const fs = require("node:fs");
    const src = fs.readFileSync(path.join(root, "scripts", "pay.js"), "utf8");
    assert.match(src, /retryOn5xx:\s*false/);
    assert.match(src, /retryOn5xx:\s*true/);
    assert.match(src, /retryOn429:\s*true/);
    assert.match(src, /不要立即用相同参数再跑/);
  });
});

describe("backend contract", () => {
  it("matches skillpay routes and identity", () => {
    assert.equal(config.HOST, "www.guaikei.com");
    assert.equal(config.INVOKE_PATH, "/skillpay/invoke");
    assert.equal(config.TASK_PATH, "/skillpay/xiaohongshu/task");
    assert.equal(config.SKILL_ID, "xhs-topic-hunter-pay");
    assert.equal(config.SKILL_VERSION, pkg.version);
    assert.equal(config.POLL_ATTEMPTS, 8);
    assert.equal(config.POLL_INTERVAL_MS, 3000);
    assert.equal(config.REQUEST_TIMEOUT_MS, 20000);
  });

  it("builds bodies the skillpay xhs request accepts", () => {
    const search = buildPayload(searchSpec, {
      ...searchSpec.defaults,
      keyword: "露营",
      type: 2,
      sort: 2,
      time: 2,
      limit: 10,
    });
    assert.deepEqual(Object.keys(search.payload).sort(), [
      "action",
      "keyword",
      "limit",
      "skill_id",
      "skill_version",
      "sort",
      "time",
      "type",
    ]);
    assert.equal(search.payload.action, "xhs_search");

    const post = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "66a8aaaaaaaaaaaaaaaaaaaaaaaab",
    });
    assert.equal(post.payload.action, "xhs_post");
    assert.equal(post.payload.limit, 10);
    assert.equal(
      buildPayload(postSpec, {
        ...postSpec.defaults,
        url: "66a8aaaaaaaaaaaaaaaaaaaaaaaab",
        limit: 0,
      }).payload.limit,
      0,
    );

    const comment = buildPayload(commentSpec, {
      ...commentSpec.defaults,
      url: "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa",
      limit: 9,
      expired_at: "30",
    });
    assert.equal(comment.payload.action, "xhs_comment");
    assert.equal(comment.payload.limit, 9);
    assert.equal(comment.payload.expired_at, "30");

    assert.equal(
      buildPayload(commentSpec, {
        ...commentSpec.defaults,
        url: "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa",
        limit: 10,
      }).error.code,
      "PLAN_LIMIT",
    );
  });
});

describe("cli dry-run", () => {
  it("covers four commands", () => {
    const cases = [
      ["search-cli.js", ["--keyword", "露营装备", "--sort", "2", "--dry-run"], "xhs_search"],
      [
        "post-cli.js",
        ["--url", "https://www.xiaohongshu.com/user/profile/66a8aaaaaaaaaaaaaaaaaaaa", "--dry-run"],
        "xhs_post",
      ],
      [
        "detail-cli.js",
        ["--url", "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa", "--dry-run"],
        "xhs_detail",
      ],
      [
        "comment-cli.js",
        ["--url", "https://www.xiaohongshu.com/explore/66a8aaaaaaaaaaaaaaaaaaaa", "--dry-run"],
        "xhs_comment",
      ],
    ];
    for (const [script, args, action] of cases) {
      const { status, json } = dryRun(script, args);
      assert.equal(status, 0, script);
      assert.equal(json.status, "dry_run");
      assert.equal(json.request.action, action);
      assert.equal(json.request.skill_id, "xhs-topic-hunter-pay");
      assert.equal(json.request.skill_version, pkg.version);
      if (action === "xhs_search") assert.equal(json.request.limit, 16);
      if (action === "xhs_post") assert.equal(json.request.limit, 10);
      if (action === "xhs_comment") assert.equal(json.request.limit, 9);
    }
  });
});

describe("cli --version and help", () => {
  it("prints package version", () => {
    const result = spawnSync(
      process.execPath,
      [path.join(root, "scripts", "search-cli.js"), "--version"],
      { cwd: root, encoding: "utf8", shell: false },
    );
    assert.equal(result.status, 0);
    assert.equal(String(result.stdout || "").trim(), pkg.version);
  });

  it("help mentions cost and --version", () => {
    const result = spawnSync(
      process.execPath,
      [path.join(root, "scripts", "search-cli.js"), "--help"],
      { cwd: root, encoding: "utf8", shell: false },
    );
    assert.equal(result.status, 0);
    const out = String(result.stdout || "");
    assert.match(out, /0\.20/);
    assert.match(out, /--version/);
  });
});

describe("packaging assets", () => {
  it("ships sample envelopes and action request schemas", () => {
    const fs = require("node:fs");
    const files = [
      "examples/sample-envelopes.json",
      "assets/search_cli_req.schema.json",
      "assets/post_cli_req.schema.json",
      "assets/detail_cli_req.schema.json",
      "assets/comment_cli_req.schema.json",
      "assets/output_envelope.schema.json",
    ];
    for (const rel of files) {
      assert.ok(fs.existsSync(path.join(root, rel)), rel);
    }
    const envelopes = JSON.parse(
      fs.readFileSync(path.join(root, "examples", "sample-envelopes.json"), "utf8"),
    );
    assert.ok(envelopes.payment_required);
    assert.ok(envelopes.empty_no_match);
    assert.ok(envelopes.post_success);
    assert.ok(envelopes.pending_error);
  });
});
