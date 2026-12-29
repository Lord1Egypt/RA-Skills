#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""夸克 / 百度网盘直链下载器国际化（zh / en）。

语言选择优先级：环境变量 PAN_DL_LANG > 本地偏好文件 > 系统 UI 语言 > 中文。
偏好文件保存在用户主目录 ~/.pan_direct_downloader/lang.json，不随仓库分发。
"""

import json
import locale
import os
import re

LANGUAGES = {"zh": "中文", "en": "English"}
DEFAULT_LANG = "zh"
PREF_PATH = os.path.join(os.path.expanduser("~"), ".pan_direct_downloader", "lang.json")

STRINGS = {
    "zh": {
        "app_title": "夸克 / 百度网盘直链下载器  ·  免客户端 / 支持断点续传",
        "header_title": "夸克 / 百度网盘直链下载器",
        "header_sub": "夸克免登录 · 百度需一键登录 · 免装网盘客户端 · 支持大文件、断点续传、勾选批量下载",
        "language": "语言",
        "share_link": "分享链接",
        "list_files": "列出文件",
        "link_example": "可直接粘贴「链接 + 提取码」整段文本（如 https://pan.quark.cn/s/xxxxxx 提取码 1234），会自动补全 ?pwd=；也支持带 #/list/share/... 锚点的链接",
        "baidu_login_section": "百度登录",
        "not_logged_in": "未登录",
        "logged_in_as": "已登录：{name}",
        "btn_baidu_login": "百度登录",
        "check_login": "检测登录",
        "baidu_login_hint": "点「百度登录」在弹出的浏览器中扫码/账密登录，自动回填并记住登录态；也可手动粘贴 Cookie",
        "save_dir": "保存目录",
        "browse": "浏览…",
        "start_download": "开始下载",
        "pause": "暂停",
        "resume": "继续",
        "cancel": "取消",
        "auto_retry": "自动续连（断线 / 直链过期自动刷新并接着下）",
        "parallel_accel": "多线程分块加速（夸克 / 百度均支持；百度遇风控自动降并发）",
        "file_list": "文件列表",
        "select_all": "全选",
        "select_none": "全不选",
        "filter": "筛选:",
        "col_sel": "选",
        "col_name": "文件名 / 路径",
        "col_size": "大小",
        "col_kind": "类型",
        "kind_dir": "文件夹",
        "kind_file": "文件",
        "selected_stat": "已选 {count} 个文件 / {size}",
        "no_selection_stat": "未选择文件",
        "initial_info": "请先粘贴夸克或百度分享链接，点「列出文件」",
        "dlg_tip": "提示",
        "dlg_link_invalid": "链接不对",
        "dlg_need_baidu_login": "需要百度登录",
        "dlg_read_failed": "读取失败",
        "dlg_baidu_check": "百度登录检测",
        "dlg_baidu_login": "百度登录",
        "dlg_download_done": "下载完成",
        "dlg_choose_dir": "选择保存目录",
        "dlg_disk_low": "磁盘空间不足",
        "msg_paste_url": "请先粘贴夸克或百度分享链接",
        "msg_only_supported": "仅支持夸克（pan.quark.cn）和百度（pan.baidu.com）分享链接。",
        "msg_loading": "正在获取分享文件，请稍候…",
        "msg_listed": "已列出 {count} 项，勾选要下载的文件后点「开始下载」",
        "msg_read_fail": "读取失败，请检查链接和提取码",
        "msg_opening_browser": "正在打开百度登录窗口，请在弹出的浏览器中扫码或输入账号密码…",
        "msg_need_cookie": "请先点「百度登录」或手动粘贴百度 Cookie",
        "msg_list_first": "请先点「列出文件」",
        "msg_baidu_login_needed_body": "百度网盘下载需要登录。\n请点上方「百度登录」在弹出的浏览器中登录，成功后会自动回填，再点「开始下载」。",
        "msg_pick_one": "请至少勾选一个文件",
        "msg_choose_dir": "请选择保存目录",
        "msg_cancelling": "正在取消…",
        "msg_pausing": "正在暂停，已下数据会保留在 .part…",
        "msg_resuming": "正在从断点继续下载…",
        "msg_resume_download": "\n>>> 继续下载剩余 {count} 个文件",
        "msg_download_paused": "已暂停：完成 {done} 个，剩余 {left} 个；点「继续」从 .part 断点续传",
        "msg_cancelled": "已取消下载，未完成文件可在「恢复快照」中继续",
        "msg_disk_low": "磁盘空间不足：还需 {need}，目标盘仅剩 {free}。请换保存目录或清理空间。",
        "log_pwd_extracted": "[i] 已自动识别提取码：{pwd}",
        "log_url_extracted": "[i] 已从粘贴文本中识别分享链接",
        "msg_download_done": "完成：成功 {ok}，失败 {fail}，跳过 {skip}  ·  保存目录：{out}",
        "msg_login_ok_info": "百度已登录：{name}，可直接勾选文件下载",
        "msg_login_ok_log": "[OK] 百度登录成功：{name}，登录态已自动回填并保存",
        "msg_login_ok_dialog": "登录成功：{name}\n现在可直接勾选文件并点「开始下载」。",
        "msg_login_not_done": "百度登录未完成",
        "msg_login_error_log": "[ERROR] 百度登录：{reason}",
        "msg_autofill_info": "已自动恢复百度登录态：{name}",
        "msg_autofill_log": "[OK] 已自动恢复本地百度登录态：{name}",
        "msg_cookie_check_log": "[{tag}] 百度登录：{name}",
        "msg_cookie_valid": "Cookie 有效，已登录：{name}",
        "msg_read_share": "\n>>> 读取分享：{url}",
        "msg_share_title": "[OK] 分享标题：{title}  分享者：{author}  共 {count} 项",
        "msg_share_title_baidu": "[OK] 分享标题：{title}  共 {count} 项",
        "msg_baidu_state": "[i] 百度登录状态：{state}",
        "msg_baidu_logged_ok": "已登录 {name}",
        "msg_login_dir_fail": "[!] 登录态列目录失败（{err}），改用游客态重试",
        "msg_cookie_expired": "[!] Cookie 无效或已过期，改用游客态列出文件；下载前请点「百度登录」",
        "msg_guest_list": "[i] 未登录：可列出文件，下载前请点「百度登录」",
        "msg_start_download": "\n>>> 开始下载 {count} 个文件 -> {out}",
        "log_cancelled": "[i] 已取消",
        "log_skip": "    [跳过] 文件已存在",
        "log_copy": "    [复制] 复用已下同名文件",
        "log_ok_file": "    [OK] {size} -> {dest}",
        "log_fail_file": "    [失败] 下载未完成（可重新点「开始下载」续传）",
        "msg_stop_direct": "    [停止] 取直链被拒绝：{msg}",
        "status_risk": "百度风控：{msg}",
        "msg_refused_direct": "    [停止] {reason}：百度服务端拒绝直链下载，可能需转存到自己的网盘或开通 SVIP",
        "status_refused_direct": "百度拒绝直链下载（{reason}）：需转存到网盘或开通 SVIP",
        "reason_get_direct": "取直链失败：{msg}",
        "reason_no_resume": "服务端不支持续传，改为从头下载",
        "reason_stream_end": "数据流提前结束",
        "log_stalled": "    [停止] 连续 {count} 次无进展：{reason}",
        "status_stalled": "下载停滞，请更新百度 Cookie 或重新点「列出文件」后再试",
        "log_retry": "    [续连 {attempt}] 已下 {have}，{reason}，{delay}s 后重试",
        "status_retry": "自动续连（第 {attempt} 次）：已下 {have} · {reason} · {delay}s 后重试",
        "reason_partial": "分块中断，已保留 {size}",
        "reason_chunk_range": "Content-Range 与请求区间不符",
        "reason_chunk_http": "分块请求返回 HTTP {code}",
        "reason_http403": "HTTP 403 (error_code {code})",
        "reason_blocked_host": "安全策略拦截：{msg}",
        "status_blocked_host": "已拒绝非授权下载域名（{msg}）",
        "reason_range_mismatch": "Content-Range 与请求区间不符",
        "dlg_restore_title": "恢复未完成任务",
        "dlg_restore_pick": "选择要恢复的快照",
        "dlg_ok": "确定",
        "btn_restore_snapshot": "恢复快照",
        "btn_export": "导出直链",
        "dlg_export_title": "导出直链 / 下载命令",
        "dlg_export_failed": "导出失败",
        "export_format": "格式：",
        "export_fmt_urls": "直链列表 (aria2c 输入)",
        "export_fmt_aria2": "aria2c 命令",
        "export_fmt_curl": "cURL 命令",
        "btn_copy": "复制",
        "btn_save": "保存文件…",
        "msg_export_warn": "直链有有效期；百度命令包含登录 Cookie，请妥善保管，勿分享给他人。导出命令已禁用自动跟随跳转（curl 无 -L、aria2c --max-redirect=0），百度直链若需 302 跳转将无法下载，请用本器。",
        "status_exporting": "正在获取直链…",
        "log_export_start": "\n>>> 获取 {count} 个文件的直链…",
        "msg_export_done": "已获取 {count} 条直链，可复制或导出为 aria2c / cURL 命令",
        "msg_export_failed": "未能获取任何直链：{err}",
        "msg_export_copied": "已复制到剪贴板",
        "msg_export_saved": "已保存到：{path}",
        "msg_restore_none": "没有未完成的下载快照。粘贴分享链接并点「列出文件」即可开始下载。",
        "msg_restore_busy": "正在下载中，请先取消或等待完成再恢复快照",
        "msg_restore_pick_desc": "检测到 {count} 个未完成任务，请选择要恢复的一个：",
        "restore_item": "{mode} · {title} · 剩余 {count} 个文件",
        "msg_restore_ask": "检测到 {count} 个未完成的下载任务：\n{preview}\n\n是否恢复并继续下载？（会重新列目录并接着 .part 断点续传）",
        "msg_restore_skip": "已跳过任务恢复，未完成记录仍保留，下次启动时会再次提示",
        "msg_restore_selected": "已恢复上次勾选的 {count} 个文件",
        "status_restoring": "正在恢复未完成的任务…",
        "msg_restore_ready": "已恢复任务，开始续传",
        "log_risk_downgrade": "    [风控] 百度拒绝直链，并发从 {old} 降到 {new} 路并延长退避",
        "log_risk_captcha": "    [风控] 百度要求安全验证（errno=-20），已降到 2 路并冷却 {sec}s；请在浏览器 pan.baidu.com 完成验证",
        "log_risk_recover": "    [风控] 下载恢复正常，并发回升到 {workers} 路",
        "status_risk_cooldown": "百度风控冷却中（{sec}s 后重试）· 并发 {workers} 路",
        "max_workers": "最大连接数：",
        "speed_limit": "全局限速 (KB/s，0 不限)：",
        "notify_done": "完成后通知",
        "prevent_sleep": "下载期间防止休眠",
        "limit_unlimited": "不限速",
        "limit_value": "限速 {limit} KB/s",
        "log_perf": "    [设置] 最多 {workers} 路连接 · {limit}",
        "log_verify_ok": "    [校验通过] {info}",
        "log_verify_unver": "    [未验证] 无服务端摘要（{info}），仅按大小完成",
        "log_verify_fail": "    [校验失败] {info}，已删除损坏的 .part 并重新下载",
        "msg_notify_done": "下载完成：成功 {ok}，失败 {fail}，跳过 {skip}",
        "btn_precheck": "下载前体检",
        "dlg_precheck_title": "下载前体检报告",
        "status_prechecking": "正在体检（空间 / 直链 / 测速）…",
        "precheck_verdict_ok": "体检通过",
        "precheck_verdict_warn": "体检通过，建议降档",
        "precheck_verdict_block": "体检未通过，暂不建议下载",
        "precheck_space": "空间：需 {need}，可用 {free}",
        "precheck_space_low": "空间不足：需 {need}，可用 {free}",
        "precheck_speed": "探针：{speed} · 预计 {eta}",
        "precheck_speed_unknown": "探针：未能测出有效速度",
        "precheck_direct_ok": "直链：可用（HTTP {code}，Range {range}）",
        "precheck_direct_bad": "直链：{msg}",
        "precheck_recommend": "建议：{workers} 路连接",
        "precheck_auth_guest": "身份：游客",
        "precheck_auth_login": "身份：已登录 Cookie",
        "precheck_range_yes": "支持",
        "precheck_range_no": "不支持，将回退单线程",
        "precheck_eta_na": "未知",
        "precheck_risk_captcha": "百度要求安全验证",
        "precheck_risk_degrade": "检测到限速或风控，建议降档",
        "log_precheck_done": "    [体检] {verdict} · {detail}",
        "btn_report": "验收报告",
        "dlg_report_title": "验收对账单",
        "msg_report_saved": "已生成验收对账单：{path}",
        "msg_report_none": "本次下载尚未生成验收对账单",
        "msg_report_done": "验收对账单已保存到下载目录",
        "log_report_line": "    [验收] 报告已写入：{path}",
        "dlg_heal_title": "百度安全验证向导",
        "msg_heal_start": "百度要求安全验证，已打开 Edge 验证页；完成后点「我已验证」即可自动续传",
        "btn_heal_done": "我已验证，继续下载",
        "msg_heal_ok": "安全验证通过，已自动接回原下载（.part 断点续传）",
        "msg_heal_fail": "安全验证未完成：{reason}",
        "log_heal_start": "    [自愈] 正在打开百度安全验证向导…",
        "status_heal_wait": "等待百度安全验证…（完成后可在向导中点「我已验证」）",
        "variant_label": "版本：{tag}",
        "btn_about": "关于 / 声明",
        "dlg_about_title": "关于与免责声明",
        "about_body": (
            "网盘直链下载器 · Pan Direct Downloader（MIT 开源）\n\n"
            "【防骗声明】\n"
            "本工具永久免费开源，无会员、无付费版、无广告、无内嵌推广、无第三方解析中转。\n"
            "任何收费售卖、要求付费解锁、带广告弹窗的「网盘直链下载器」均非官方版本，属于二次打包或倒卖，请立即退款并向平台举报。\n"
            "唯一官方渠道：github.com/oracis/pan-direct-downloader 的 Release 附件 pan-direct-downloader.exe。\n\n"
            "【免责声明】\n"
            "1. 仅供个人学习、技术交流与合法下载自己有权访问的文件，禁止商用；不破解会员限速、不绕过付费权限。\n"
            "2. 本工具不存储、不上传、不分发任何文件内容，仅解析你提供的分享链接并从网盘官方 CDN 下载；内容版权归原权利人所有，请遵守当地法律与平台协议。\n"
            "3. 与夸克网盘、百度网盘无任何关联或合作；接口可能随平台调整失效，第三方访问可能触发风控或账号限制（尤其百度网盘），后果自负。\n"
            "4. 登录态仅保存在本机，不上传、不共享；导出的 aria2c / cURL 命令可能含 Cookie，请勿外传。\n"
            "5. 本软件按「现状」提供，无明示或默示担保；使用产生的任何损失由使用者自行承担。\n"
            "完整条款见仓库 DISCLAIMER.md。"
        ),
    },
    "en": {
        "app_title": "Quark / Baidu Netdisk Direct Downloader  ·  No Client / Resumable",
        "header_title": "Quark / Baidu Netdisk Direct Downloader",
        "header_sub": "Quark: no login · Baidu: one-click login · No netdisk client required · Large files, resume, batch selection",
        "language": "Language",
        "share_link": "Share URL",
        "list_files": "List Files",
        "link_example": "Paste \"link + access code\" text directly (e.g. https://pan.quark.cn/s/xxxxxx code 1234) and ?pwd= is filled in automatically; #/list/share/... links are also supported",
        "baidu_login_section": "Baidu Login",
        "not_logged_in": "Not logged in",
        "logged_in_as": "Logged in as: {name}",
        "btn_baidu_login": "Baidu Login",
        "check_login": "Check Login",
        "baidu_login_hint": "Click \"Baidu Login\" to scan the QR code or sign in with your account in the browser; the cookie is filled in and remembered automatically. You can also paste a Cookie manually.",
        "save_dir": "Save to",
        "browse": "Browse…",
        "start_download": "Start Download",
        "pause": "Pause",
        "resume": "Resume",
        "cancel": "Cancel",
        "auto_retry": "Auto-reconnect (refresh expired link / broken connection and resume automatically)",
        "parallel_accel": "Multi-threaded chunked download (Quark & Baidu; auto-downgrades concurrency on Baidu risk control)",
        "file_list": "File List",
        "select_all": "Select All",
        "select_none": "Clear",
        "filter": "Filter:",
        "col_sel": "Sel",
        "col_name": "Name / Path",
        "col_size": "Size",
        "col_kind": "Type",
        "kind_dir": "Folder",
        "kind_file": "File",
        "selected_stat": "{count} file(s) selected / {size}",
        "no_selection_stat": "No files selected",
        "initial_info": "Paste a Quark or Baidu share URL above, then click \"List Files\"",
        "dlg_tip": "Notice",
        "dlg_link_invalid": "Invalid URL",
        "dlg_need_baidu_login": "Baidu Login Required",
        "dlg_read_failed": "Failed to Load",
        "dlg_baidu_check": "Baidu Login Check",
        "dlg_baidu_login": "Baidu Login",
        "dlg_download_done": "Download Finished",
        "dlg_choose_dir": "Choose Save Folder",
        "dlg_disk_low": "Insufficient Disk Space",
        "msg_paste_url": "Please paste a Quark or Baidu share URL first",
        "msg_only_supported": "Only Quark (pan.quark.cn) and Baidu (pan.baidu.com) share URLs are supported.",
        "msg_loading": "Loading share file list, please wait…",
        "msg_listed": "Listed {count} item(s). Select the files to download and click \"Start Download\"",
        "msg_read_fail": "Failed to load the share. Check the URL and access code.",
        "msg_opening_browser": "Opening the Baidu login window. Scan the QR code or enter your credentials in the browser…",
        "msg_need_cookie": "Click \"Baidu Login\" first or paste a Baidu Cookie manually",
        "msg_list_first": "Click \"List Files\" first",
        "msg_baidu_login_needed_body": "Downloading from Baidu requires login.\nClick \"Baidu Login\" above and sign in via the browser; the cookie is filled in automatically, then click \"Start Download\".",
        "msg_pick_one": "Select at least one file",
        "msg_choose_dir": "Choose a save folder",
        "msg_cancelling": "Cancelling…",
        "msg_pausing": "Pausing; downloaded data is kept in .part...",
        "msg_resuming": "Resuming download from breakpoint...",
        "msg_resume_download": "\n>>> Resuming download of {count} remaining file(s)",
        "msg_download_paused": "Paused: {done} done, {left} left; click \"Resume\" to continue from .part",
        "msg_cancelled": "Download cancelled; unfinished files remain in Restore Snapshot",
        "msg_disk_low": "Not enough disk space: need {need}, only {free} free on target drive. Choose another folder or free up space.",
        "log_pwd_extracted": "[i] Access code detected: {pwd}",
        "log_url_extracted": "[i] Share URL extracted from pasted text",
        "msg_download_done": "Finished: {ok} succeeded, {fail} failed, {skip} skipped  ·  Save to: {out}",
        "msg_login_ok_info": "Baidu logged in as {name}; you can select files and download now",
        "msg_login_ok_log": "[OK] Baidu login succeeded: {name}; cookie saved and filled in",
        "msg_login_ok_dialog": "Logged in as: {name}\nYou can now select files and click \"Start Download\".",
        "msg_login_not_done": "Baidu login not completed",
        "msg_login_error_log": "[ERROR] Baidu login: {reason}",
        "msg_autofill_info": "Restored saved Baidu login: {name}",
        "msg_autofill_log": "[OK] Restored local Baidu login: {name}",
        "msg_cookie_check_log": "[{tag}] Baidu login: {name}",
        "msg_cookie_valid": "Cookie is valid, logged in as: {name}",
        "msg_read_share": "\n>>> Loading share: {url}",
        "msg_share_title": "[OK] Share title: {title}  Author: {author}  {count} item(s)",
        "msg_share_title_baidu": "[OK] Share title: {title}  {count} item(s)",
        "msg_baidu_state": "[i] Baidu login status: {state}",
        "msg_baidu_logged_ok": "Logged in as {name}",
        "msg_login_dir_fail": "[!] Failed to list with login cookie ({err}); retrying as guest",
        "msg_cookie_expired": "[!] Cookie invalid or expired; listing as guest. Click \"Baidu Login\" before downloading",
        "msg_guest_list": "[i] Not logged in: files can be listed; click \"Baidu Login\" before downloading",
        "msg_start_download": "\n>>> Starting download of {count} file(s) -> {out}",
        "log_cancelled": "[i] Cancelled",
        "log_skip": "    [SKIP] File already exists",
        "log_copy": "    [COPY] Reused downloaded file with the same name",
        "log_ok_file": "    [OK] {size} -> {dest}",
        "log_fail_file": "    [FAIL] Download incomplete (click \"Start Download\" again to resume)",
        "msg_stop_direct": "    [STOP] Direct URL request rejected: {msg}",
        "status_risk": "Baidu risk control: {msg}",
        "msg_refused_direct": "    [STOP] {reason}: Baidu refused the direct download; save the file to your own netdisk or get SVIP",
        "status_refused_direct": "Baidu refused direct download ({reason}): save to your netdisk or get SVIP",
        "reason_get_direct": "Failed to get direct URL: {msg}",
        "reason_no_resume": "Server does not support resume; downloading from the beginning",
        "reason_stream_end": "Data stream ended early",
        "log_stalled": "    [STOP] No progress after {count} attempts: {reason}",
        "status_stalled": "Download stalled. Update the Baidu Cookie or click \"List Files\" again and retry",
        "log_retry": "    [Retry {attempt}] Downloaded {have}, {reason}, retrying in {delay}s",
        "status_retry": "Auto-reconnect (attempt {attempt}): {have} downloaded · {reason} · retrying in {delay}s",
        "reason_partial": "Chunked download interrupted; kept {size}",
        "reason_chunk_range": "Content-Range does not match the requested range",
        "reason_chunk_http": "Chunk request returned HTTP {code}",
        "reason_http403": "HTTP 403 (error_code {code})",
        "reason_blocked_host": "Security policy blocked: {msg}",
        "status_blocked_host": "Refused unapproved download domain ({msg})",
        "reason_range_mismatch": "Content-Range does not match the requested range",
        "dlg_restore_title": "Resume unfinished downloads",
        "dlg_restore_pick": "Choose Snapshot to Restore",
        "dlg_ok": "OK",
        "btn_restore_snapshot": "Restore Snapshot",
        "btn_export": "Export Links",
        "dlg_export_title": "Export Direct Links / Commands",
        "dlg_export_failed": "Export Failed",
        "export_format": "Format:",
        "export_fmt_urls": "Direct URLs (aria2c input)",
        "export_fmt_aria2": "aria2c commands",
        "export_fmt_curl": "cURL commands",
        "btn_copy": "Copy",
        "btn_save": "Save File…",
        "msg_export_warn": "Direct URLs expire. Baidu commands contain your login Cookie; keep them private. Exported commands do not follow redirects (curl without -L, aria2c --max-redirect=0); Baidu links needing a 302 cannot be downloaded via exports - use this app.",
        "status_exporting": "Fetching direct URLs...",
        "log_export_start": "\n>>> Fetching direct URLs for {count} file(s)...",
        "msg_export_done": "Got {count} direct URL(s); copy or export as aria2c / cURL commands",
        "msg_export_failed": "Could not get any direct URL: {err}",
        "msg_export_copied": "Copied to clipboard",
        "msg_export_saved": "Saved to: {path}",
        "msg_restore_none": "No unfinished download snapshots. Paste a share URL and click \"List Files\" to start.",
        "msg_restore_busy": "A download is in progress. Cancel or wait for it to finish before restoring.",
        "msg_restore_pick_desc": "Found {count} unfinished task(s). Choose one to restore:",
        "restore_item": "{mode} · {title} · {count} file(s) left",
        "msg_restore_ask": "Found {count} unfinished download task(s):\n{preview}\n\nResume and continue downloading? (Re-lists the share and resumes from .part)",
        "msg_restore_skip": "Restore skipped. Unfinished tasks are kept and you will be asked again next time",
        "msg_restore_selected": "Restored {count} previously selected file(s)",
        "status_restoring": "Restoring unfinished task…",
        "msg_restore_ready": "Task restored, resuming download",
        "log_risk_downgrade": "    [Risk] Baidu refused direct URL; concurrency lowered from {old} to {new} with longer backoff",
        "log_risk_captcha": "    [Risk] Baidu requires a security check (errno=-20); lowered to 2 lanes and cooling down {sec}s. Complete the check at pan.baidu.com",
        "log_risk_recover": "    [Risk] Download recovered; concurrency raised to {workers}",
        "status_risk_cooldown": "Baidu risk-control cooldown ({sec}s left) · {workers} lanes",
        "max_workers": "Max connections:",
        "speed_limit": "Speed limit (KB/s, 0 = unlimited):",
        "notify_done": "Notify on completion",
        "prevent_sleep": "Prevent sleep while downloading",
        "limit_unlimited": "Unlimited",
        "limit_value": "Limit {limit} KB/s",
        "log_perf": "    [Settings] Max {workers} connections · {limit}",
        "log_verify_ok": "    [Verified] {info}",
        "log_verify_unver": "    [Unverified] no server digest ({info}); completed by size only",
        "log_verify_fail": "    [Verify failed] {info}; removed corrupted .part and will re-download",
        "msg_notify_done": "Download finished: {ok} succeeded, {fail} failed, {skip} skipped",
        "btn_precheck": "Preflight Check",
        "dlg_precheck_title": "Preflight Report",
        "status_prechecking": "Running preflight (space / link / speed)...",
        "precheck_verdict_ok": "Preflight passed",
        "precheck_verdict_warn": "Preflight passed with caution",
        "precheck_verdict_block": "Preflight blocked",
        "precheck_space": "Space: need {need}, free {free}",
        "precheck_space_low": "Not enough space: need {need}, free {free}",
        "precheck_speed": "Probe: {speed} · ETA {eta}",
        "precheck_speed_unknown": "Probe: speed unavailable",
        "precheck_direct_ok": "Direct link: OK (HTTP {code}, Range {range})",
        "precheck_direct_bad": "Direct link: {msg}",
        "precheck_recommend": "Recommendation: {workers} connection(s)",
        "precheck_auth_guest": "Auth: guest",
        "precheck_auth_login": "Auth: logged-in cookie",
        "precheck_range_yes": "supported",
        "precheck_range_no": "not supported, single-thread fallback",
        "precheck_eta_na": "unknown",
        "precheck_risk_captcha": "Baidu requires a security check",
        "precheck_risk_degrade": "Throttling or risk control detected",
        "log_precheck_done": "    [Preflight] {verdict} · {detail}",
        "btn_report": "Verification Report",
        "dlg_report_title": "Verification Report",
        "msg_report_saved": "Verification report saved: {path}",
        "msg_report_none": "No verification report generated yet",
        "msg_report_done": "Verification report saved to the output folder",
        "log_report_line": "    [Report] Written to: {path}",
        "dlg_heal_title": "Baidu Security Check Wizard",
        "msg_heal_start": "Baidu requires a security check. Complete it in Edge, then click 'Verified' to resume.",
        "btn_heal_done": "Verified, continue",
        "msg_heal_ok": "Security check passed; resuming from .part",
        "msg_heal_fail": "Security check not completed: {reason}",
        "log_heal_start": "    [Heal] Opening Baidu security check wizard...",
        "status_heal_wait": "Waiting for Baidu security check... (click 'Verified' when done)",
        "variant_label": "Edition: {tag}",
        "btn_about": "About & Notice",
        "dlg_about_title": "About & Disclaimer",
        "about_body": (
            "Pan Direct Downloader (MIT Open Source)\n\n"
            "[ANTI-SCAM NOTICE]\n"
            "This tool is permanently free and open source: no membership, no paid edition, no ads, "
            "no embedded promotions, and no third-party relay server.\n"
            "Any copy sold online, gated behind payment, or bundled with ads/promotions is NOT official "
            "— it is an unauthorized repack. Request a refund and report it.\n"
            "The only official source: github.com/oracis/pan-direct-downloader, release asset pan-direct-downloader.exe.\n\n"
            "[DISCLAIMER]\n"
            "1. For personal study, technical exchange, and lawful downloading of files you have the right "
            "to access. Commercial use is prohibited. No bypassing of paid tiers or speed caps.\n"
            "2. This tool does not store, upload, or distribute any file content. It only parses share URLs "
            "you provide and downloads from the official netdisk CDN. Copyright belongs to the original "
            "rights holders; comply with local laws and platform terms.\n"
            "3. Not affiliated with Quark or Baidu. Parsing relies on public share endpoints and may break "
            "at any time; third-party access may trigger rate limits or account restrictions (especially Baidu).\n"
            "4. Login state is stored locally only and never uploaded. Exported aria2c / cURL commands may "
            "contain cookies — do not share them.\n"
            "5. Provided \"as is\", without warranty of any kind. You bear all risks and consequences.\n"
            "Full terms: DISCLAIMER.md in the repository."
        ),
    },
}

# 后端模块（baidu_dl / baidu_login / quark_dl）返回的中文提示 → 英文
BACKEND_REPLACEMENTS = [
    ("取直链失败（errno=-20：百度要求安全验证，请在浏览器登录 pan.baidu.com 完成验证码后重试）",
     "Failed to get direct URL (errno=-20: Baidu requires security verification; sign in to pan.baidu.com in a browser, complete the CAPTCHA and retry)"),
    ("提取码验证失败", "Access code verification failed"),
    ("请检查提取码", "Please check the access code"),
    ("无法从输入中解析出百度分享 ID", "Cannot parse Baidu share ID from the input"),
    ("无法从输入中解析出分享 ID", "Cannot parse share ID from the input"),
    ("分享页解析失败：可能是链接失效或需要登录", "Failed to parse share page: the link may have expired or require login"),
    ("获取分享签名失败", "Failed to get share signature"),
    ("获取 stoken 失败", "Failed to get stoken"),
    ("列目录失败", "Failed to list directory"),
    ("取直链失败", "Failed to get direct URL"),
    ("违规操作，无法下载", "Operation violates policy; download not allowed"),
    ("验证码输入错误，请重试", "Incorrect CAPTCHA, please retry"),
    ("已打开百度登录窗口，请扫码或输入账号密码登录…", "Baidu login window opened. Scan the QR code or enter your credentials..."),
    ("检测到登录成功，正在校验账号…", "Login detected, verifying account..."),
    ("百度登录成功：", "Baidu login succeeded: "),
    ("等待登录：请在弹出的浏览器窗口扫码或输入账号密码…", "Waiting for login: scan the QR code or enter your credentials in the browser window..."),
    ("已关闭登录窗口，未取得登录态", "Login window closed without obtaining credentials"),
    ("登录窗口异常：", "Login window error: "),
    ("等待登录超时（", "Login timed out after "),
    (" 秒）", " seconds)"),
    ("启动登录窗口失败：", "Failed to open login window: "),
    ("登录异常：", "Login error: "),
    ("分享不存在", "share does not exist"),
    ("分享标题：", "Share title: "),
    ("分享者：", "Author: "),
    ("已登录：", "Logged in as: "),
    ("未登录", "Not logged in"),
]

BACKEND_REGEX = [
    (r"共 (\d+) 项", lambda m: f"{m.group(1)} item(s)"),
    (r"已登录 (\S+)", lambda m: f"Logged in as {m.group(1)}"),
]


def normalize_lang(value) -> str:
    """把 zh-CN / en_US / 中文 / English 等归一到 zh 或 en；不认识返回空串。"""
    if not value:
        return ""
    v = str(value).strip().lower()
    if v in ("zh", "cn", "zh-cn", "zh_cn", "zh-tw", "zh-tw", "chinese", "中文", "简体中文"):
        return "zh"
    if v in ("en", "us", "en-us", "en_us", "en-gb", "english", "英文", "英语"):
        return "en"
    return ""


def detect_lang() -> str:
    env = normalize_lang(os.environ.get("PAN_DL_LANG"))
    if env:
        return env
    try:
        with open(PREF_PATH, "r", encoding="utf-8") as f:
            saved = normalize_lang(json.load(f).get("lang"))
        if saved:
            return saved
    except Exception:
        pass
    if os.name == "nt":
        try:
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            primary = lid & 0xFF
            if primary == 0x04:
                return "zh"
            if primary == 0x09:
                return "en"
        except Exception:
            pass
    loc = (locale.getdefaultlocale()[0] or "").lower()
    if loc.startswith("zh"):
        return "zh"
    if loc.startswith("en"):
        return "en"
    return DEFAULT_LANG


def save_lang(lang: str) -> None:
    code = normalize_lang(lang) or DEFAULT_LANG
    try:
        os.makedirs(os.path.dirname(PREF_PATH), exist_ok=True)
        with open(PREF_PATH, "w", encoding="utf-8") as f:
            json.dump({"lang": code}, f)
    except Exception:
        pass


class Translator:
    def __init__(self, lang: str = None):
        self.lang = normalize_lang(lang) or detect_lang()

    def set_lang(self, lang: str) -> None:
        self.lang = normalize_lang(lang) or DEFAULT_LANG

    @property
    def ui_font(self) -> str:
        return "Segoe UI" if self.lang == "en" else "Microsoft YaHei UI"

    def t(self, key: str, **kwargs) -> str:
        text = STRINGS.get(self.lang, {}).get(key)
        if text is None:
            text = STRINGS["zh"].get(key, key)
        return text.format(**kwargs) if kwargs else text

    def backend(self, msg: str) -> str:
        """把后端模块返回的中文诊断信息转成英文（en 模式）；zh 模式原样返回。"""
        if self.lang != "en" or not msg:
            return msg
        out = str(msg)
        for zh, en in BACKEND_REPLACEMENTS:
            if zh in out:
                out = out.replace(zh, en)
        out = (out.replace("（", " (").replace("）", ")")
                  .replace("：", ": ").replace("，", ", "))
        for pattern, repl in BACKEND_REGEX:
            out = re.sub(pattern, repl, out)
        return out
