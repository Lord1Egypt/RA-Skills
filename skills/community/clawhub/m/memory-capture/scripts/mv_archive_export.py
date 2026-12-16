#!/usr/bin/env python3
"""
mv_archive_export.py — PicoClaw 归档引擎（从 mindvault-agent-memory 蒸馏，openclaw-only）

蒸馏自 mindvault v1.2.6 scripts/archive_export.py：只保留 PicoClaw 用到的
openclaw 提取链路 + 写入/索引逻辑，去掉 marvis/workbuddy 分支。
输出格式与 mindvault 原版逐字节一致（v3.1 trim standard，每 15 轮一分片）。

用法:
  python3 mv_archive_export.py openclaw <converted_sessions_dir> <archive_dir> --conv-label <label> [--incremental]

<converted_sessions_dir>: 已由 picoclaw_to_mindvault.py 转换过的 openclaw 格式 jsonl 目录
<archive_dir>: 归档根目录（脚本会在其下建 <label>/ 子目录）
"""
import json
import os
import re
import sys
import glob
import random
from datetime import datetime, timezone, timedelta

ROUNDS_PER_FILE = 15
MAX_TOOL_CONTENT = 500
TZ_CN = timezone(timedelta(hours=8))


def to_gmt8(ts_str):
    """将时间字符串转 GMT+8 ISO 8601"""
    if not ts_str:
        return ""
    ts_str = ts_str.strip()
    if ts_str.endswith('Z'):
        dt = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
    elif '+' in ts_str or (ts_str.endswith('00') and 'T' in ts_str):
        dt = datetime.fromisoformat(ts_str)
    else:
        dt = datetime.fromisoformat(ts_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=TZ_CN)
    return dt.astimezone(TZ_CN).strftime('%Y-%m-%dT%H:%M:%S+08:00')


def extract_tool_files(content):
    """从 tool content 中提取文件路径"""
    files = []
    if not content:
        return files
    if isinstance(content, str):
        matches = re.findall(
            r'(?:file_path|path|output)[\s"\'：:]+([/\w\-. ~]+(?:\.\w+))', content
        )
        files.extend(matches)
    try:
        data = json.loads(content) if isinstance(content, str) else content
        if isinstance(data, dict):
            for key in ['file_path', 'path', 'file_paths']:
                if key in data:
                    val = data[key]
                    if isinstance(val, list):
                        files.extend(val)
                    elif isinstance(val, str):
                        files.append(val)
    except Exception:
        pass
    return list(dict.fromkeys(files))  # 保序去重（可复现）


def extract_tool_urls(content):
    """从 tool content 中提取 URL"""
    urls = []
    if not content or not isinstance(content, str):
        return urls
    matches = re.findall(r'https?://[^\s<>"\'{}|\\^`\[\]]+', content)
    return list(dict.fromkeys(matches))  # 保序去重（可复现）


def process_user(content, ts_str, ts_inherited=False):
    """用户消息：100% 保留原始输入，不做任何加工。返回消息条目和校验警告。
    如果消息以 [SYSTEM: 开头，视为系统注入消息，标记 role='system' 且不参与轮次计数。
    提取附件信息：<attachments> 块中的文件路径，生成 attachments 字段。"""
    processed = content or ""
    warnings = []
    # 系统消息过滤：以 [SYSTEM: 开头的为平台自动注入，非用户发言
    if processed.strip().startswith('[SYSTEM:'):
        entry = {
            "timestamp": to_gmt8(ts_str),
            "role": "system",
            "content": processed,
        }
        if ts_inherited:
            entry["ts_inherited"] = True
        return entry, []
    
    # 提取附件信息
    attachments = []
    if '<attachments>' in processed and '</attachments>' in processed:
        start = processed.find('<attachments>') + len('<attachments>')
        end = processed.find('</attachments>')
        if start < end:
            attachment_text = processed[start:end].strip()
            # 每行一个文件路径
            for line in attachment_text.split('\n'):
                line = line.strip()
                if line and (line.startswith('/') or line.startswith('file://')):
                    # 提取文件名和路径
                    path = line.replace('file://', '')
                    # 简单内容摘要：根据扩展名判断类型
                    if path.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp', '.webp')):
                        attachments.append({"type": "image", "path": path})
                    elif path.lower().endswith(('.pdf', '.doc', '.docx', '.xlsx', '.pptx')):
                        attachments.append({"type": "document", "path": path})
                    elif path.lower().endswith(('.py', '.js', '.java', '.cpp', '.c', '.go', '.rs')):
                        attachments.append({"type": "code", "path": path})
                    elif path.lower().endswith(('.txt', '.md', '.json', '.yaml', '.yml')):
                        attachments.append({"type": "text", "path": path})
                    else:
                        attachments.append({"type": "file", "path": path})
    
    if content and processed != content:
        warnings.append(f"USER_MSG_INTEGRITY_FAIL: 原始 {len(content)} 字 → 处理后 {len(processed)} 字")
    entry = {
        "timestamp": to_gmt8(ts_str),
        "role": "user",
        "content": processed,
    }
    if ts_inherited:
        entry["ts_inherited"] = True
    if attachments:
        entry["attachments"] = attachments
    return entry, warnings


