const { describe, it, before, after } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.join(__dirname, "..");
const CLIS = [
  ["content-square", ["--type", "2", "--industry", "美妆个护"]],
  ["blogger-search", ["--keyword", "咖啡"]],
  ["blogger-filters", ["--key", "content_tags"]],
];

let dir;
let preload;

before(() => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), "pgy-log-"));
  preload = path.join(dir, "fake.js");
  fs.writeFileSync(
    preload,
    `const https=require("https");const {EventEmitter}=require("events");
https.request=(o,cb)=>{const req=new EventEmitter();req.write=()=>{};req.destroy=()=>{};
req.end=()=>setImmediate(()=>{const res=new EventEmitter();res.statusCode=200;res.setEncoding=()=>{};cb(res);
let body;
if(o.method==="POST")body={errcode:0,id:"123e4567-e89b-42d3-a456-426614174000"};
else if(o.path.includes("/filters"))body={errcode:0,data:{}};
else body={errcode:0,data:[],cost:1};
res.emit("data",JSON.stringify(body));res.emit("end");});return req;};`,
  );
});

after(() => {
  fs.rmSync(dir, { recursive: true, force: true });
});

function run(name, args, enableLog) {
  const tmp = fs.mkdtempSync(path.join(dir, "t-"));
  const cli = path.join(root, "scripts", "pugongying", `${name}-cli.js`);
  const r = spawnSync(process.execPath, ["-r", preload, cli, ...args], {
    cwd: root,
    encoding: "utf8",
    env: {
      ...process.env,
      GUAIKEI_API_TOKEN: "a".repeat(32),
      GUAIKEI_ENABLE_LOG: enableLog ? "1" : "",
      TEMP: tmp,
      TMP: tmp,
      TMPDIR: tmp,
    },
  });
  const logs = path.join(tmp, "pugongying-guaikei", "logs");
  const files = fs.existsSync(logs)
    ? fs.readdirSync(logs).flatMap((d) =>
        fs.readdirSync(path.join(logs, d)).map((f) => path.join(logs, d, f)),
      )
    : [];
  return { code: r.status, json: JSON.parse(r.stdout), files };
}

describe("empty result logging", () => {
  for (const [name, args] of CLIS) {
    it(`${name}: --save and GUAIKEI_ENABLE_LOG persist the empty envelope`, () => {
      for (const r of [run(name, [...args, "--save"], false), run(name, args, true)]) {
        assert.equal(r.code, 0);
        assert.equal(r.json.status, "empty");
        assert.equal(r.files.length, 1);
        assert.deepEqual(JSON.parse(fs.readFileSync(r.files[0], "utf8")), r.json);
      }
      assert.equal(run(name, args, false).files.length, 0);
    });
  }
});
