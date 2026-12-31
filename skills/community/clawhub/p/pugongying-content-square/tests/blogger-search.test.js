const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("child_process");
const path = require("path");
const pkg = require("../package.json");
const {
  parseRangeSpec,
  parseBloggerSearchJsonArgs,
  assertBloggerSearchOptions,
  assertBloggerFiltersOptions,
  formatFilterDictEntries,
  SORT_COLUMNS,
  MARKET_TARGETS,
  FILTER_DICT_KEYS,
} = require("../scripts/validate/blogger-search");
const { buildBloggerSearchBody } = require("../scripts/api/blogger-search");

const root = path.join(__dirname, "..");
const searchCli = path.join(root, "scripts", "pugongying", "blogger-search-cli.js");
const filtersCli = path.join(root, "scripts", "pugongying", "blogger-filters-cli.js");

function runCli(script, args, env = {}) {
  const result = spawnSync(process.execPath, [script, ...args], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, ...env },
    shell: false,
  });
  let json = null;
  const text = (result.stdout || "").trim();
  if (text.startsWith("{")) {
    try {
      json = JSON.parse(text);
    } catch (_) {
      json = null;
    }
  }
  return {
    code: result.status,
    stdout: result.stdout || "",
    stderr: result.stderr || "",
    json,
  };
}

describe("parseRangeSpec", () => {
  it("parses min:max, min:, :max, min-max, decimals, and objects", () => {
    assert.deepEqual(parseRangeSpec("10000:50000", "fans.count"), {
      min: 10000,
      max: 50000,
    });
    assert.deepEqual(parseRangeSpec("80:", "coop.reply_48h_ratio", { maxCap: 100, isPercent: true }), {
      min: 80,
    });
    assert.deepEqual(parseRangeSpec(":10000", "coop.pic_price"), {
      max: 10000,
    });
    assert.deepEqual(parseRangeSpec("0:5.5", "coop.pic_read_price"), {
      min: 0,
      max: 5.5,
    });
    assert.deepEqual(parseRangeSpec("1000-10000", "coop.pic_price"), {
      min: 1000,
      max: 10000,
    });
    assert.deepEqual(parseRangeSpec({ min: 0, max: 20 }, "coop.order_count"), {
      min: 0,
      max: 20,
    });
  });

  it("rejects empty, reversed, negative, percent>100, and malformed ranges", () => {
    assert.throws(() => parseRangeSpec(":", "fans.count"), /不能同时为空/);
    assert.throws(() => parseRangeSpec({}, "fans.count"), /不能同时为空/);
    assert.throws(() => parseRangeSpec("500:100", "fans.count"), /不能小于/);
    assert.throws(() => parseRangeSpec("-10:50", "fans.count"), /超出允许范围/);
    assert.throws(
      () => parseRangeSpec("120:", "coop.reply_48h_ratio", { maxCap: 100, isPercent: true }),
      /0-100/,
    );
    assert.throws(() => parseRangeSpec("abc", "fans.count"), /区间格式无效/);
    assert.throws(() => parseRangeSpec({ min: 1, extra: 2 }, "fans.count"), /未知键/);
  });
});

