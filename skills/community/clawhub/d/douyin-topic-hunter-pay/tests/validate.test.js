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
const { parseDouyinUser, parseDouyinAweme } = require("../scripts/url");
const { paymentFrom402, statusCode, pickTrace } = require("../scripts/pay");
const config = require("../scripts/config");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

const searchSpec = {
  action: "search",
  limitText: "付费版综合搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort_type", "publish_time", "filter_duration", "content_type", "limit"],
  defaults: { sort_type: 0, publish_time: 0, filter_duration: 0, content_type: 0, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    sort_type: { kind: "int", flag: "--sort", oneOf: [0, 1, 2] },
    publish_time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 180] },
    filter_duration: { kind: "int", flag: "--duration", oneOf: [0, 1, 2, 3] },
    content_type: { kind: "int", flag: "--content", oneOf: [0, 1, 2] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  body(values) {
    return {
      keyword: values.keyword,
      sort_type: values.sort_type,
      publish_time: values.publish_time,
      filter_duration: values.filter_duration,
      content_type: values.content_type,
      limit: values.limit,
    };
  },
};

const postSpec = {
  action: "post",
  urlKind: "user",
  limitText: "付费版作品最多 30 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 30, planLimit: true },
  },
  defaults: { limit: 10, out_trade_no: "" },
  body(values) {
    return { url: values.url, limit: values.limit };
  },
};

const detailSpec = {
  action: "detail",
  urlKind: "aweme",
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

const userSearchSpec = {
  action: "user_search",
  limitText: "付费版用户搜索最多 20 条。",
  required: ["keyword"],
  numbers: ["fans", "type", "limit"],
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    fans: { kind: "int", flag: "--fans", oneOf: [0, 1, 2, 3, 4, 5] },
    type: { kind: "int", flag: "--type", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 20, planLimit: true },
  },
  defaults: { fans: 0, type: 0, limit: 10, out_trade_no: "" },
  body(values) {
    return {
      keyword: values.keyword,
      fans: values.fans,
      type: values.type,
      limit: values.limit,
    };
  },
};

const hotSpec = {
  action: "hot",
  required: [],
  numbers: [],
  rules: {
    category: {
      kind: "string",
      label: "热榜类目",
      flag: "--category",
      minRunes: 1,
      maxRunes: 32,
      oneOf: ["default", "seeding", "fun", "social", "challenge"],
    },
  },
  defaults: { category: "default", out_trade_no: "" },
  body(values) {
    return { category: values.category };
  },
};

const commentSpec = {
  action: "comment",
  urlKind: "aweme",
  limitText: "付费版评论最多 50 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 50, planLimit: true },
  },
  defaults: { limit: 20, out_trade_no: "" },
  body(values) {
    return { url: values.url, limit: values.limit };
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
    const parsed = parseArgs(["node", "x", "--keyword", "AI", "--dry-run"], searchSpec);
    assert.equal(parsed.values.dry_run, true);
    assert.equal(parsed.values.keyword, "AI");
  });

  it("ignores prototype pollution keys in --json-args", () => {
    const parsed = parseArgs(
      [
        "node",
        "x",
        "--json-args",
        '{"keyword":"AI","__proto__":{"polluted":true},"constructor":{"polluted":true},"evil":1}',
      ],
      searchSpec,
    );
    assert.equal(parsed.values.keyword, "AI");
    assert.equal(parsed.values.evil, undefined);
    assert.equal({}.polluted, undefined);
  });
});

describe("buildPayload", () => {
  it("rejects empty keyword before payment", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: "   " });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("rejects plan limit before payment", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: "AI", limit: 31 });
    assert.equal(built.error.code, "PLAN_LIMIT");
  });

  it("builds a search request body", () => {
    const built = buildPayload(searchSpec, { ...searchSpec.defaults, keyword: " AI ", limit: 5, sort_type: 1 });
    assert.equal(built.payload.keyword, "AI");
    assert.equal(built.payload.limit, 5);
    assert.equal(built.payload.sort_type, 1);
    assert.equal(built.payload.action, "search");
  });

  it("rejects a video URL for post", () => {
    const built = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "https://www.douyin.com/video/123",
    });
    assert.equal(built.error.code, "INVALID_ARGS");
  });

  it("normalizes a profile URL for post", () => {
    const built = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "https://www.douyin.com/user/MS4wLjAB?from=1",
    });
    assert.equal(built.payload.url, "https://www.douyin.com/user/MS4wLjAB");
  });

  it("rejects a profile URL for detail", () => {
    const built = buildPayload(detailSpec, {
      ...detailSpec.defaults,
      url: "https://www.douyin.com/user/MS4wLjAB",
    });
    assert.equal(built.error.code, "INVALID_ARGS");
  });
});

describe("url", () => {
  it("parses user and aweme inputs", () => {
    assert.equal(parseDouyinUser("hello"), "");
    assert.equal(parseDouyinUser("MS4wLjABxxxx"), "MS4wLjABxxxx");
    assert.equal(parseDouyinAweme("12345678"), "12345678");
    assert.equal(parseDouyinAweme("https://www.douyin.com/user/MS4wLjAB"), "");
  });
});

