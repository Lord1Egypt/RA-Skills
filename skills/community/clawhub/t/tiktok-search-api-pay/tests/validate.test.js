const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const {
  takeInt,
  parseArgs,
  buildPayload,
  normalizeResults,
  describeResult,
  publicCode,
} = require("../scripts/run");
const { parseVideoUrl, parseProfileUrl } = require("../scripts/url");
const { normalizeSearchRegion } = require("../scripts/region");
const { paymentFrom402, statusCode, pickTrace } = require("../scripts/pay");
const config = require("../scripts/config");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

const searchSpec = {
  action: "tt_search",
  limitText: "付费版 TikTok 搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort", "time", "limit"],
  defaults: { sort: 0, time: 0, region: "", limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 100 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 30, 90, 180] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  body(values) {
    let region = "";
    try {
      region = normalizeSearchRegion(values.region);
    } catch (err) {
      const error = new Error(err.message);
      error.code = "INVALID_ARGS";
      throw error;
    }
    const out = {
      keyword: values.keyword,
      sort: values.sort,
      time: values.time,
      limit: values.limit,
    };
    if (region) out.region = region;
    return out;
  },
};

const postSpec = {
  action: "tt_post",
  urlKind: "profile",
  limitText: "付费版 TikTok 博主作品最多 30 条。",
  required: ["url"],
  numbers: ["sort", "limit"],
  defaults: { sort: 0, limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  body(values) {
    return { url: values.url, sort: values.sort, limit: values.limit };
  },
};

const commentSpec = {
  action: "tt_comment",
  urlKind: "video",
  limitText: "付费版 TikTok 评论最多 40 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 40, planLimit: true },
  },
  body(values) {
    return { url: values.url, limit: values.limit };
  },
};

function dryRun(script, args) {
  const result = spawnSync(process.execPath, [path.join(root, "scripts", script), ...args], {
    encoding: "utf8",
  });
  assert.equal(result.status, 0, result.stderr || result.stdout);
  return JSON.parse(result.stdout.trim().split("\n").pop());
}

describe("config", () => {
  it("matches package and skill pay paths", () => {
    assert.equal(config.SKILL_ID, "tiktok-search-api-pay");
    assert.equal(config.SKILL_VERSION, pkg.version);
    assert.equal(config.HOST, "www.guaikei.com");
    assert.equal(config.INVOKE_PATH, "/skillpay/invoke");
    assert.equal(config.TASK_PATH, "/skillpay/tiktok/task");
  });
});

describe("url", () => {
  it("parses profile, @username, and sec_uid", () => {
    assert.equal(
      parseProfileUrl("https://www.tiktok.com/@example_user"),
      "https://www.tiktok.com/@example_user",
    );
    assert.equal(parseProfileUrl("@example_user"), "https://www.tiktok.com/@example_user");
    assert.equal(parseProfileUrl("MS4wLjABAAAAabcdefgh"), "MS4wLjABAAAAabcdefgh");
    assert.equal(parseProfileUrl("7123456789012345678"), "");
    assert.equal(parseProfileUrl("https://vm.tiktok.com/ZMabc"), "");
  });

  it("parses video urls and bare aweme_id", () => {
    assert.equal(
      parseVideoUrl("https://www.tiktok.com/@example_user/video/7123456789012345678"),
      "https://www.tiktok.com/@example_user/video/7123456789012345678",
    );
    assert.equal(parseVideoUrl("7123456789012345678"), "7123456789012345678");
    assert.equal(parseVideoUrl("https://www.tiktok.com/@example_user"), "");
    assert.equal(parseVideoUrl("https://vt.tiktok.com/ZMabc"), "");
    assert.equal(parseVideoUrl("https://www.tiktok.com/@u/photo/1"), "");
  });

  it("extracts url from share text", () => {
    const share =
      "看这个 https://www.tiktok.com/@example_user/video/7123456789012345678?is_from_webapp=1 复制打开";
    assert.equal(
      parseVideoUrl(share),
      "https://www.tiktok.com/@example_user/video/7123456789012345678",
    );
  });
});

