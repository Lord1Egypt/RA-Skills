#!/usr/bin/env python3
"""Detect, list, recommend, benchmark and select local LLMs. Standard library only."""
import argparse, glob, json, os, platform, shutil, statistics, subprocess, sys, time
import urllib.error, urllib.parse, urllib.request
from pathlib import Path

GB = 1024 ** 3
BACKENDS = {"ollama": ("OLLAMA_HOST", 11434, "ollama"),
            "lmstudio": ("LMSTUDIO_HOST", 1234, "lms"),
            "llamacpp": ("LLAMACPP_HOST", 8080, "llama-server")}
# Never send local traffic through an HTTP proxy.
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
VERBOSE = bool(os.environ.get("LOCAL_LLM_VERBOSE"))

def base_url(name):
    var, port, _ = BACKENDS[name]
    raw = os.environ.get(var, "").strip() or "127.0.0.1"
    u = urllib.parse.urlsplit(raw if "://" in raw else "http://" + raw)
    host = u.hostname or "127.0.0.1"
    if host in ("0.0.0.0", "::"):
        host = "127.0.0.1"
    if ":" in host:
        host = f"[{host}]"
    p = u.port or ({"http": 80, "https": 443}[u.scheme] if "://" in raw else port)
    return f"{u.scheme}://{host}:{p}"

def is_loopback(url):
    return urllib.parse.urlsplit(url).hostname in ("127.0.0.1", "localhost", "::1")

def open_url(url, body=None, timeout=3):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    if VERBOSE:
        print("request:", url, file=sys.stderr)
    return OPENER.open(req, timeout=timeout)

def http(url, body=None, timeout=3):
    with open_url(url, body, timeout) as r:
        return json.load(r)

def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""

def hardware():
    gpus, ram, system = [], None, platform.system()
    for line in run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]).splitlines():
        name, mib = line.rsplit(",", 1)
        if mib.strip().isdigit():
            gpus.append({"name": name.strip(), "vram_gb": round(int(mib) / 1024, 1)})
    if system == "Linux":
        for f in sorted(glob.glob("/sys/class/drm/card[0-9]*/device/mem_info_vram_total")):
            gb = int(Path(f).read_text()) / GB
            if gb >= 2:  # skip small integrated-GPU carve-outs
                gpus.append({"name": "AMD GPU " + Path(f).parts[4], "vram_gb": round(gb, 1)})
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal"):
                ram = round(int(line.split()[1]) / 1024 ** 2, 1)
    elif system == "Darwin":
        size = run(["sysctl", "-n", "hw.memsize"])
        if size:
            ram = round(int(size) / GB, 1)
            if platform.machine() == "arm64":  # unified memory; GPU gets only part of it
                gpus.append({"name": "Apple unified memory (estimate)", "vram_gb": round(ram * 0.7, 1)})
    elif system == "Windows":
        size = run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        if size.isdigit():
            ram = round(int(size) / GB, 1)
    return {"os": system, "ram_gb": ram, "gpus": gpus}

def models(backend):
    url, out = base_url(backend), []
    if backend == "ollama":
        for m in http(url + "/api/tags")["models"]:
            d = m.get("details") or {}
            cloud = bool(m.get("remote_host") or m["name"].endswith("cloud"))
            out.append({"name": m["name"], "size_gb": None if cloud else round(m["size"] / GB, 2),
                        "params": d.get("parameter_size"), "quant": d.get("quantization_level"),
                        "cloud": cloud, "embedding": "embed" in m["name"].lower()})
    else:
        for m in http(url + "/v1/models")["data"]:
            size = (m.get("meta") or {}).get("size")
            out.append({"name": m["id"], "size_gb": round(size / GB, 2) if size else None,
                        "params": None, "quant": None, "cloud": False,
                        "embedding": "embed" in m["id"].lower()})
    return out

