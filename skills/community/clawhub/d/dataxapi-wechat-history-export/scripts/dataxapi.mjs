// 请求 DataXAPI 的公用部分，只用 Node 自带模块（20 以上），不下载也不启动别的程序。带脚本的几个技能各放一份，内容相同。
// The shared part that talks to DataXAPI: Node's own modules only (20+), nothing downloaded, no other program started.
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

const BASE = "https://api.dataxapi.com";

export const usd = (n) => `$${Number(Number(n).toFixed(6))}`;

// Key 依次找：环境变量、当前文件夹的 .env、以前用 DataXAPI 命令行登录时存下的那一把。不打印。
function findKey() {
  if (process.env.DATAXAPI_API_KEY?.trim()) return process.env.DATAXAPI_API_KEY.trim();
  const line = existsSync(".env") && readFileSync(".env", "utf8").match(/^\uFEFF?\s*(?:export\s+)?DATAXAPI_API_KEY[ \t]*=[ \t]*["']?([^\s"'#]+)/m);
  if (line) return line[1];
  try {
    return JSON.parse(readFileSync(process.env.DATAXAPI_CONFIG || join(homedir(), ".config", "dataxapi", "config.json"), "utf8")).api_key ?? "";
  } catch { return ""; }
}

/** source 是技能的名字（skill.xxx），随请求发出去。 */
export function connect(source) {
  const key = findKey();
  const prices = new Map();
  let spent = 0;

  // 不跟跳转，免得把 Key 带到别的域名；回答不完整、断线都当成没有回答。
  async function get(path, headers = {}) {
    try {
      const reply = await fetch(`${BASE}/v1/${path}`, { headers: { "User-Agent": source, "X-Source": source, ...headers }, redirect: "manual", signal: AbortSignal.timeout(180_000) });
      const got = await reply.json();
      return got?.code ? got : { code: "no_answer" };
    } catch { return { code: "no_answer" }; }
  }
  const signed = { Authorization: `Bearer ${key}` };

  /** 一次最多扣多少，读线上目录；不花钱，不用 Key。 */
  async function priceOf(cap) {
    if (!prices.has(cap)) {
      const got = await get(`catalog/capabilities/${cap}`);
      const most = Number(got.data?.capability?.pricing?.max_charge ?? NaN);
      if (Number.isNaN(most)) { console.error(`读不到 ${cap} 今天的价格，先停下，没有扣费。过一会儿再试。`); process.exit(1); }
      prices.set(cap, most);
    }
    return prices.get(cap);
  }

  /** 调一次收费接口。没等到回答的用同一个编号再问，不会扣两次；明确没扣费的换新编号再试。begin(编号) 在每次发出前叫一声。 */
  async function call(cap, params, { token = randomUUID(), begin } = {}) {
    const path = `${cap.replaceAll(".", "/")}?${new URLSearchParams(params)}`;
    const most = await priceOf(cap);
    for (let tries = 1; ; tries += 1) {
      begin?.(token);
      const got = await get(path, { ...signed, "Idempotency-Key": token, "X-Max-Price": String(most) });
      // 这个编号实际扣了多少，不花钱；查不到是 undefined。
      const charged = async () => (await get(`calls?${new URLSearchParams({ idempotency_key: token })}`, signed)).data?.charged;
      if (got.code === "ok") {
        spent += Number(got.meta?.replayed ? (await charged()) ?? most : got.meta?.billing?.amount ?? 0);
        return { ok: true, body: got };
      }
      const wait = got.retry_after_seconds ?? 4;
      const again = got.charged !== true && !["no", "after_fix"].includes(got.retry) && tries < (got.code === "rate_limited" ? 8 : got.retry === "once" ? 2 : 3) && wait <= 90;
      const free = got.charged === false && got.retry !== "same_key";
      if (again) {
        await new Promise((done) => setTimeout(done, wait * 1000));
        if (free) token = randomUUID();
        continue;
      }
      const cost = got.charged === true ? got.amount : free ? 0 : await charged();
      spent += Number(cost ?? 0);
      const fatal = /^(unauthorized|forbidden|insufficient_balance|account_suspended|key_\w+|max_price_exceeded)$/.test(got.code);
      const why = got.code === "no_answer" ? "没等到完整的回答" : `${got.message_zh ?? got.message ?? got.code}${got.top_up_url ? ` ${got.top_up_url}` : ""}`;
      const bill = cost == null ? "扣没扣费没查到，到控制台的调用记录里看" : Number(cost) ? `扣了 ${usd(cost)}` : "没扣费";
      return { ok: false, fatal, message: `${why}（${bill}）`, unsettled: cost == null ? token : undefined };
    }
  }

  return {
    priceOf, call,
    get spent() { return spent; },
    /** 报完价以后：没有 Key 就说清怎么开始并停下；只报价的也到此为止。 */
    ready(plan, example) {
      if (!key) {
        console.log(`
还没有接上 DataXAPI，先停在这里，没有扣费。
- 真实结果样例：https://github.com/data-x-api/zimeiti-skills/blob/main/examples/${example}
- 注册（免费试用最多 333 次，不用绑卡）：https://dataxapi.com/zh/signin/?ref=${source}
- 拿到 Key 后，自己在当前文件夹建一个 .env，写一行 DATAXAPI_API_KEY=你的Key，再重新运行这条命令。不要把 Key 发进对话。`);
        process.exit(plan ? 0 : 2);
      }
      if (plan) process.exit(0);
    },
  };
}

// One line of a CSV. A spreadsheet runs text that begins with = + - @ as a formula, also after a space or a tab: such text
// gets a ' in front and shows as text. Numbers, also numbers written as text, stay as they are.
const cell = (value) => {
  const text = String(value ?? "");
  const safe = typeof value === "string" && /^\s*[=+\-@＝＋－＠]/.test(text) && !/^[+-]?\d+(\.\d+)?$/.test(text) ? `'${text}` : text;
  return /[",\r\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
};
export const csvLine = (values) => values.map(cell).join(",");