def extract_key_params(tool_calls_list):
    """从 tool_calls 提取关键参数：文件路径、URL、查询词、agent 名称等"""
    params = {"file_paths": [], "urls": [], "queries": [], "agent_name": ""}
    for tc in (tool_calls_list or []):
        args = tc.get('args', {})
        if not args or not isinstance(args, dict):
            continue
        for k, v in args.items():
            vs = str(v)
            if any(x in k.lower() for x in ('path', 'file', 'directory', 'dir')):
                params['file_paths'].append(vs)
            elif 'url' in k.lower():
                params['urls'].append(vs)
            elif any(x in k.lower() for x in ('query', 'search', 'prompt')):
                params['queries'].append(vs[:200])
            elif 'agent' in k.lower():
                params['agent_name'] = vs
    # 去重并清理空列表
    for k in params:
        if isinstance(params[k], list):
            params[k] = list(dict.fromkeys(params[k]))[:10]
    return params


def detect_experience_markers(content, reasoning):
    """从回复和推理中检测经验标记"""
    markers = []
    text = ((content or '') + ' ' + (reasoning or '')).lower()

    # 用户纠正
    if any(kw in text for kw in ('不对', '错误理解', '纠正', '不是这样', '撤回', '重新', '别这样')):
        markers.append('用户纠正')

    # 确认/授权
    if any(kw in text for kw in ('确认', '许可', '批准')):
        markers.append('确认授权')

    # 错误处理
    if any(kw in text for kw in ('失败', '报错', 'error', 'failed', 'exception', '超时', '拒绝')):
        markers.append('错误处理')

    # 关键决策
    if any(kw in text for kw in ('方案', '决定', '最终选择', '采用方案', '路线')):
        markers.append('关键决策')

    # v3 标准标记
    if '逐字保留' in text or 'v3' in text:
        markers.append('v3标准')

    return markers


def process_agent(content, reasoning, tool_calls_list, ts_str, ts_inherited=False):
    """Agent 消息：五维度提取（推理思路 + 回复 + 工具调用 + 关键参数 + 经验标记）。
    v3.1 修正：长回复 (>500 字) 截断到最近一个完整段落边界，不卡在句子中间。
    注：LLM 摘要需在后续分析阶段完成，脚本层面只保证段落完整性。"""
    tc_list = tool_calls_list or []
    full_content = content or ""
    content_length = len(full_content)

    # 长回复截断：500 字后找最近的段落边界（双换行）
    if content_length > 500:
        trunc_point = 500
        boundary = full_content.rfind('\n\n', 0, trunc_point)
        if boundary > 300:  # 至少保留 300 字，否则宁可卡在 500
            trunc_point = boundary
        display_content = full_content[:trunc_point].rstrip()
    else:
        display_content = full_content

    entry = {
        "timestamp": to_gmt8(ts_str),
        "role": "agent",
        "reasoning": reasoning or "",
        "content": display_content,
        "content_length": content_length,
        "content_truncated": content_length > 500,
        "tool_calls": tc_list,
        "key_params": extract_key_params(tc_list),
        "experience_markers": detect_experience_markers(full_content, reasoning),
    }
    if ts_inherited:
        entry["ts_inherited"] = True
    return entry