describe("assertBloggerSearchOptions & buildBloggerSearchBody", () => {
  it("supports minimal defaults and omits empty fields", () => {
    const opts = assertBloggerSearchOptions({});
    assert.equal(opts.keyword, "");
    assert.equal(opts.search_type, 1);
    assert.equal(opts.column, "comprehensiverank");
    assert.equal(opts.sort, "desc");
    assert.equal(opts.limit, undefined);

    const body = buildBloggerSearchBody(opts);
    assert.deepEqual(body, {
      search_type: 1,
      column: "comprehensiverank",
      sort: "desc",
    });
  });

  it("preserves meaningful zero enums (search_type=0, signed=0, marital=0, consumption=0, child_age=[0], min=0)", () => {
    const opts = assertBloggerSearchOptions({
      keyword: "小美",
      search_type: 0,
      signed: 0,
      fans_marital: 0,
      fans_consumption: 0,
      fans_child_age: ["0", "2,3"],
      pic_price: "0:5000",
      limit: 10,
    });
    const body = buildBloggerSearchBody(opts);
    assert.equal(body.search_type, 0);
    assert.equal(body.blogger.signed, 0);
    assert.equal(body.fans.marital_status, 0);
    assert.equal(body.fans.consumption_level, 0);
    assert.deepEqual(body.fans.child_age, [0, 2, 3]);
    assert.deepEqual(body.coop.pic_price, { min: 0, max: 5000 });
    assert.equal(body.limit, 10);
  });

  it("parses all 7 filter groups via flat flags and nested json-args", () => {
    const nested = parseBloggerSearchJsonArgs({
      keyword: "户外",
      search_type: 1,
      column: "mEngagementNum",
      sort: "desc",
      limit: 20,
      goal: { market_target: "estimateEngageCost" },
      blogger: {
        content_tag: ["美妆", "面部保养"],
        audience20: ["自在户外 自在户外-挑战极限者"],
        note_scene: ["汽车 购车 选车攻略"],
        industry_crowd: ["100123"],
        gender: "女",
        location: ["上海", "杭州"],
        signed: 1,
      },
      fans: {
        count: { min: 10000, max: 50000 },
        age: 3,
        gender: 2,
        device_price: ["5000-5999", "8000+"],
        device_brand: ["苹果", "华为"],
        location: ["上海"],
      },
      note: {
        read_median: { min: 5000 },
        thousand_like_percent: { min: 20, max: 40 },
        note_type: 2,
      },
      coop: {
        pic_price: { min: 1000, max: 10000 },
        reply_48h_ratio: { min: 80 },
        industry: "美妆个护",
        pic_read_price: { max: 5.5 },
      },
      live: {
        live_count: { min: 1, max: 10 },
        avg_gmv: { min: 50000 },
      },
      flags: {
        high_quality: true,
        exclude_low_active: true,
        is_star: false,
        industry_first: "美妆个护",
        industry_second: "护肤",
        activity_codes: ["act_001"],
      },
      dry_run: true,
    });
    const opts = assertBloggerSearchOptions(nested);
    assert.equal(opts.goal.market_target, "estimateEngageCost");
    assert.deepEqual(opts.blogger.industry_crowd, ["100123"]);
    assert.equal(opts.flags.high_quality, true);
    assert.equal(opts.flags.is_star, undefined);
    assert.equal(opts.flags.industry_second, "护肤");
    assert.equal(SORT_COLUMNS.size, 34);
    assert.equal(MARKET_TARGETS.size, 8);
    assert.equal(FILTER_DICT_KEYS.length, 12);
  });

  it("rejects invalid values, placeholders, unknown fields, and account-bound fields", () => {
    assert.throws(() => assertBloggerSearchOptions({ keyword: "a".repeat(51) }), /50/);
    assert.throws(() => assertBloggerSearchOptions({ search_type: 2 }), /search_type/);
    assert.throws(() => assertBloggerSearchOptions({ column: "badCol" }), /column/);
    assert.throws(() => assertBloggerSearchOptions({ sort: "up" }), /sort/);
    assert.throws(() => assertBloggerSearchOptions({ limit: 1001 }), /limit/);
    assert.throws(() => assertBloggerSearchOptions({ market_target: "bad" }), /market_target/);
    assert.throws(() => assertBloggerSearchOptions({ content_tag: ["全部"] }), /不支持 "全部"/);
    assert.throws(() => assertBloggerSearchOptions({ location: ["不限"] }), /不支持 "不限"/);
    assert.throws(() => assertBloggerSearchOptions({ coop_industry: "不限" }), /不支持 "不限"/);
    assert.throws(() => assertBloggerSearchOptions({ gender: "female" }), /男 或 女/);
    assert.throws(() => assertBloggerSearchOptions({ signed: -1 }), /blogger\.signed/);
    assert.throws(() => assertBloggerSearchOptions({ fans_child_age: ["1"] }), /child_age/);
    assert.throws(() => assertBloggerSearchOptions({ fans_device_price: ["9999"] }), /device_price/);
    assert.throws(() => assertBloggerSearchOptions({ fans_device_brand: ["诺基亚"] }), /device_brand/);
    assert.throws(() => assertBloggerSearchOptions({ note_type: 3 }), /note_type/);
    assert.throws(() => assertBloggerSearchOptions({ industry_crowd: ["身心疗愈"] }), /数字 ID/);
    assert.throws(() => assertBloggerSearchOptions({ industry_second: "护肤" }), /industry_first/);
    assert.throws(
      () => parseBloggerSearchJsonArgs({ brand_user_id: "123" }),
      /不在当前支持的公开筛选范围内/,
    );
    assert.throws(
      () => parseBloggerSearchJsonArgs({ flags: { exclude_cooperated: true } }),
      /不在当前支持的公开筛选范围内/,
    );
    assert.throws(
      () => parseBloggerSearchJsonArgs({ unknown_top: 1 }),
      /未知字段/,
    );
  });
});

