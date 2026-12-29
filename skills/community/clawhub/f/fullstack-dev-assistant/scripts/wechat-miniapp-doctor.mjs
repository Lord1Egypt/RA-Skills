#!/usr/bin/env node
/**
 * 微信小程序配置诊断：project.config.json / app.json / 分包 / 主包体积 / 上线前检查
 *
 * 用法:
 *   node wechat-miniapp-doctor.mjs
 *   node wechat-miniapp-doctor.mjs --dir ./miniprogram
 */
import fs from 'node:fs';
import path from 'node:path';
import {
  targetDir,
  report,
  flag,
  readJson,
  dirSize,
  walkFiles,
  readText,
  humanSize,
  jsonOut,
  c,
} from './_lib.mjs';

const cwd = flag('dir') ? path.resolve(String(flag('dir'))) : targetDir();
const r = report('💬 微信小程序配置诊断');

const projectFile = path.join(cwd, 'project.config.json');
if (!fs.existsSync(projectFile)) {
  r.fail('未找到 project.config.json，请在微信小程序根目录运行（或用 --dir 指定）');
  r.done();
  process.exit(1);
}
const project = readJson(projectFile);
if (!project.ok) {
  r.fail(("" + "project.config.json 无法解析：" + (project.error)));
  r.done();
  process.exit(1);
}
const config = project.data;
const root = path.resolve(cwd, config.miniprogramRoot || '.');

/* 1. 基础配置 --------------------------------------------------------- */
r.section('项目配置');
r.check(Boolean(config.appid), ("" + "appid: " + (config.appid || '未配置')), 'warn');
r.check(Boolean(config.setting), 'project.setting 存在', 'warn');
if (config.setting) {
  r.check(config.setting.es6 === true, 'ES6 转 ES5 已开启', 'warn');
  r.check(config.setting.minified !== false, '代码压缩已开启（minified）', 'warn');
  r.check(config.setting.urlCheck !== false, '域名校验已开启（上线前必须为 true）');
  if (config.setting.urlCheck === false) r.note('开发时关闭域名校验可以，但提审前务必打开');
}

/* 2. app.json --------------------------------------------------------- */
r.section('app.json');
const appFile = path.join(root, 'app.json');
if (!fs.existsSync(appFile)) {
  r.fail('未找到 app.json');
  r.done();
  process.exit(1);
}
const app = readJson(appFile);
if (!app.ok) {
  r.fail(("" + "app.json 无法解析：" + (app.error)));
  r.done();
  process.exit(1);
}
const appJson = app.data;
const pages = appJson.pages || [];
r.check(pages.length > 0, ("" + "声明页面 " + (pages.length) + " 个"));
r.check(Boolean(appJson.window), 'window 全局配置存在', 'warn');
r.check(Boolean(appJson.sitemapLocation), 'sitemapLocation 已配置（否则默认路径可能找不到）', 'warn');

const subPackages = appJson.subPackages || appJson.subpackages || [];
if (subPackages.length > 0) {
  const subPageCount = subPackages.reduce((sum, sub) => sum + (sub.pages || []).length, 0);
  r.ok(("" + "配置了 " + (subPackages.length) + " 个分包，共 " + (subPageCount) + " 个页面"));
} else if (pages.length > 10) {
  r.warn(("" + "主包页面 " + (pages.length) + " 个且未分包，建议把非首页拆到分包"));
}

if (appJson.tabBar) {
  const tabBar = appJson.tabBar;
  const list = tabBar.list || [];
  r.check(list.length >= 2 && list.length <= 5, ("" + "tabBar " + (list.length) + " 项（微信要求 2-5 项）"));
  const customTabBar = tabBar.custom === true;
  const placeholders = list.flatMap((item) => [item.iconPath, item.selectedIconPath]).filter((icon) => icon && /^@/.test(icon));
  if (customTabBar) {
    r.info('使用自定义 tabBar（custom: true），跳过系统 tabBar 图标检查');
  } else if (placeholders.length > 0) {
    r.info(("" + "tabBar 图标使用构建期变量（如 " + (placeholders[0]) + "），跳过文件存在性检查"));
  } else {
    const missing = list.flatMap((item) => [item.iconPath, item.selectedIconPath]).filter((icon) => icon && !fs.existsSync(path.join(root, icon)));
    r.check(missing.length === 0, missing.length === 0 ? 'tabBar 图标文件都存在' : ("" + "tabBar 图标缺失: " + (missing.slice(0, 5).join(', '))));
  }
}