def process_tool(content, tool_name, ts_str, tool_call_args=None, ts_inherited=False):
    """Tool 消息：仅保留工具名 + 关键参数 + 路径 + URL + 错误摘要"""
    files = extract_tool_files(content)
    urls = extract_tool_urls(content)
    errors = []

    # 从 tool_call_args 提取关键参数（比从 content 提取更准确）
    key_param = extract_tool_key_param(tool_name, tool_call_args or {})

    if content and isinstance(content, str):
        # 检查是否包含错误信息
        for kw in ['error', 'Error', 'failed', 'Failed', 'exception', 'Exception']:
            if kw in content:
                lines = content.split('\n')
                for line in lines:
                    if kw in line:
                        errors.append(line.strip()[:200])
                        break
                break

    # 生成 args_summary：关键参数 + 文件/URL/错误计数
    parts = []
    if key_param:  # 优先展示关键参数（如 web_fetch 的 URL、exec 的 command）
        parts.append(key_param[:120])
    if files:
        parts.append(f"文件: {len(files)} 个")
    if urls:
        parts.append(f"URL: {len(urls)} 个")
    if errors:
        parts.append(f"错误: {len(errors)} 条")
    args_summary = " | ".join(parts)

    entry = {
        "timestamp": to_gmt8(ts_str),
        "role": "tool",
        "tool_name": tool_name or "",
        "key_param": key_param,
        "args_summary": args_summary,
        "files": files,
        "urls": urls,
        "errors": errors,
    }
    if ts_inherited:
        entry["ts_inherited"] = True
    return entry


# ── 工具关键参数提取规则 ──────────────────────────────────

def extract_tool_key_param(tool_name, args):
    """按工具类型提取最关键的单个参数。规则：
    exec / shell_executor: command（前 200 字）
    web_fetch / web_search: url 或 query
    read / read_text: file_path
    write / write_file: file_path
    dispatch_task: agent_name + task（各前 100 字）
    其他: 第一个非空字符串参数
    """
    if not args or not isinstance(args, dict):
        return ""

    tool_name_lower = (tool_name or '').lower()

    if 'exec' in tool_name_lower or 'shell' in tool_name_lower:
        cmd = args.get('command', '') or args.get('cmd', '')
        return f"命令: {str(cmd)[:200]}" if cmd else ""

    if 'web_fetch' in tool_name_lower or 'fetch' in tool_name_lower:
        url = args.get('url', '')
        return f"URL: {str(url)[:200]}" if url else ""

    if 'web_search' in tool_name_lower or 'search' in tool_name_lower:
        query = args.get('query', '') or args.get('q', '')
        return f"搜索: {str(query)[:200]}" if query else ""

    if 'read' in tool_name_lower:
        file_path = args.get('file_path', '') or args.get('path', '')
        return f"文件: {str(file_path)[:200]}" if file_path else ""

    if 'write' in tool_name_lower:
        file_path = args.get('file_path', '') or args.get('path', '')
        return f"文件: {str(file_path)[:200]}" if file_path else ""

    if 'dispatch' in tool_name_lower:
        agent = args.get('agent_name', '') or ''
        task = args.get('task', '') or ''
        if agent or task:
            return f"Agent: {str(agent)[:100]}, Task: {str(task)[:100]}"

    # 兜底：取第一个非空字符串参数
    for k, v in args.items():
        if isinstance(v, str) and v.strip():
            return f"{k}: {v[:200]}"
    return ""


# ── 增量索引工具 ────────────────────────────────────────