describe("blogger-filters validation & tree formatting", () => {
  it("resolves aliases and rejects unknown keys", () => {
    const opts = assertBloggerFiltersOptions({
      key: "contentTags,audienceGroup,automotiveIndustryTag,content_tags",
      search: "户外",
      limit: 20,
    });
    assert.deepEqual(opts.keys, ["content_tags", "audience20", "industry_crowd"]);
    assert.equal(opts.search, "户外");
    assert.equal(opts.limit, 20);

    assert.throws(() => assertBloggerFiltersOptions({ key: "market" }), /不支持的字典键/);
    assert.throws(() => assertBloggerFiltersOptions({ limit: 501 }), /limit/);
  });

  it("extracts ready-to-use values for complex dict shapes", () => {
    const sampleData = {
      content_theme: [{ label: "测评类", children: [{ label: "口播" }] }],
      audience20: [
        {
          label: "二十大人群",
          children: [
            { label: "自在户外", children: [{ label: "挑战极限者" }] },
          ],
        },
      ],
      note_scenes: [
        { label: "汽车", children: [{ label: "购车", children: ["选车攻略"] }] },
      ],
      industry_crowd: [
        {
          label: "汽车出行",
          value: 100,
          children: [{ label: "新能源意向", value: 100123 }],
        },
      ],
      industry_tags: [
        { label: "美妆个护", children: ["护肤", "彩妆"] },
      ],
      activities: [
        { code: "act_01", activityName: "成人教育精选博主" },
      ],
    };

    const entries = formatFilterDictEntries(sampleData, {
      keys: [
        "content_theme",
        "audience20",
        "note_scenes",
        "industry_crowd",
        "industry_tags",
        "activities",
      ],
      limit: 50,
    });

    const byKey = Object.fromEntries(entries.map((e) => [e.dict_key, e]));
    // content_theme only L1
    assert.deepEqual(
      byKey.content_theme.items.map((i) => i.value),
      ["测评类"],
    );
    // audience20 compound L2
    assert.deepEqual(
      byKey.audience20.items.map((i) => i.value),
      ["自在户外", "自在户外 自在户外-挑战极限者"],
    );
    // note_scenes full space path
    assert.ok(byKey.note_scenes.items.some((i) => i.value === "汽车 购车 选车攻略"));
    // industry_crowd deepest leaf digit ID only
    assert.deepEqual(
      byKey.industry_crowd.items.map((i) => i.value),
      ["100123"],
    );
    // industry_tags pairs
    assert.ok(
      byKey.industry_tags.items.some(
        (i) => i.industry_first === "美妆个护" && i.industry_second === "护肤",
      ),
    );
    // activities code
    assert.deepEqual(byKey.activities.items, [
      { value: "act_01", label: "成人教育精选博主" },
    ]);

    // search filter
    const searched = formatFilterDictEntries(sampleData, {
      keys: ["industry_crowd"],
      search: "新能源",
      limit: 10,
    });
    assert.equal(searched.length, 1);
    assert.equal(searched[0].items[0].value, "100123");
  });
});

