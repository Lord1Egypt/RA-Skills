#!/usr/bin/env python3
"""
PicoClaw session jsonl  ->  mindvault 'openclaw' 期望格式 转换层。

不修改 mindvault 任何源码；只把 PicoClaw 的扁平结构包装成 mindvault
extract_openclaw() 能解析的结构，输出到一个临时目录供其归档。

字段映射：
  {role,content,created_at,reasoning_content,tool_calls,tool_call_id}
  -> {type:"message", timestamp:created_at,
      message:{role, content:[{type:"text"/"thinking"/"toolCall"/"toolResult"}]}}

用法:
  python3 picoclaw_to_mindvault.py <sessions_dir> <out_dir>
"""
import glob, json, os, sys

def conv_content(msg):
    """把 PicoClaw 一条消息转成 mindvault content 数组。"""
    role = msg.get("role", "")
    parts = []
    text = msg.get("content", "")
    if isinstance(text, str) and text:
        parts.append({"type": "text", "text": text})
    elif isinstance(text, list):
        # 防御：万一是数组结构
        for c in text:
            if isinstance(c, dict):
                parts.append({"type": c.get("type", "text"), "text": c.get("text", "")})
            else:
                parts.append({"type": "text", "text": str(c)})

    # assistant 的思考 -> thinking 片段
    reasoning = msg.get("reasoning_content", "")
    if reasoning:
        parts.append({"type": "thinking", "text": reasoning})

    # assistant 的 tool_calls -> toolCall 片段（OpenAI function 风格 -> mindvault 字段）
    for tc in msg.get("tool_calls", []) or []:
        fn = tc.get("function", {}) if isinstance(tc, dict) else {}
        parts.append({
            "type": "toolCall",
            "callId": tc.get("id", ""),
            "toolName": fn.get("name", ""),
            # mindvault 取 arguments -> args；PicoClaw 里是 JSON 字符串，尽量还原成 dict
            "arguments": _parse_args(fn.get("arguments", "{}")),
        })

    # tool 角色 -> toolResult 消息（mindvault 用 role=toolResult 独立消息）
    if role == "tool":
        parts.append({
            "type": "toolResult",
            "toolName": msg.get("name", ""),
            "content": text,
        })
        # toolResult 角色转换（外层 role 也要改）
        role = "toolResult"

    return role, parts

def _parse_args(s):
    if isinstance(s, dict):
        return s
    try:
        return json.loads(s) if s else {}
    except Exception:
        return {"raw": s}

def main():
    if len(sys.argv) < 3:
        print("用法: python3 picoclaw_to_mindvault.py <sessions_dir> <out_dir>")
        sys.exit(1)
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(src, "*.jsonl")))
    total = 0
    for f in files:
        with open(f, encoding="utf-8") as fh, \
             open(os.path.join(out, os.path.basename(f)), "w", encoding="utf-8") as fo:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    m = json.loads(line)
                except Exception:
                    continue
                role, parts = conv_content(m)
                wrapped = {
                    "type": "message",
                    "timestamp": m.get("created_at", ""),
                    "message": {
                        "role": role,
                        "content": parts,
                    },
                }
                fo.write(json.dumps(wrapped, ensure_ascii=False) + "\n")
                total += 1
    print(f"转换完成: {len(files)} 个文件, {total} 条消息 -> {out}")

if __name__ == "__main__":
    main()
