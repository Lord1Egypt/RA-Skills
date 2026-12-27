// Shared privacy redaction, domain classification, tool normalization, and cost estimation helpers.
// Zero dependencies. Works in Antigravity, Codex, Claude Code, and standalone Node.js.

import path from 'node:path';
import os from 'node:os';
import { formatModelName, getModelPricing, MODEL_PRICING_CATALOG } from './model-pricing.mjs';

export { formatModelName, getModelPricing, MODEL_PRICING_CATALOG };

const SENSITIVE_RULES = [
  { re: /梯子|翻墙|科学上网|代理|proxy|vpn|节点|v2ray|clash|mihomo|sing-?box|trojan|shadowsocks/i,
    safeTitle: '云端网络架构任务', safeSummary: '云端环境部署、网络链路调试与自动化运维验证。', safeCat: '网络架构', icon: '☁️' },
  { re: /未审核|uncensored|abliterat/i,
    safeTitle: '端侧大模型部署评估', safeSummary: '评估本地硬件显存兼容性，完成大模型推理与多模态扩展测试。', safeCat: '本地AI', icon: '🧠' },
  { re: /自动签到|每日签到|领积分|网课|自动化脚本/i,
    safeTitle: '定时自动化工作流', safeSummary: '设计并验证可复用的定时任务与跨 Agent 自动化执行流程。', safeCat: '开发', icon: '🤖' },
  { re: /游戏|画质|闪退|着色器|模组|mod/i,
    safeTitle: '图形性能与系统调优', safeSummary: '排查渲染管线卡顿、资源加载异常与本地运行参数优化。', safeCat: '图形调优', icon: '🎮' },
  { re: /autocad|cad|dwg|mcp\s*安装/i,
    safeTitle: 'CAD 自动化与 MCP 集成', safeSummary: '接入工具协议扩展并完成标准工程图层自动化绘制测试。', safeCat: '效率工具', icon: '📐' },
  { re: /课堂笔记|手写字体|实验报告|教材|课程|学习/i,
    safeTitle: '学术效率工具研发', safeSummary: '推进学习辅助应用架构演进、内容整理与文档排版工作流。', safeCat: '学业', icon: '📚' },
  { re: /副屏|多屏|显示器|hdr/i,
    safeTitle: '跨设备显示方案研发', safeSummary: '研究有线低延迟副屏传输协议、HDR 与交互控制架构。', safeCat: '系统研发', icon: '🖥️' },
  { re: /小组件|组件|前端|界面|ui|ux|重构/i,
    safeTitle: '桌面应用核心模块研发', safeSummary: '持续迭代前端交互、桌面组件与核心业务逻辑。', safeCat: '开发', icon: '💎' },
  { re: /asr|录音|转写|whisper|qwen3?-asr/i,
    safeTitle: '本地语音识别工程优化', safeSummary: '适配本地 GPU 推理环境，排查音频采集与转写稳定性问题。', safeCat: '本地AI', icon: '🎙️' },
  { re: /耳机|没声音|驱动|卡顿|系统|电脑/i,
    safeTitle: '系统诊断与故障排查', safeSummary: '分析本地硬件驱动与音频/运行环境状态并完成修复。', safeCat: '系统运维', icon: '🛠️' },
  { re: /github|备份|迁移|归档|文档|索引/i,
    safeTitle: '知识库归档与工程管理', safeSummary: '梳理项目仓库、自动化归档文档并维护统一检索索引。', safeCat: '效率工具', icon: '🗂️' },
];

const CATEGORY_ICONS = {
  '【开发】': '💻',
  '【AGY】': '🚀',
  '【学业】': '📚',
  '【游戏】': '🎮',
  '【本地AI】': '🧠',
  '【网络】': '🌐',
  '【电脑】': '🛠️',
  '【影音】': '🎬',
  '【工具】': '🧰',
  '【归档】': '🗂️',
  '其他': '✨',
};