describe("describeResult", () => {
  it("maps empty arrays to NO_MATCH", () => {
    assert.equal(describeResult("search", []).error_code, "NO_MATCH");
    assert.equal(describeResult("hot", []).error_code, "NO_MATCH");
    assert.equal(describeResult("hot", [{ word: "AI" }]).error_code, "OK");
  });

  it("maps post error to FAILED", () => {
    assert.equal(describeResult("post", { error: "账号不存在" }).error_code, "FAILED");
  });

  it("maps detail with fields to OK", () => {
    assert.equal(describeResult("detail", { aweme_id: "1", digg_count: 0 }).error_code, "OK");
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

describe("backend contract", () => {
  it("matches Go skillpay routes and identity", () => {
    assert.equal(config.HOST, "www.guaikei.com");
    assert.equal(config.INVOKE_PATH, "/skillpay/invoke");
    assert.equal(config.TASK_PATH, "/skillpay/douyin/task");
    assert.equal(config.SKILL_ID, "douyin-topic-hunter-pay");
    assert.equal(config.SKILL_VERSION, pkg.version);
    assert.equal(config.POLL_ATTEMPTS, 8);
    assert.equal(config.POLL_INTERVAL_MS, 3000);
    assert.equal(config.REQUEST_TIMEOUT_MS, 20000);
  });

  it("builds bodies Go douyinPayRequest accepts", () => {
    const search = buildPayload(searchSpec, {
      ...searchSpec.defaults,
      keyword: "AI",
      sort_type: 2,
      publish_time: 7,
      filter_duration: 1,
      content_type: 1,
      limit: 10,
    });
    assert.deepEqual(Object.keys(search.payload).sort(), [
      "action",
      "content_type",
      "filter_duration",
      "keyword",
      "limit",
      "publish_time",
      "skill_id",
      "skill_version",
      "sort_type",
    ]);

    const hot = buildPayload(hotSpec, { ...hotSpec.defaults });
    assert.equal(hot.payload.action, "hot");
    assert.equal(hot.payload.category, "default");
    assert.deepEqual(Object.keys(hot.payload).sort(), [
      "action",
      "category",
      "skill_id",
      "skill_version",
    ]);
    assert.equal(
      buildPayload(hotSpec, { ...hotSpec.defaults, category: "nope" }).error.code,
      "INVALID_ARGS",
    );
    const hotFun = buildPayload(hotSpec, { ...hotSpec.defaults, category: "fun" });
    assert.equal(hotFun.payload.category, "fun");

    const users = buildPayload(userSearchSpec, { ...userSearchSpec.defaults, keyword: "达人" });
    assert.equal(users.payload.action, "user_search");
    assert.equal(users.payload.fans, 0);
    assert.equal(users.payload.type, 0);
    const usersFiltered = buildPayload(userSearchSpec, {
      ...userSearchSpec.defaults,
      keyword: "达人",
      fans: 3,
      type: 2,
    });
    assert.equal(usersFiltered.payload.fans, 3);
    assert.equal(usersFiltered.payload.type, 2);
    assert.equal(
      buildPayload(userSearchSpec, { ...userSearchSpec.defaults, keyword: "达人", fans: 9 }).error
        .code,
      "INVALID_ARGS",
    );

    const post = buildPayload(postSpec, {
      ...postSpec.defaults,
      url: "MS4wLjABAAAA_demo",
      limit: 0,
    });
    assert.equal(post.payload.action, "post");
    assert.equal(post.payload.limit, 0);

    const comment = buildPayload(commentSpec, {
      ...commentSpec.defaults,
      url: "7123456789012345678",
      limit: 50,
    });
    assert.equal(comment.payload.action, "comment");
    assert.equal(comment.payload.limit, 50);

    assert.equal(buildPayload(commentSpec, { ...commentSpec.defaults, url: "1", limit: 51 }).error.code, "PLAN_LIMIT");
  });
});

describe("cli dry-run", () => {
  it("covers six commands including hot", () => {
    const cases = [
      ["search-cli.js", ["--keyword", "AI", "--sort", "1", "--dry-run"], "search"],
      ["user-search-cli.js", ["--keyword", "AI", "--dry-run"], "user_search"],
      ["hot-cli.js", ["--dry-run"], "hot"],
      ["hot-cli.js", ["--category", "seeding", "--dry-run"], "hot"],
      ["post-cli.js", ["--url", "https://www.douyin.com/user/MS4wLjABAAAA", "--limit", "0", "--dry-run"], "post"],
      ["detail-cli.js", ["--url", "https://www.douyin.com/video/7123456789012345678", "--dry-run"], "detail"],
      ["comment-cli.js", ["--url", "https://www.douyin.com/note/7123456789012345678", "--limit", "10", "--dry-run"], "comment"],
    ];
    for (const [script, args, action] of cases) {
      const { status, json } = dryRun(script, args);
      assert.equal(status, 0, script);
      assert.equal(json.status, "dry_run");
      assert.equal(json.request.action, action);
      assert.equal(json.request.skill_id, "douyin-topic-hunter-pay");
      assert.equal(json.request.skill_version, pkg.version);
    }
  });
});