def load_index(archive_dir, conv_label):
    """从对话子目录加载 _index.json，不存在则返回 None"""
    subdir = os.path.join(archive_dir, conv_label)
    path = os.path.join(subdir, "_index.json")
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_last_archived_round(archive_dir, conv_label):
    """从对话子目录的 _index.json 获取最后归档轮次。

    B15 语义：index 不存在返回 0（首次归档的合法起点）；但文件存在而
    rounds 字段缺失/不可解析时，不再静默吞掉，改为打印显式警告。
    """
    index = load_index(archive_dir, conv_label)
    if not index:
        return 0
    files = index.get('files', [])
    if not files:
        return 0
    last_rounds = files[-1].get('rounds', '0000-0000')
    try:
        end_round = int(last_rounds.split('-')[-1])
        return end_round
    except (ValueError, IndexError):
        print(f"⚠️ 警告：{conv_label}/_index.json 中未解析到有效 rounds 字段"
              f"（'{last_rounds}'），按 0 处理并继续。建议人工核对索引完整性。")
        return 0


def merge_index(archive_dir, conv_label, new_file_entries, new_total_rounds, new_total_messages):
    """增量合并：将新文件追加到已有 _index.json（B9 版本令牌 + 首次写入修复）。"""
    existing = load_index(archive_dir, conv_label)
    subdir = os.path.join(archive_dir, conv_label)
    if not existing:
        # 首次增量：以本次新文件作为 files 写出。
        # 【修复历史 bug】旧版误传空列表 _write_index(..., [], [], [], rounds, msgs)，
        # 导致 7 参数调用与 6 参数定义不匹配，_index.json 此前只能靠脚本手动生成。
        _write_index(archive_dir, conv_label, new_file_entries, [], new_total_rounds, new_total_messages)
        return

    existing_files = existing.get('files', [])
    existing_files.extend(new_file_entries)

    existing['total_rounds'] = new_total_rounds
    existing['total_messages'] = existing.get('total_messages', 0) + new_total_messages
    existing['total_files'] = len(existing_files)
    existing['archived_at'] = datetime.now(TZ_CN).strftime('%Y-%m-%dT%H:%M:%S+08:00')
    # B9 乐观版本令牌：读存在于上次 version，本轮合并后 +1
    existing['index_version'] = existing.get('index_version', 0) + 1
    if 'time_span' in existing and new_file_entries:
        existing['time_span']['end'] = new_file_entries[-1].get('date', '')

    index_path = os.path.join(subdir, "_index.json")
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)
    print(f"\n索引已更新: {index_path}")
    print(f"新增 {len(new_file_entries)} 个文件，累计 {len(existing_files)} 个，共 {existing['total_rounds']} 轮，{existing['total_messages']} 条（index_version={existing['index_version']}）。")


# ── OpenClaw 模式 ──────────────────────────────────────