const SAFE_CATEGORY_MAP = {
  '【开发】': { safeName: '软件开发', icon: '💻' },
  '【AGY】': { safeName: '工具与集成', icon: '🚀' },
  '【学业】': { safeName: '学术效率', icon: '📚' },
  '【游戏】': { safeName: '图形调优', icon: '🎮' },
  '【本地AI】': { safeName: '端侧 AI', icon: '🧠' },
  '【网络】': { safeName: '网络架构', icon: '🌐' },
  '【电脑】': { safeName: '系统运维', icon: '🛠️' },
  '【影音】': { safeName: '音视频处理', icon: '🎬' },
  '【工具】': { safeName: '效率工具', icon: '🧰' },
  '【归档】': { safeName: '归档整理', icon: '🗂️' },
  '其他': { safeName: '综合探索', icon: '✨' },
};

const FORBIDDEN_PATTERN = new RegExp(
  [
    '[A-Za-z]:\\\\Users',
    '[A-Za-z]:/Users',
    '[A-Za-z]:\\\\',
    '梯子',
    '代理',
    '翻墙',
    '未审核',
    'Uncensored',
  ].join('|'),
  'gi'
);

export function stripForbidden(str) {
  if (!str) return '';
  let s = String(str);
  const user = (() => {
    try { return os.userInfo().username; } catch { return ''; }
  })();
  if (user && user.length >= 2) {
    s = s.replace(new RegExp(user.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi'), '[user]');
  }
  s = s.replace(/[A-Za-z]:[\\/]+Users[\\/]+[^\\/\s"'<>]+/gi, '[Workspace]');
  s = s.replace(/[A-Za-z]:[\\/]+/g, '[Disk]/');
  s = s.replace(/\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b/g, '[endpoint]');
  s = s.replace(/\b(?:localhost|127\.0\.0\.1):\d+\b/gi, '[local-port]');
  s = s.replace(FORBIDDEN_PATTERN, '核心模块');
  return s.replace(/\s+/g, ' ').trim();
}

export function sanitizePath(rawPath) {
  if (!rawPath) return '独立会话空间';
  let p = String(rawPath).replace(/\\/g, '/').replace(/\/+/g, '/');
  if (/^https?:\/\//i.test(p) || /^p:\//i.test(p)) return '[外部资源路径]';
  const parts = p.split('/').filter(Boolean);
  const tail = parts.slice(-2).join('/');
  const cleaned = stripForbidden(tail).replace(/\[Disk\]\//gi, '').replace(/\[Workspace\]\/?/gi, '');
  if (!cleaned || cleaned.length < 2) return '私有工作区';
  if (/private|secret|token|credential|uncensored/i.test(cleaned)) {
    return '私有项目目录';
  }
  return `工作区/${cleaned}`;
}

export function inferCategory(title, cwd = '', firstUser = '') {
  const t = String(title || '').trim();
  const m = t.match(/^【([^】]+)】/);
  if (m) {
    const tag = `【${m[1]}】`;
    return tag === '【归档】' ? '【工具】' : tag;
  }
  const blob = `${t} ${cwd} ${firstUser}`.toLowerCase();
  if (/课堂|笔记|手写|实验报告|教材|课程|学习/.test(blob)) return '【学业】';
  if (/qwen|asr|whisper|llm|rocm|本地部署|模型|unsloth|ollama|llama/.test(blob)) return '【本地AI】';
  if (/游戏|画质|着色器|mod|模组|epic|steam/.test(blob)) return '【游戏】';
  if (/梯子|代理|翻墙|vpn|proxy|clash|mihomo|网络|断连|超时/.test(blob)) return '【网络】';
  if (/mcp|skill|antigravity|agy|汉化|思维链|cad|autocad/.test(blob)) return '【AGY】';
  if (/耳机|声音|驱动|卡顿|windows|蓝屏|平板/.test(blob)) return '【电脑】';
  if (/访谈|转写|视频|音频|影音|剪辑/.test(blob)) return '【影音】';
  if (/小组件|副屏|签到|github|代码|项目|开发|app|重构|脚本/.test(blob)) return '【开发】';
  return '其他';
}

export function getCategoryMeta(cat) {
  const mapped = SAFE_CATEGORY_MAP[cat];
  if (mapped) return { name: cat, safeName: mapped.safeName, icon: mapped.icon };
  const clean = cat.replace(/[【】]/g, '') || '综合';
  return { name: cat, safeName: stripForbidden(clean), icon: CATEGORY_ICONS[cat] || '✨' };
}

export function sanitizeTitle(rawTitle, category, idx = 1, rawSummary = '') {
  const num = String(idx).padStart(2, '0');
  const blob = `${rawTitle || ''} ${rawSummary || ''}`;
  for (const rule of SENSITIVE_RULES) {
    if (rule.re.test(blob)) {
      return `${rule.safeTitle} #${num}`;
    }
  }
  const catMeta = getCategoryMeta(category);
  return `${catMeta.safeName}任务 #${num}`;
}

export function sanitizeSummary(rawSummary, category, rawTitle = '') {
  const blob = `${rawTitle || ''} ${rawSummary || ''}`;
  for (const rule of SENSITIVE_RULES) {
    if (rule.re.test(blob)) return rule.safeSummary;
  }
  const catMeta = getCategoryMeta(category);
  return `完成${catMeta.safeName}相关的分析、实现与验证工作。`;
}

export function normalizeTool(rawName) {
  const n = String(rawName || '').toLowerCase();
  if (/run_command|shell|exec_command|exec$|bash|powershell|terminal|cmd|command_status/.test(n)) {
    return { key: 'terminal', label: '终端命令', icon: '⌨️' };
  }
  if (/read_file|view_file|view_image|cat|get_file|read_resource|list_dir|find_by_name|grep_search|^read$|^glob$|^grep$/.test(n)) {
    return { key: 'read', label: '阅读与检索文件', icon: '📖' };
  }
  if (/edit_file|replace_file_content|multi_replace|apply_patch|patch|sed|^edit$/.test(n)) {
    return { key: 'edit', label: '代码编辑', icon: '✏️' };
  }
  if (/write_file|write_to_file|create_file|^write$/.test(n)) {
    return { key: 'write', label: '文件创作', icon: '📝' };
  }
  if (/call_mcp_tool|mcp|list_resources/.test(n)) {
    return { key: 'mcp', label: 'MCP 工具调用', icon: '🔌' };
  }
  if (/search_web|web_search|read_url|fetch_url/.test(n)) {
    return { key: 'search', label: '网页检索', icon: '🔍' };
  }
  if (/webview_browser|browser|open_browser/.test(n)) {
    return { key: 'browser', label: '浏览器操控', icon: '🌐' };
  }
  if (/invoke_subagent|send_message|spawn_agent|collab|swarm|taskoutput|taskcreate|taskupdate|teammate/.test(n)) {
    return { key: 'subagent', label: '子 Agent 协同', icon: '🤝' };
  }
  return { key: 'other', label: '其他规划与控制', icon: '⚡' };
}

export function estimatePricing(model, inp, cr, out, platform = '') {
  const p = getModelPricing(model, platform);
  if (p.isFreeOrLocal) {
    return { actual: 0, noCache: 0, savings: 0 };
  }
  const actual = (inp * p.rateIn + cr * p.rateCache + out * p.rateOut) / 1e6;
  const noCache = ((inp + cr) * p.rateIn + out * p.rateOut) / 1e6;
  return { actual, noCache, savings: Math.max(0, noCache - actual) };
}

export function extractHintPath(text) {
  if (!text) return '';
  const matches = String(text).match(/[A-Za-z]:[\\/][^"'<>|\r\n]+/g) || [];
  const counts = new Map();
  for (const m of matches) {
    const norm = m.replace(/\\/g, '/').replace(/\/+/g, '/');
    const lower = norm.toLowerCase();
    if (lower.includes('/.gemini/') || lower.includes('/.codex/') || lower.includes('/windows/') || lower.includes('/appdata/')) continue;
    const parts = norm.split('/').filter(Boolean);
    const key = parts.slice(0, Math.min(4, parts.length)).join('/');
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const sorted = [...counts.entries()].sort((a, b) => b[1] - a[1]);
  return sorted[0]?.[0] || '';
}

export function safeBasename(p) {
  if (!p) return '';
  return path.basename(String(p));
}