const firstPage = appJson.entryPagePath || pages[0];
if (firstPage && pages.includes(firstPage)) {
  r.ok(("" + "首页: " + (firstPage)));
} else if (pages.length > 0) {
  r.warn(("" + "未找到 pages/index/index，当前首页为 " + (firstPage || '(未配置)') + "，确认 pages[0] 正确"));
}
if (appJson.permission) {
  for (const [name, value] of Object.entries(appJson.permission)) {
    r.check(Boolean(value && value.desc), ("" + "permission." + (name) + " 填写了用途说明（缺失会被拒审）"), 'warn');
  }
}

/* 3. 包体积 ----------------------------------------------------------- */
r.section('包体积');
const total = dirSize(root, { maxFiles: 50000 });
// node_modules 是本地安装产物，不进代码包；不扣掉会把主包体积算大 2~3 倍（假红灯）
const nodeModulesBytes = dirSize(path.join(root, 'node_modules'), { maxFiles: 50000 }).bytes;
const totalBytes = Math.max(0, total.bytes - nodeModulesBytes);
const subBytes = subPackages.reduce((sum, sub) => sum + dirSize(path.join(root, sub.root || ''), { maxFiles: 20000 }).bytes, 0);
const npmBytes = dirSize(path.join(root, 'miniprogram_npm'), { maxFiles: 20000 }).bytes;
const mainBytes = Math.max(0, totalBytes - subBytes - npmBytes);

r.info(("" + "主包（不含分包/miniprogram_npm）≈ " + (humanSize(mainBytes))));
r.info(("" + "分包合计 ≈ " + (humanSize(subBytes)) + "，miniprogram_npm ≈ " + (humanSize(npmBytes))));
r.note('体积按源码目录估算：微信 2MB/20MB 限制针对编译上传后的代码包，压缩通常缩到 60%~80%，');
r.note('所以源码略超不代表一定超限，最终以开发者工具「上传」结果为准。');
// 三档只输出一条结论：源码超 2MB 只是提示（压缩后可能达标），超 4MB 才判必改
if (mainBytes > 4 * 1024 * 1024) {
  r.fail(("" + "主包未压缩体积 ≈ " + (humanSize(mainBytes)) + "，已远超 2MB 上限（压缩后大概率仍超限）"));
} else if (mainBytes > 2 * 1024 * 1024) {
  r.warn(("" + "主包未压缩体积 ≈ " + (humanSize(mainBytes)) + "，超过 2MB 预算，建议拆分或清理"));
} else {
  r.ok(("" + "主包未压缩体积 ≈ " + (humanSize(mainBytes)) + "，在 2MB 预算内"));
}
r.check(totalBytes < 20 * 1024 * 1024, ("" + "整包源码 ≈ " + (humanSize(totalBytes)) + "，超过 20MB 估算线"), 'warn');
for (const sub of subPackages) {
  const size = dirSize(path.join(root, sub.root || ''), { maxFiles: 20000 }).bytes;
  const name = sub.root || '(未命名)';
  if (size < 2 * 1024 * 1024) r.ok(("" + "分包 " + (name) + " " + (humanSize(size)) + " < 2MB"));
  else r.warn(("" + "分包 " + (name) + " " + (humanSize(size)) + " 超过 2MB（微信单包限制）"));
}