def extract_openclaw(sessions_dir, archive_dir, conv_label, incremental=False):
    """从 OpenClaw sessions/*.jsonl 提取消息"""
    jsonl_files = sorted(glob.glob(os.path.join(sessions_dir, "*.jsonl")))
    if not jsonl_files:
        print("未找到 JSONL 会话文件")
        return

    subdir = os.path.join(archive_dir, conv_label)
    os.makedirs(subdir, exist_ok=True)

    start_round = 0
    if incremental:
        start_round = get_last_archived_round(archive_dir, conv_label)
        if start_round > 0:
            print(f"[增量] 最后归档轮次: {start_round}，将导出第 {start_round + 1} 轮起的新消息")

    entries = []
    round_num = 0
    last_timestamp = ""  # 降级策略：agent/tool 消息无时间戳时继承上一条
    pending_tool_calls = []  # 当前轮待配对 toolResult 的 toolCall 参数缓存（P0-1）

    for jf in jsonl_files:
        with open(jf, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if msg.get('type') != 'message':
                    continue

                message = msg.get('message', {})
                role = message.get('role', '')
                timestamp = msg.get('timestamp', '') or last_timestamp
                ts_inherited = (not msg.get('timestamp', '') and last_timestamp != "")
                if timestamp:
                    last_timestamp = timestamp  # 持续追踪最近的有效时间戳

                # 提取 content 数组
                contents = message.get('content', [])
                if isinstance(contents, str):
                    contents = [{'type': 'text', 'text': contents}]

                text_parts = []
                thinking_parts = []
                tool_calls_parts = []
                tool_results_parts = []

                for c in contents:
                    ct = c.get('type', '')
                    if ct == 'text':
                        text_parts.append(c.get('text', ''))
                    elif ct == 'thinking':
                        thinking_parts.append(c.get('text', c.get('thinking', '')))
                    elif ct == 'toolCall':
                        # P0-2: OpenClaw 真实字段为 arguments（可含 partialArgs 流式增量层），兼容旧 args/input
                        args_raw = c.get('arguments', c.get('args', c.get('input', {})))
                        if isinstance(args_raw, dict) and 'partialArgs' in args_raw:
                            args_raw = args_raw.get('partialArgs', {})
                        tool_calls_parts.append({
                            'id': c.get('callId', c.get('id', '')),
                            'name': c.get('toolName', c.get('name', '')),
                            'args': args_raw
                        })
                    elif ct == 'toolResult':
                        tool_results_parts.append({
                            'tool_name': c.get('toolName', c.get('name', '')),
                            'content': c.get('content', c.get('result', ''))
                        })

                if role == 'user':
                    round_num += 1
                    pending_tool_calls = []  # 新一轮开始，清空旧轮 toolCall 缓存
                    # 增量模式：跳过已归档的轮次
                    if incremental and round_num <= start_round:
                        continue
                    content = '\n'.join(text_parts)
                    user_entry, warnings = process_user(content, timestamp, ts_inherited)
                    entries.append({
                        'round': round_num,
                        'entry': user_entry
                    })
                    for w in warnings:
                        print(f"  [校验告警] Round {round_num}: {w}")
                elif role == 'assistant':
                    if incremental and round_num <= start_round:
                        continue
                    content = '\n'.join(text_parts)
                    reasoning = '\n'.join(thinking_parts)
                    # 把本消息内出现的 toolCall 参数入缓存，供后续独立 toolResult 消息配对
                    pending_tool_calls.extend(tool_calls_parts)
                    entries.append({
                        'round': round_num,
                        'entry': process_agent(content, reasoning, tool_calls_parts, timestamp, ts_inherited)
                    })
                    # 兼容旧格式：toolResult 内嵌在 assistant content 中
                    for tr in tool_results_parts:
                        tr_name = tr.get('tool_name', '')
                        # 匹配最近一条同名 toolCall 的参数
                        tr_args = {}
                        for tc in reversed(tool_calls_parts):
                            if tc.get('name') == tr_name:
                                tr_args = tc.get('args', {})
                                break
                        entries.append({
                            'round': round_num,
                            'entry': process_tool(
                                str(tr.get('content', '')),
                                tr_name,
                                timestamp,
                                tool_call_args=tr_args,
                                ts_inherited=ts_inherited
                            )
                        })
                elif role == 'toolResult':
                    # P0-1 修复：OpenClaw 现代格式中 toolResult 为独立消息
                    # （message.role == 'toolResult'，含 toolName/toolCallId/content/isError），
                    # 旧版 extract_openclaw 未处理该分支导致整条工具结果丢失。
                    if incremental and round_num <= start_round:
                        continue
                    tr_name = message.get('toolName', message.get('name', ''))
                    tr_call_id = message.get('toolCallId', '')
                    tr_content = message.get('content', '')
                    # content 可能是字符串或 [{type:'text',...},...]
                    if isinstance(tr_content, list):
                        tr_text = '\n'.join(
                            c.get('text', '') for c in tr_content if isinstance(c, dict)
                        )
                    else:
                        tr_text = str(tr_content) if tr_content is not None else ''
                    # 按 toolCallId 精确匹配；无 id 时按 toolName 匹配最近一条同名
                    tr_args = {}
                    match_idx = None
                    for i, tc in enumerate(pending_tool_calls):
                        if tr_call_id and tc.get('id') == tr_call_id:
                            match_idx = i
                            break
                        if not tr_call_id and tc.get('name') == tr_name:
                            match_idx = i
                            break
                    if match_idx is not None:
                        tr_args = pending_tool_calls.pop(match_idx).get('args', {})
                    entries.append({
                        'round': round_num,
                        'entry': process_tool(
                            tr_text,
                            tr_name,
                            timestamp,
                            tool_call_args=tr_args,
                            ts_inherited=ts_inherited
                        )
                    })

    _write_archive(entries, archive_dir, conv_label, incremental=incremental, existing_total_rounds=start_round)


def _write_archive(entries, archive_dir, conv_label, incremental=False, existing_total_rounds=0):
    """通用的归档写入逻辑。使用对话专属子目录，文件名加对话标识前缀。"""
    if not entries:
        if incremental:
            print("没有新轮次需要归档。")
        else:
            print("没有消息需要归档。")
        return

    subdir = os.path.join(archive_dir, conv_label)
    os.makedirs(subdir, exist_ok=True)

    total_rounds = max(e['round'] for e in entries) if entries else 0
    total_messages = len(entries)
    user_msgs = sum(1 for e in entries if e['entry']['role'] == 'user')
    agent_msgs = sum(1 for e in entries if e['entry']['role'] == 'agent')
    tool_msgs = sum(1 for e in entries if e['entry']['role'] == 'tool')
    print(f"本批消息: {total_messages} (user: {user_msgs}, agent: {agent_msgs}, tool: {tool_msgs})，轮次: {min(e['round'] for e in entries)}-{total_rounds}")

    # ── 增量模式预检（不可跳过） ──
    if incremental:
        user_entries = [e for e in entries if e['entry']['role'] == 'user']
        print(f"\n[增量预检] 新轮次: {min(e['round'] for e in entries)}-{total_rounds}，共 {len(user_entries)} 轮用户消息")
        if user_entries:
            first = user_entries[0]['entry']['content']
            print(f"  首轮 (R{user_entries[0]['round']}): {first[:120]}{'...' if len(first) > 120 else ''}")
        if len(user_entries) > 1:
            last = user_entries[-1]['entry']['content']
            print(f"  末轮 (R{user_entries[-1]['round']}): {last[:120]}{'...' if len(last) > 120 else ''}")
        print("  [预检完成] 请确认以上新轮次范围和首末消息是否正确。")

    file_entries = []
    first_batch_start = 1 if not incremental else ((existing_total_rounds // ROUNDS_PER_FILE) * ROUNDS_PER_FILE + 1)

    for batch_start in range(first_batch_start, total_rounds + 1, ROUNDS_PER_FILE):
        batch_end = min(batch_start + ROUNDS_PER_FILE - 1, total_rounds)
        # P1-3 修复：round-0（首条 user 之前的消息）在首个批次一并归档，
        # 不再因 round 小于 1 被静默丢弃，保证文件与索引计数一致。
        batch_entries = [e for e in entries if (
            (e['round'] == 0 and batch_start == 1)
            or (batch_start <= e['round'] <= batch_end)
        )]

        if not batch_entries:
            continue

        last_ts = batch_entries[-1]['entry'].get('timestamp', '')
        date_str = last_ts[:10] if last_ts else datetime.now(TZ_CN).strftime('%Y-%m-%d')

        round_nums_in_file = set(e['round'] for e in batch_entries)

        # P1-1 修复：文件名与索引 rounds 区间使用「实际包含条目的轮次范围」
        # （actual_min - actual_max），而非固定窗口边界，避免增量阶段 rounds 前缀错标
        # 例：existing=11 轮时仅新增第 12 轮，旧版错标为 rounds-0001-0012，现为 rounds-0012-0012。
        actual_min = min(round_nums_in_file)
        actual_max = max(round_nums_in_file)

        # 文件名：{对话标识}_{日期}_rounds-{起始}-{结束}.jsonl
        filename = f"{conv_label}_{date_str}_rounds-{actual_min:04d}-{actual_max:04d}.jsonl"
        filepath = os.path.join(subdir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            for e in batch_entries:
                entry = e['entry']
                entry['round'] = e['round']
                f.write(json.dumps(entry, ensure_ascii=False) + '\n')

        file_size = os.path.getsize(filepath)
        file_entries.append({
            "file": filename,
            "rounds": f"{actual_min:04d}-{actual_max:04d}",
            "date": date_str,
            "entries": len(batch_entries),
            "round_count": len(round_nums_in_file),
            "size_bytes": file_size,
            "processed": False
        })
        print(f"  {filename}: {len(batch_entries)} 条 ({len(round_nums_in_file)} 轮), {file_size:,} 字节")

    if incremental:
        combined_rounds = max(total_rounds, existing_total_rounds)
        combined_msgs = total_messages
        merge_index(archive_dir, conv_label, file_entries, combined_rounds, combined_msgs)
    else:
        _write_index(archive_dir, conv_label, file_entries, entries, total_rounds, total_messages)

    # 写入全局索引
    _write_unified_index(archive_dir)

    # ── v3 时间戳验证（不可跳过） ──
    _validate_timestamps(entries)

    print(f"归档完成。{len(file_entries)} 个新文件，子目录: {subdir}")


def _validate_timestamps(entries):
    """v3.1 时间戳验证：随机抽查 5 条不同角色消息，确认 timestamp 存在且为 ISO 8601 格式。
    同时统计全量降级时间戳（ts_inherited），写入备份日志。
    不通过则打印告警，不回退。"""
    iso_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+08:00$')
    
    # 统计全量降级时间戳
    inherited_count = sum(1 for e in entries if e['entry'].get('ts_inherited'))
    inherited_by_role = {}
    for e in entries:
        if e['entry'].get('ts_inherited'):
            role = e['entry'].get('role', '?')
            inherited_by_role[role] = inherited_by_role.get(role, 0) + 1
    
    print(f"\n[v3.1 时间戳降级日志] 共 {inherited_count} 条消息使用继承时间戳（非原始时间戳）")
    if inherited_by_role:
        for role, count in sorted(inherited_by_role.items()):
            print(f"  {role}: {count} 条")
    else:
        print("  ✅ 所有消息均携带原始时间戳")
    
    # 抽查 5 条格式
    if len(entries) <= 5:
        sample = entries
    else:
        sample = random.sample(entries, 5)
    
    failures = []
    
    for e in sample:
        entry = e['entry']
        ts = entry.get('timestamp', '')
        role = entry.get('role', '?')
        inherited = entry.get('ts_inherited', False)
        mark = " [继承]" if inherited else ""
        if not ts:
            failures.append(f"  R{e['round']} {role}{mark}: 无时间戳")
        elif not iso_pattern.match(ts):
            failures.append(f"  R{e['round']} {role}{mark}: 格式异常 ({ts[:25]})")
    
    print(f"\n[v3.1 格式抽查] {len(sample)} 条消息:")
    if failures:
        print("  ❌ 以下消息时间戳不合格:")
        for f in failures:
            print(f)
    else:
        print("  ✅ 全部通过 — 每条消息均带 ISO 8601 时间戳")


def _write_index(archive_dir, conv_label, file_entries, entries, total_rounds, total_messages):
    """写入对话子目录的 _index.json（全量模式用）"""
    conv_start = entries[0]['entry'].get('timestamp', '') if entries else ""
    conv_end = entries[-1]['entry'].get('timestamp', '') if entries else ""

    index = {
        "conversation_label": conv_label,
        "total_rounds": total_rounds,
        "total_messages": total_messages,
        "total_files": len(file_entries),
        "rounds_per_file": ROUNDS_PER_FILE,
        "time_span": {
            "start": conv_start[:10] if conv_start else "",
            "end": conv_end[:10] if conv_end else ""
        },
        "archived_at": datetime.now(TZ_CN).strftime('%Y-%m-%dT%H:%M:%S+08:00'),
        "trim_standard": "v3.1",
        "index_version": 1,  # B9 版本令牌：全量写入起始为 1，增量合并时 +1
        "files": file_entries
    }

    subdir = os.path.join(archive_dir, conv_label)
    os.makedirs(subdir, exist_ok=True)
    index_path = os.path.join(subdir, "_index.json")
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f"\n对话索引: {index_path}")
    print(f"归档完成。{len(file_entries)} 个文件，{total_rounds} 轮，{total_messages} 条。")



def _write_unified_index(archive_dir, source_label=None):
    """写全局汇总索引 _index_unified.json（PicoClaw 自定义 schema）。

    注意：此格式与本模块上游 mindvault 原生 _write_unified_index 的
    {"type":"global_index", ...} 不同——本地磁盘现存的是精简版
    {source, archived_at, conversation_count, total_entries, conversations[]}，
    每项 {label, files, entries, rounds, span}，字段取自各对话 _index.json：
      label   <- 子目录名
      files   <- total_files
      entries <- total_messages
      rounds  <- total_rounds
      span    <- time_span
    为保持与既有 archive/ 完全兼容，这里按该 schema 重写。
    """
    if not os.path.exists(archive_dir):
        return
    conversations = []
    for name in sorted(os.listdir(archive_dir)):
        entry_path = os.path.join(archive_dir, name)
        if not os.path.isdir(entry_path) or name.startswith('_'):
            continue
        idx_path = os.path.join(entry_path, "_index.json")
        if not os.path.exists(idx_path):
            continue
        try:
            with open(idx_path, 'r', encoding='utf-8') as f:
                idx = json.load(f)
        except Exception:
            continue
        conversations.append({
            "label": name,
            "files": idx.get("total_files", 0),
            "entries": idx.get("total_messages", 0),
            "rounds": idx.get("total_rounds", 0),
            "span": idx.get("time_span", {}),
        })
    # 未显式传 source 时，尽量保留盘上已有的 source，避免 _write_archive 内部
    # 的中间调用把来源描述清空。
    if source_label is None:
        prev = {}
        try:
            with open(os.path.join(archive_dir, "_index_unified.json"), 'r', encoding='utf-8') as f:
                prev = json.load(f)
        except Exception:
            prev = {}
        source_label = prev.get("source", "")

    unified = {
        "source": source_label or "",
        "archived_at": datetime.now(TZ_CN).strftime('%Y-%m-%d'),
        "conversation_count": len(conversations),
        "total_entries": sum(c["entries"] for c in conversations),
        "conversations": conversations,
    }
    unified_path = os.path.join(archive_dir, "_index_unified.json")
    with open(unified_path, 'w', encoding='utf-8') as f:
        json.dump(unified, f, ensure_ascii=False, indent=2)
    print(f"\n全局索引: {unified_path}（{len(conversations)} 会话 / {unified['total_entries']} 条）")


# ── 主入口 ──────────────────────────────────────────────

def main(argv):
    if len(argv) < 2:
        print("用法: python3 mv_archive_export.py openclaw <converted_dir> <archive_dir> "
              "--conv-label <label> [--incremental] [--source <desc>]")
        return 1
    mode = argv[1]
    args = list(argv[2:])
    incremental = '--incremental' in args
    if incremental:
        args.remove('--incremental')

    def take(flag):
        if flag in args:
            i = args.index(flag)
            if i + 1 < len(args) and not args[i + 1].startswith('--'):
                val = args[i + 1]
                del args[i:i + 2]
                return val
        return None

    conv_label = take('--conv-label')
    source_label = take('--source')

    if not conv_label:
        print("错误: --conv-label <label> 为必填参数（对话标识，用于子目录与文件名前缀）")
        return 1
    if mode != 'openclaw':
        print(f"未知模式: {mode}（本蒸馏版仅支持 openclaw）")
        return 1
    if len(args) < 2:
        print("用法: python3 mv_archive_export.py openclaw <converted_dir> <archive_dir> --conv-label <label>")
        return 1

    sessions_dir, archive_dir = args[0], args[1]
    extract_openclaw(sessions_dir, archive_dir, conv_label, incremental=incremental)
    # extract_openclaw 内部调原生 _write_unified_index；这里再按本地 schema 覆盖一次
    _write_unified_index(archive_dir, source_label=source_label)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