def detect(only="auto"):
    found = {}
    for name in (BACKENDS if only == "auto" else [only]):
        info = {"url": base_url(name), "binary": shutil.which(BACKENDS[name][2]), "running": False}
        try:
            info["models"] = models(name)
            info["running"] = True
        except (OSError, ValueError, KeyError, TypeError) as e:
            info["error"] = str(e)
        found[name] = info
    return found

def pick_backend(name):
    if name != "auto":
        return name
    for n, i in detect().items():
        if i["running"]:
            return n
    sys.exit("No running backend found. Start one (see references/backends.md), then retry.")

def fit(size_gb, hw):
    """Rough estimate: weights + 20% for KV cache and buffers + 1 GB."""
    if size_gb is None:
        return "unknown", None
    need = round(size_gb * 1.2 + 1, 1)
    vram = [g["vram_gb"] for g in hw["gpus"]]
    if vram and need <= max(vram):
        return "one-gpu", need
    if len(vram) > 1 and need <= sum(vram) - len(vram):
        return "multi-gpu", need
    if need <= sum(vram) + (hw["ram_gb"] or 0) * 0.7:
        return "cpu-offload", need
    return "too-big", need

def bench_once(backend, model, prompt, n, timeout):
    url, start = base_url(backend), time.monotonic()
    if backend == "ollama":
        r = http(url + "/api/generate", {"model": model, "prompt": prompt, "stream": False,
                 "options": {"num_predict": n, "temperature": 0, "seed": 1}}, timeout)
        res = {"tokens": r["eval_count"], "gen_tok_s": r["eval_count"] / r["eval_duration"] * 1e9,
               "load_s": r.get("load_duration", 0) / 1e9}
        if r.get("prompt_eval_duration"):
            res["prompt_tok_s"] = r["prompt_eval_count"] / r["prompt_eval_duration"] * 1e9
    else:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": n,
                "temperature": 0, "stream": True, "stream_options": {"include_usage": True}}
        first = last = None
        chunks, usage, timings = 0, {}, {}
        with open_url(url + "/v1/chat/completions", body, timeout) as r:
            for raw in r:
                line = raw.decode().strip()
                if not line.startswith("data:") or line.endswith("[DONE]"):
                    continue
                d = json.loads(line[5:])
                usage, timings = d.get("usage") or usage, d.get("timings") or timings
                delta = (d.get("choices") or [{}])[0].get("delta") or {}
                if delta.get("content") or delta.get("reasoning_content"):
                    last = time.monotonic()
                    first = first or last
                    chunks += 1
        tokens = usage.get("completion_tokens") or chunks
        speed = timings.get("predicted_per_second")
        if not speed and first and last > first and tokens > 1:
            speed = (tokens - 1) / (last - first)
        if not speed:
            raise ValueError("too few tokens to measure speed")
        res = {"tokens": tokens, "gen_tok_s": speed}
        if first:
            res["first_token_s"] = first - start
        if timings.get("prompt_per_second"):
            res["prompt_tok_s"] = timings["prompt_per_second"]
    res["total_s"] = time.monotonic() - start
    return res

def bench(backend, model, runs, n, timeout, prompt):
    cold = bench_once(backend, model, prompt, n, timeout)  # warm-up, reported separately
    results = [bench_once(backend, model, prompt, n, timeout) for _ in range(runs)]
    out = {"backend": backend, "model": model, "runs": runs, "cold_total_s": round(cold["total_s"], 2)}
    if "load_s" in cold:
        out["cold_load_s"] = round(cold["load_s"], 2)
    for k in ("gen_tok_s", "prompt_tok_s", "first_token_s", "total_s", "tokens"):
        vals = [r[k] for r in results if k in r]
        if vals:
            out[k] = round(statistics.median(vals), 2)
    if backend == "ollama":
        for m in http(base_url(backend) + "/api/ps").get("models", []):
            if m.get("name") == model and m.get("size"):
                out["gpu_percent"] = round(100 * m.get("size_vram", 0) / m["size"])
    return out