describe("blogger-search & blogger-filters CLI smoke", () => {
  it("--version works alone and is still detected after boolean flags", () => {
    for (const [cli, flag] of [
      [searchCli, "--high-quality"],
      [filtersCli, "--raw"],
    ]) {
      const alone = runCli(cli, ["--version"]);
      assert.equal(alone.code, 0);
      assert.equal(alone.stdout.trim(), pkg.version);

      const mixed = runCli(cli, [flag, "--version"]);
      assert.equal(mixed.code, 2);
      assert.match(JSON.parse(mixed.stdout).message, /--version 只能单独使用/);
    }
  });

  it("blogger-search dry-run succeeds with flat flags and nested json-args", () => {
    const r1 = runCli(searchCli, [
      "--dry-run",
      "--content-tag",
      "美妆,面部保养",
      "--fans-count",
      "10000:50000",
      "--pic-price",
      ":10000",
      "--reply-48h",
      "80:",
      "--high-quality",
      "--exclude-low-active",
      "--column",
      "mEngagementNum",
      "--limit",
      "10",
    ]);
    assert.equal(r1.code, 0, r1.stderr || r1.stdout);
    assert.equal(r1.json.status, "dry_run");
    assert.equal(r1.json.error_code, "DRY_RUN_OK");
    assert.equal(r1.json.request.command, "blogger-search");
    assert.deepEqual(r1.json.request.blogger.content_tag, ["美妆", "面部保养"]);
    assert.deepEqual(r1.json.request.fans.count, { min: 10000, max: 50000 });
    assert.deepEqual(r1.json.request.coop.reply_48h_ratio, { min: 80 });
    assert.equal(r1.json.request.flags.high_quality, true);

    const r2 = runCli(searchCli, [
      "--json-args",
      JSON.stringify({
        keyword: "咖啡",
        search_type: 0,
        limit: 10,
        coop: { pic_price: { min: 500, max: 5000 } },
        dry_run: true,
      }),
    ]);
    assert.equal(r2.code, 0, r2.stderr || r2.stdout);
    assert.equal(r2.json.error_code, "DRY_RUN_OK");
    assert.equal(r2.json.request.search_type, 0);
  });

  it("blogger-filters dry-run succeeds and rejects invalid key", () => {
    const ok = runCli(filtersCli, [
      "--dry-run",
      "--key",
      "content_tags,activities",
      "--search",
      "美妆",
      "--limit",
      "20",
    ]);
    assert.equal(ok.code, 0, ok.stderr || ok.stdout);
    assert.equal(ok.json.status, "dry_run");
    assert.equal(ok.json.request.command, "blogger-filters");
    assert.deepEqual(ok.json.request.keys, ["content_tags", "activities"]);

    const bad = runCli(filtersCli, ["--dry-run", "--key", "not_a_key"]);
    assert.equal(bad.code, 2);
    assert.equal(bad.json.error_code, "INVALID_ARGS");
  });

  it("documented verified crawler examples all pass --dry-run", () => {
    const cases = [
      ["--keyword", "咖啡", "--limit", "10"],
      ["--keyword", "小鹿", "--search-type", "0", "--limit", "10"],
      [
        "--content-tag",
        "美妆,面部保养,面部清洁",
        "--fans-count",
        "10000:50000",
        "--column",
        "mEngagementNum",
        "--limit",
        "10",
      ],
      [
        "--live-count",
        "1:10",
        "--avg-viewer",
        "1000:",
        "--avg-gmv",
        "5000:",
        "--note-and-live",
        "--column",
        "avgAgmv90d",
        "--limit",
        "10",
      ],
      [
        "--audience20",
        "自在户外",
        "--audience20",
        "自由畅行 自由畅行-都市漫游家",
        "--note-scene",
        "汽车 理性决策",
        "--note-scene",
        "汽车 理性决策 选车攻略 政策",
        "--consumer-behavior",
        "内容行为预估 汽车",
        "--industry-crowd",
        "16864882",
        "--fans-count",
        "5000:200000",
        "--limit",
        "10",
      ],
      [
        "--content-tag",
        "美食",
        "--location",
        "北京,东城区",
        "--fans-location",
        "北京,福建",
        "--fans-count",
        "10000:",
        "--limit",
        "10",
      ],
      [
        "--coop-imp",
        "10000:",
        "--coop-read",
        "3000:",
        "--coop-inter",
        "200:",
        "--cpuv",
        "500:",
        "--estimate-cpuv",
        ":50",
        "--pic-cpm",
        ":300",
        "--video-cpm",
        ":400",
        "--pic-engage-cost",
        ":20",
        "--video-engage-cost",
        ":30",
        "--column",
        "accumCoopImpMedinNum30d",
        "--limit",
        "10",
      ],
    ];
    for (const args of cases) {
      const r = runCli(searchCli, ["--dry-run", ...args]);
      assert.equal(r.code, 0, `${args.join(" ")} -> ${r.stderr || r.stdout}`);
      assert.equal(r.json.status, "dry_run");
      assert.equal(r.json.error_code, "DRY_RUN_OK");
    }
    const treeRes = runCli(searchCli, ["--dry-run", ...cases[4]]);
    assert.deepEqual(treeRes.json.request.blogger.audience20, [
      "自在户外",
      "自由畅行 自由畅行-都市漫游家",
    ]);
    assert.deepEqual(treeRes.json.request.blogger.note_scene, [
      "汽车 理性决策",
      "汽车 理性决策 选车攻略 政策",
    ]);
    assert.deepEqual(treeRes.json.request.blogger.consumer_behavior, [
      "内容行为预估 汽车",
    ]);
    assert.deepEqual(treeRes.json.request.blogger.industry_crowd, ["16864882"]);
  });

  it("missing TOKEN yields AUTH_REQUIRED exit 3 on both new CLIs", () => {
    const r1 = runCli(searchCli, ["--keyword", "咖啡", "--limit", "10"], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r1.code, 3);
    assert.equal(r1.json.error_code, "AUTH_REQUIRED");

    const r2 = runCli(filtersCli, ["--key", "activities"], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r2.code, 3);
    assert.equal(r2.json.error_code, "AUTH_REQUIRED");
  });
});