/* 4. 代码风险 --------------------------------------------------------- */
r.section('代码检查');
const codeFiles = walkFiles(root, {
  exts: ['.js', '.ts', '.wxml', '.wxss', '.json'],
  skipDirs: ['node_modules', 'miniprogram_npm', '.git', 'subpackages'],
  maxFiles: 3000,
});
let consoleHits = 0;
let bigSetData = 0;
for (const file of codeFiles) {
  const content = readText(file) || '';
  const logs = content.match(/console\.(log|debug)\(/g);
  if (logs) consoleHits += logs.length;
  if (/setData\(\s*\{[\s\S]{800,}?\}\s*\)/.test(content)) bigSetData++;
}
r.check(consoleHits === 0, ("" + (consoleHits) + " 处 console.log/debug（上线前清理）"), 'warn');
r.check(bigSetData === 0, ("" + (bigSetData) + " 处 setData 单次数据量可能过大"), 'warn');

/* 5. 隐私接口声明（提审核查重点） -------------------------------------- */
r.section('隐私接口');
const PRIVACY_APIS = [
  ['wx.getLocation', 'getLocation'],
  ['wx.onLocationChange', 'onLocationChange'],
  ['wx.startLocationUpdate', 'startLocationUpdate'],
  ['wx.getFuzzyLocation', 'getFuzzyLocation'],
  ['wx.chooseLocation', 'chooseLocation'],
  ['wx.chooseAddress', 'chooseAddress'],
  ['wx.chooseInvoice', 'chooseInvoice'],
  ['wx.chooseInvoiceTitle', 'chooseInvoiceTitle'],
  ['wx.chooseImage', 'chooseImage'],
  ['wx.chooseMedia', 'chooseMedia'],
  ['wx.chooseVideo', 'chooseVideo'],
  ['wx.getClipboardData', 'getClipboardData'],
  ['wx.saveImageToPhotosAlbum', 'saveImageToPhotosAlbum'],
  ['wx.startRecord', 'startRecord'],
  ['wx.getRecordRecorderManager', 'getRecordRecorderManager'],
];
const codeText = codeFiles.map((file) => readText(file) || '').join('\n');
const declaredPrivate = new Set(
  (Array.isArray(appJson.requiredPrivateInfos) ? appJson.requiredPrivateInfos : []).map(String),
);
const usedPrivate = PRIVACY_APIS.filter(([api]) => new RegExp(("" + (api.replace('.', '\\.')) + "\\" + "s*" + "\\" + "(")).test(codeText));
const undeclared = usedPrivate.filter(([, key]) => !declaredPrivate.has(key));
// 官方示例合集（miniprogram-demo 这类：十来个 packageXxx 分包，每个是独立示例，
// 整个仓库不用于提审）——判「提审必拒」属于对象错位，降为建议。
const looksLikeSampleCollection =
  subPackages.length >= 8 &&
  subPackages.filter((s) => /^package/i.test(String(s.root || ''))).length >= subPackages.length / 2;
if (usedPrivate.length === 0) {
  r.ok('代码里没有调用需要声明的隐私接口');
} else if (undeclared.length > 0) {
  const detail = ("" + "调用了 " + (undeclared.map(([api]) => api).join(', ')) + "，但 app.json 的 requiredPrivateInfos 未声明");
  if (looksLikeSampleCollection) {
    r.warn(
      ("" + (detail) + "（本项目有 " + (subPackages.length) + " 个 packageXxx 分包，判定为示例合集、不用于提审；若你要基于它提审，仍需逐项声明）"),
    );
  } else {
    r.fail(("" + (detail) + "（提审必拒）"));
  }
} else {
  r.ok(("" + "隐私接口已声明：" + (usedPrivate.map(([, key]) => key).join(', '))));
}

jsonOut({ appid: config.appid, pages: pages.length, subPackages: subPackages.length, mainBytes, totalBytes });

r.done({
  extra: [
    '',
    '提审前自查:',
    '  - 服务器域名（request/uploadFile/downloadFile/socket）已在后台配置',
    '  - urlCheck 已开启，隐私政策弹窗已添加',
    '  - 支付/登录/分享在真机体验版完整走通',
    '',
    c.gray('说明：体积为源码未压缩估算，真实体积以开发者工具“代码依赖分析”为准。'),
  ],
});