def config_path():
    return Path(os.environ.get("LOCAL_LLM_CONFIG_FILE") or "~/.config/local-llm-config/llm.yaml").expanduser()

def select(backend, model, ctx):
    names = [m["name"] for m in models(backend)]
    if model not in names:
        sys.exit(f"Model '{model}' not found on {backend}. Available: {', '.join(names) or 'none'}")
    url, path = base_url(backend), config_path()
    values = {"backend": backend, "model": model, "base_url": url,
              "openai_base_url": url + "/v1", "context_length": ctx}
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".bak"))
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text("".join(f"{k}: {json.dumps(v)}\n" for k, v in values.items() if v is not None))
    tmp.replace(path)
    return {"written": str(path), **values}

def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--backend", choices=["auto", *BACKENDS], default="auto")
    common.add_argument("--json", action="store_true")
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("detect", "list", "recommend", "show"):
        sub.add_parser(c, parents=[common])
    s = sub.add_parser("select", parents=[common]); s.add_argument("--model", required=True)
    s.add_argument("--context-length", type=int)
    b = sub.add_parser("bench", parents=[common]); b.add_argument("--model", required=True)
    b.add_argument("--runs", type=int, default=3); b.add_argument("--tokens", type=int, default=128)
    b.add_argument("--timeout", type=int, default=300)
    b.add_argument("--prompt", default="Explain how a hash table works in about 150 words.")
    a = ap.parse_args()

    if a.cmd == "show":
        p = config_path()
        if not p.exists():
            sys.exit(f"No config yet at {p}. Run 'select' first.")
        out = {"path": str(p), "content": p.read_text()}
    elif a.cmd == "detect":
        out = {"hardware": hardware(), "backends": detect(a.backend)}
        for i in out["backends"].values():
            i["model_count"] = len(i.pop("models", []))
            i["local_only"] = is_loopback(i["url"])
    else:
        backend = pick_backend(a.backend)
        if not is_loopback(base_url(backend)):
            print(f"warning: {base_url(backend)} is not this machine; prompts will leave it.", file=sys.stderr)
        if a.cmd == "list":
            out = {"backend": backend, "models": models(backend)}
        elif a.cmd == "recommend":
            hw = hardware()
            order = ["one-gpu", "multi-gpu", "cpu-offload", "unknown", "too-big"]
            rows = []
            for m in models(backend):
                if m["cloud"] or m["embedding"]:
                    continue
                f, need = fit(m["size_gb"], hw)
                rows.append({"name": m["name"], "fit": f, "est_need_gb": need})
            rows.sort(key=lambda r: (order.index(r["fit"]), -(r["est_need_gb"] or 0)))
            out = {"backend": backend, "hardware": hw, "models": rows,
                   "note": "Estimates from file size, not quality. Confirm with 'bench'."}
        elif a.cmd == "select":
            out = select(backend, a.model, a.context_length)
        else:
            if a.runs < 1:
                ap.error("--runs must be at least 1")
            out = bench(backend, a.model, a.runs, a.tokens, a.timeout, a.prompt)
            cache = Path(os.environ.get("LOCAL_LLM_CACHE_DIR") or "~/.cache/local-llm-config").expanduser()
            cache.mkdir(parents=True, exist_ok=True)
            with open(cache / "bench.jsonl", "a") as f:
                f.write(json.dumps({"time": int(time.time()), **out}) + "\n")

    if a.json:
        print(json.dumps(out, indent=2))
    else:
        for k, v in out.items():
            if isinstance(v, list):
                print(f"{k}:")
                for row in v:
                    print("  " + "  ".join(f"{x}={y}" for x, y in row.items() if y not in (None, False)))
            elif isinstance(v, dict):
                print(f"{k}:")
                for x, y in v.items():
                    print(f"  {x}: {y}")
            else:
                print(f"{k}: {v}")

if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        sys.exit(f"Backend returned HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    except (OSError, ValueError, KeyError) as e:
        sys.exit(f"error: {type(e).__name__}: {e}")