describe("buildPayload", () => {
  it("builds search payload", () => {
    const { payload, error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 1,
      time: 7,
      limit: 10,
    });
    assert.equal(error, undefined);
    assert.equal(payload.skill_id, "tiktok-search-api-pay");
    assert.equal(payload.action, "tt_search");
    assert.equal(payload.sort, 1);
    assert.equal(payload.time, 7);
    assert.equal(payload.limit, 10);
    assert.equal("region" in payload, false);
  });

  it("keeps canonical region and aliases UK to GB", () => {
    const jp = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 0,
      region: "jp",
      limit: 10,
    });
    assert.equal(jp.error, undefined);
    assert.equal(jp.payload.region, "JP");

    const uk = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 0,
      region: "UK",
      limit: 10,
    });
    assert.equal(uk.error, undefined);
    assert.equal(uk.payload.region, "GB");
  });

  it("rejects illegal search region", () => {
    const { error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 0,
      region: "XX",
      limit: 10,
    });
    assert.equal(error.code, "INVALID_ARGS");
    assert.match(error.message, /ISO 3166-1|region/i);
  });

  it("rejects search over plan limit", () => {
    const { error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 0,
      limit: 31,
    });
    assert.equal(error.code, "PLAN_LIMIT");
  });

  it("rejects illegal search time", () => {
    const { error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 2,
      limit: 10,
    });
    assert.equal(error.code, "INVALID_ARGS");
  });

  it("builds post and comment payloads", () => {
    const post = buildPayload(postSpec, {
      url: "https://www.tiktok.com/@example_user",
      sort: 0,
      limit: 20,
    });
    assert.equal(post.error, undefined);
    assert.equal(post.payload.action, "tt_post");
    assert.equal(post.payload.limit, 20);
    assert.equal(post.payload.sort, 0);

    const comment = buildPayload(commentSpec, {
      url: "7123456789012345678",
      limit: 40,
    });
    assert.equal(comment.error, undefined);
    assert.equal(comment.payload.action, "tt_comment");
    assert.equal(comment.payload.url, "7123456789012345678");
  });

  it("rejects video url for post", () => {
    const { error } = buildPayload(postSpec, {
      url: "https://www.tiktok.com/@u/video/7123456789012345678",
      sort: 0,
      limit: 10,
    });
    assert.equal(error.code, "INVALID_ARGS");
  });

  it("rejects comment over plan limit", () => {
    const { error } = buildPayload(commentSpec, {
      url: "7123456789012345678",
      limit: 41,
    });
    assert.equal(error.code, "PLAN_LIMIT");
  });
});

describe("normalizeResults", () => {
  it("drops placeholder posts and empty comments", () => {
    const posts = normalizeResults("tt_post", [
      { aweme_id: "", desc: "No more videos" },
      { aweme_id: "7123", desc: "ok" },
    ]);
    assert.equal(posts.length, 1);
    assert.equal(posts[0].aweme_id, "7123");

    const comments = normalizeResults("tt_comment", [
      { text: "orphan" },
      { cid: "c1", text: "hi" },
    ]);
    assert.equal(comments.length, 1);
    assert.equal(comments[0].cid, "c1");

    assert.equal(
      describeResult("tt_post", normalizeResults("tt_post", [{ aweme_id: "", desc: "No more videos" }]))
        .status,
      "empty",
    );
  });
});

describe("describeResult", () => {
  it("treats all three actions as arrays", () => {
    assert.equal(describeResult("tt_search", [{ aweme_id: "1" }]).status, "success");
    assert.equal(describeResult("tt_search", []).status, "empty");
    assert.equal(describeResult("tt_post", [{ aweme_id: "2" }]).status, "success");
    assert.equal(describeResult("tt_post", []).status, "empty");
    assert.equal(describeResult("tt_comment", [{ text: "hi" }]).status, "success");
  });
});

describe("helpers", () => {
  it("takeInt / publicCode / parseArgs", () => {
    assert.equal(takeInt("12"), 12);
    assert.equal(publicCode("PENDING"), "PENDING");
    assert.equal(publicCode("SOMETHING_ELSE"), "API_ERROR");
    const parsed = parseArgs(
      ["node", "x", "--keyword", "AI", "--sort", "1", "--limit", "10"],
      searchSpec,
    );
    assert.equal(parsed.values.keyword, "AI");
    assert.equal(parsed.values.sort, 1);
    assert.equal(parsed.values.limit, 10);
  });

  it("paymentFrom402 reads header and body", () => {
    const paid = paymentFrom402({
      status: 402,
      headers: { "weixinpay-required": "code1", "x-out-trade-no": "S1" },
      json: { out_trade_no: "S1", amount: "0.20", WeixinPay: { "WeixinPay-Required": "code1" } },
    });
    assert.equal(paid.outTradeNo, "S1");
    assert.equal(paid.paymentCode, "code1");
    assert.equal(statusCode({ status: 429 }), "RATE_LIMITED");
    assert.equal(pickTrace({ headers: { "x-request-id": "r1" }, json: {} }), "r1");
  });
});

describe("cli dry-run", () => {
  it("search / post / comment dry-run", () => {
    const search = dryRun("search-cli.js", [
      "--keyword",
      "AI",
      "--sort",
      "1",
      "--region",
      "JP",
      "--dry-run",
    ]);
    assert.equal(search.status, "dry_run");
    assert.equal(search.request.action, "tt_search");
    assert.equal(search.request.region, "JP");
    assert.equal(search.request.limit, 10);

    const searchDefault = dryRun("search-cli.js", ["--keyword", "AI", "--dry-run"]);
    assert.equal(searchDefault.status, "dry_run");
    assert.equal("region" in searchDefault.request, false);

    const post = dryRun("post-cli.js", [
      "--url",
      "https://www.tiktok.com/@example_user",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(post.status, "dry_run");
    assert.equal(post.request.action, "tt_post");
    assert.equal(post.request.limit, 20);

    const comment = dryRun("comment-cli.js", [
      "--url",
      "7123456789012345678",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(comment.status, "dry_run");
    assert.equal(comment.request.action, "tt_comment");
    assert.equal(comment.request.limit, 20);
  });

  it("prints version", () => {
    const result = spawnSync(process.execPath, [path.join(root, "scripts", "search-cli.js"), "--version"], {
      encoding: "utf8",
    });
    assert.equal(result.status, 0);
    assert.equal(result.stdout.trim(), pkg.version);
  });
});
