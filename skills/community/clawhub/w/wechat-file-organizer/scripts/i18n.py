#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
i18n — 微信文件整理助手的语言包（简体中文 / English）

用法：
    import i18n
    i18n.set_lang("en")
    i18n.t("app_title")

新增语言的步骤：
1. 在 LANGS 里加语言代码，在 LANG_NAMES 里加显示名；
2. 给 STRINGS 里每个词条补上该语言的译文（缺失时自动回退到 zh）。

设计原则：
- 零第三方依赖，仅标准库，方便 PyInstaller 打包；
- 只翻译「给人看」的文本，磁盘上的内部标识一律用 ASCII key；
- 语言可在运行时切换（GUI 会重建界面），无需重启。
"""
import locale
import os
import sys

# 支持的语言（顺序即界面下拉框顺序）
LANGS = ["zh", "en"]
LANG_NAMES = {"zh": "简体中文", "en": "English"}

# 语言代码别名归一化
_ALIASES = {
    "zh": "zh", "zh_cn": "zh", "zh-hans": "zh", "zh-hans-cn": "zh",
    "zh_cn.utf8": "zh", "chinese": "zh", "cn": "zh", "中文": "zh",
    "en": "en", "en_us": "en", "en-us": "en", "en_gb": "en", "en-gb": "en",
    "en_us.utf8": "en", "english": "en",
}

_current = "zh"

# ---------------------------------------------------------------------------
# 分类：内部 key -> 扩展名（key 不随语言变化，显示名走 cat_name）
# ---------------------------------------------------------------------------
CATEGORY_ORDER = [
    "documents", "images", "archives", "videos", "audio", "others",
    "encrypted",
]

# ---------------------------------------------------------------------------
# 整理方式 / 时间范围 / 大小筛选：内部 key 列表
# ---------------------------------------------------------------------------
SCHEME_KEYS = [
    "type", "month", "year", "type-month", "type-year", "year-month",
    "type-year-month",
]
TIME_KEYS = ["all", "d7", "d30", "d90", "year", "custom"]
SIZE_KEYS = ["all", "mb1", "mb10", "mb100", "custom"]

# 旧版本配置里保存过的中文值 -> 新 ASCII key（读取老配置时自动迁移）
CATEGORY_MIGRATION = {
    "文档": "documents", "图片": "images", "压缩包": "archives",
    "视频": "videos", "音频": "audio", "其他": "others",
    "微信加密文件": "encrypted",
}
SCHEME_MIGRATION = {
    "按文件类型": "type", "按月份": "month", "按年份": "year",
    "按类型+月份": "type-month", "按类型+年份": "type-year",
    "按年份+月份": "year-month", "按类型+年份+月份": "type-year-month",
    "type": "type", "month": "month", "year": "year",
    "type-month": "type-month", "type-year": "type-year",
    "year-month": "year-month", "type-year-month": "type-year-month",
}
TIME_MIGRATION = {
    "全部": "all", "最近7天": "d7", "最近30天": "d30", "最近90天": "d90",
    "今年": "year", "自定义": "custom",
}
SIZE_MIGRATION = {
    "全部": "all", "≥1MB": "mb1", "≥10MB": "mb10", "≥100MB": "mb100",
    "自定义(MB)": "custom",
}

# ---------------------------------------------------------------------------
# 词条表：key -> {lang: text}
# ---------------------------------------------------------------------------
STRINGS = {
    # ---------------- 应用 / 顶部 ----------------
    "app_title": {
        "zh": "微信文件整理助手",
        "en": "WeChat File Organizer",
    },
    "app_subtitle": {
        "zh": "帮你把微信里收到的文件，按类型分好类，整理到桌面文件夹（微信里的原文件不会被改动）",
        "en": "Sort the files you received on WeChat by type into a folder on your Desktop "
              "(your originals in WeChat are never modified)",
    },
    "language": {"zh": "语言", "en": "Language"},
    "view.wizard": {"zh": "整理向导", "en": "Organize wizard"},
    "view.manager": {"zh": "文档管理", "en": "Document manager"},
    "tk_missing": {
        "zh": "本程序需要 Tkinter 图形库（Python 标准库自带，正常情况下已包含）。",
        "en": "This program requires Tkinter (bundled with the standard Python "
              "distribution).",
    },

    # ---------------- 类别 ----------------
    "cat.documents": {"zh": "文档", "en": "Documents"},
    "cat.images": {"zh": "图片", "en": "Images"},
    "cat.archives": {"zh": "压缩包", "en": "Archives"},
    "cat.videos": {"zh": "视频", "en": "Videos"},
    "cat.audio": {"zh": "音频", "en": "Audio"},
    "cat.others": {"zh": "其他", "en": "Other"},
    "cat.encrypted": {"zh": "微信加密文件", "en": "Encrypted WeChat Files"},

    # ---------------- 整理方式 ----------------
    "scheme.type": {"zh": "按文件类型", "en": "By file type"},
    "scheme.month": {"zh": "按月份", "en": "By month"},
    "scheme.year": {"zh": "按年份", "en": "By year"},
    "scheme.type-month": {"zh": "按类型+月份", "en": "By type + month"},
    "scheme.type-year": {"zh": "按类型+年份", "en": "By type + year"},
    "scheme.year-month": {"zh": "按年份+月份", "en": "By year + month"},
    "scheme.type-year-month": {"zh": "按类型+年份+月份", "en": "By type + year + month"},

    # ---------------- 时间范围 ----------------
    "time.all": {"zh": "全部", "en": "All"},
    "time.d7": {"zh": "最近7天", "en": "Last 7 days"},
    "time.d30": {"zh": "最近30天", "en": "Last 30 days"},
    "time.d90": {"zh": "最近90天", "en": "Last 90 days"},
    "time.year": {"zh": "今年", "en": "This year"},
    "time.custom": {"zh": "自定义", "en": "Custom"},

    # ---------------- 大小筛选 ----------------
    "size.all": {"zh": "全部", "en": "All"},
    "size.mb1": {"zh": "≥1MB", "en": "≥1MB"},
    "size.mb10": {"zh": "≥10MB", "en": "≥10MB"},
    "size.mb100": {"zh": "≥100MB", "en": "≥100MB"},
    "size.custom": {"zh": "自定义(MB)", "en": "Custom (MB)"},

    # ---------------- 通用 ----------------
    "unknown": {"zh": "未知", "en": "Unknown"},
    "list_sep": {"zh": "、", "en": ", "},
    "err.title": {"zh": "错误", "en": "Error"},
    "warn.title": {"zh": "提示", "en": "Notice"},
    "done.title": {"zh": "完成", "en": "Done"},
    "partial.title": {"zh": "部分完成", "en": "Partially completed"},
    "btn.close": {"zh": "关闭", "en": "Close"},

    # ---------------- 目录 / 文件名 ----------------
    "output.folder": {"zh": "微信文件整理", "en": "WeChat Files Organized"},
    "manifest.name": {"zh": "整理清单.csv", "en": "organize-manifest.csv"},
    "manifest.col_name": {"zh": "文件名", "en": "Name"},
    "manifest.col_cat": {"zh": "类别", "en": "Category"},
    "manifest.col_account": {"zh": "微信账号", "en": "Account"},
    "manifest.col_size": {"zh": "大小", "en": "Size"},
    "manifest.col_src": {"zh": "原始路径", "en": "Original path"},
    "manifest.col_dst": {"zh": "整理后路径", "en": "Organized path"},

    # ---------------- ① 选择微信文件夹 ----------------
    "step1.title": {
        "zh": "① 选择微信文件所在的文件夹",
        "en": "① Choose the folder that holds your WeChat files",
    },
    "src.label": {"zh": "微信文件夹：", "en": "WeChat folder:"},
    "src.browse": {"zh": "换个文件夹", "en": "Change folder"},
    "src.not_found": {
        "zh": "未自动找到微信文件夹，请点「换个文件夹」手动选择",
        "en": "Couldn't find your WeChat folder automatically — click "
              "\"Change folder\" to pick it manually",
    },
    "step1.rescan": {"zh": "重新扫描", "en": "Rescan"},
    "dialog.src_title": {
        "zh": "选择微信文件目录", "en": "Select your WeChat files folder",
    },
    "dialog.dest_title": {
        "zh": "选择归类输出目录", "en": "Select the output folder",
    },

    # ---------------- ② 文件类型 ----------------
    "step2.title": {
        "zh": "② 选择要整理的文件类型（默认全部）",
        "en": "② Choose which file types to organize (all by default)",
    },
    "step2.enc_hint": {
        "zh": "（微信收藏/附件，已被加密，复制后无法直接打开；勾选后可在文件清单右键查看说明）",
        "en": "(Saved items / attachments — encrypted by WeChat, so copies can't be "
              "opened directly; right-click a file in the list for details)",
    },
    "adv.title": {
        "zh": "高级选项（整理方式 / 去重 / 扫描范围 / 筛选）",
        "en": "Advanced options (method / dedupe / scan scope / filters)",
    },
    "adv.scheme": {"zh": "整理方式：", "en": "Method:"},
    "adv.dedupe": {
        "zh": "去重（相同内容只保留一份）",
        "en": "Deduplicate (keep one copy of identical files)",
    },
    "adv.scan_scope": {"zh": "扫描范围：", "en": "Scan scope:"},
    "adv.scan_received": {
        "zh": "只整理微信收到的文件",
        "en": "Only files received on WeChat",
    },
    "adv.scan_whole": {
        "zh": "扫描整个文件夹（适合新版微信）",
        "en": "Scan the whole folder (for newer WeChat)",
    },
    "adv.merge": {
        "zh": "合并扫描其他微信账号（多账号时有用）",
        "en": "Also scan other WeChat accounts",
    },
    "adv.time_range": {"zh": "时间范围：", "en": "Modified:"},
    "adv.time_from": {"zh": "起：", "en": "From:"},
    "adv.time_to": {"zh": "止：", "en": "To:"},
    "adv.time_hint": {
        "zh": "（自定义时填 YYYY-MM-DD）", "en": "(YYYY-MM-DD when Custom)",
    },
    "adv.size": {"zh": "文件大小：", "en": "File size:"},
    "adv.size_min": {"zh": "最小(MB)：", "en": "Min (MB):"},
    "adv.size_hint": {
        "zh": "（选「自定义(MB)」时可用）",
        "en": "(enabled when \"Custom (MB)\" is selected)",
    },

    # ---------------- ③ 预览并整理 ----------------
    "step3.title": {"zh": "③ 预览并整理", "en": "③ Preview and organize"},
    "preview.empty": {
        "zh": "（请先扫描微信文件夹）",
        "en": "(Please scan your WeChat folder first)",
    },
    "preview.count": {
        "zh": "将整理 %d 个文件，共 %s（已按你勾选的类型）",
        "en": "%d files will be organized, %s in total (based on your selection)",
    },
    "files.title": {"zh": "查看文件清单", "en": "File list"},
    "files.title_count": {
        "zh": "查看文件清单（%d 个）", "en": "File list (%d)",
    },
    "tab.original": {"zh": "原始文件", "en": "Originals"},
    "tab.copies": {"zh": "归类副本", "en": "Copies"},
    "col.name": {"zh": "文件名", "en": "Name"},
    "col.cat": {"zh": "类别", "en": "Category"},
    "col.acct": {"zh": "微信账号", "en": "Account"},
    "col.size": {"zh": "大小", "en": "Size"},
    "col.mtime": {"zh": "修改时间", "en": "Modified"},
    "col.status": {"zh": "状态", "en": "Status"},
    "col.src": {"zh": "原始文件路径", "en": "Original path"},
    "status.organized": {"zh": "已归类", "en": "Copied"},
    "status.pending": {"zh": "待归类", "en": "Pending"},
    "enc.suffix": {"zh": "%s（微信加密）", "en": "%s (encrypted)"},

    "thumb.title": {"zh": "图片预览", "en": "Image preview"},
    "thumb.hint": {
        "zh": "选中一个图片文件，这里会显示缩略图；双击可看大图。",
        "en": "Select an image to see its thumbnail here; double-click to view "
              "it full size.",
    },
    "thumb.no_pillow": {
        "zh": "未检测到图片解码库（Pillow），缩略图预览不可用；双击图片仍可用系统默认程序打开。",
        "en": "Image library (Pillow) not found — thumbnail preview unavailable. "
              "You can still double-click an image to open it with the default app.",
    },
    "thumb.placeholder": {"zh": "缩略图", "en": "Thumbnail"},
    "thumb.gone": {
        "zh": "文件不存在（可能已被清理）。",
        "en": "File not found (it may have been cleaned up).",
    },
    "thumb.encrypted": {
        "zh": "这是微信加密文件，无法预览。\n请到微信里「另存为」后再查看。",
        "en": "This is an encrypted WeChat file — no preview available.\n"
              "Use \"Save as\" in WeChat first, then try again.",
    },
    "thumb.not_image": {
        "zh": "这是「%s」文件，没有缩略图。\n双击可用系统默认程序打开。",
        "en": "This is a \"%s\" file — no thumbnail.\n"
              "Double-click to open it with the default app.",
    },
    "thumb.too_big": {
        "zh": "图片太大（%s），跳过缩略图。\n双击可用系统默认程序打开。",
        "en": "Image too large (%s) — thumbnail skipped.\n"
              "Double-click to open it with the default app.",
    },
    "thumb.decode_fail": {
        "zh": "这个图片无法解码预览。\n双击试试用系统默认程序打开。",
        "en": "Can't decode this image.\n"
              "Try double-clicking to open it with the default app.",
    },
    "thumb.info": {
        "zh": "%s\n原始尺寸: %d × %d\n大小: %s\n修改时间: %s",
        "en": "%s\nDimensions: %d × %d\nSize: %s\nModified: %s",
    },
    "preview.win_title": {"zh": "预览: ", "en": "Preview: "},
    "preview.info": {"zh": "%d × %d　%s", "en": "%d × %d   %s"},
    "btn.open_system": {
        "zh": "用系统程序打开", "en": "Open with default app",
    },
    "btn.open_folder": {"zh": "打开所在文件夹", "en": "Open containing folder"},

    "organize.btn": {"zh": "开始整理", "en": "Organize Now"},
    "organize.clean_check": {
        "zh": "整理后顺便清理微信原文件（移入回收站，可恢复）",
        "en": "Also clean up the WeChat originals afterwards "
              "(moved to the Recycle Bin — recoverable)",
    },
    "organize.footnote": {
        "zh": "整理结果会保存到桌面上的「微信文件整理」文件夹；不勾选上面的清理，微信原文件就保持不变。",
        "en": "Results go to the \"WeChat Files Organized\" folder on your Desktop. "
              "Unless you tick the cleanup option above, your WeChat originals "
              "stay untouched.",
    },
    "btn.open_dest": {"zh": "打开整理好的文件夹", "en": "Open organized folder"},
    "btn.clear": {"zh": "清空整理结果", "en": "Clear results"},
    "btn.clean_orig": {
        "zh": "清理微信原文件（回收站）",
        "en": "Clean up WeChat originals (Recycle Bin)",
    },
    "btn.find_dup": {
        "zh": "查找重复文件（清理微信里重复占空间的）",
        "en": "Find duplicate files (free up space)",
    },
    "log.title": {"zh": "查看运行日志", "en": "Activity log"},

    # ---------------- 状态栏 ----------------
    "status.ready": {"zh": "就绪", "en": "Ready"},
    "status.scanning": {"zh": "正在扫描...", "en": "Scanning..."},
    "status.no_files": {"zh": "未发现可归类的文件", "en": "No files to organize"},
    "status.scan_done": {
        "zh": "扫描完成，可整理", "en": "Scan complete — ready to organize",
    },
    "status.organizing": {"zh": "正在整理...", "en": "Organizing..."},
    "status.organize_done": {"zh": "整理完成", "en": "Done"},
    "status.find_dup": {
        "zh": "正在查找重复文件...", "en": "Searching for duplicates...",
    },
    "status.no_dup": {"zh": "未发现重复文件", "en": "No duplicates found"},
    "status.dup_found": {
        "zh": "发现 %d 组重复文件", "en": "%d duplicate groups found",
    },
    "status.dup_cleaned": {
        "zh": "已清理 %d 个重复文件，释放 %s",
        "en": "Cleaned up %d duplicate files, freed %s",
    },
    "status.path_copied": {
        "zh": "已复制文件路径到剪贴板",
        "en": "File path copied to the clipboard",
    },
    "status.del_copy": {"zh": "已删除一个归类副本", "en": "One copy deleted"},
    "status.del_orig_one": {
        "zh": "已清理 1 个原始文件（回收站）",
        "en": "Cleaned up 1 original (Recycle Bin)",
    },
    "status.cleared": {
        "zh": "已清空整理结果（%d 个文件）",
        "en": "Results cleared (%d files)",
    },
    "status.cleaning": {
        "zh": "正在清理原始文件（回收站）...",
        "en": "Cleaning up originals (Recycle Bin)...",
    },
    "status.clean_done": {
        "zh": "原始文件清理完成，释放 %s",
        "en": "Originals cleaned up, freed %s",
    },

    # ---------------- 提示 / 确认 ----------------
    "msg.select_source": {
        "zh": "请先选择有效的微信文件目录。",
        "en": "Please select a valid WeChat files folder first.",
    },
    "msg.select_dest": {
        "zh": "请先选择输出目录。", "en": "Please choose an output folder first.",
    },
    "msg.no_category": {
        "zh": "没有勾选任何类别，无法整理。",
        "en": "No file type is selected — nothing to organize.",
    },
    "msg.file_missing": {
        "zh": "文件不存在：\n", "en": "File not found:\n",
    },
    "msg.dest_not_ready": {
        "zh": "输出文件夹尚不存在，请先「开始整理」。",
        "en": "The output folder doesn't exist yet — run \"Organize Now\" first.",
    },

    "confirm.organize_title": {"zh": "确认整理", "en": "Confirm organizing"},
    "confirm.organize_copy": {
        "zh": "即将把 %d 个文件（已勾选类别）复制到:\n%s\n\n"
              "微信里的原文件不会被删除或移动（仅复制）。\n是否继续？",
        "en": "About to copy %d files (the types you selected) to:\n%s\n\n"
              "Your originals in WeChat will not be deleted or moved "
              "(copy only).\nContinue?",
    },
    "confirm.organize_clean": {
        "zh": "即将把 %d 个文件（已勾选类别）复制到:\n%s\n\n"
              "整理完成后，会把【已成功复制的】微信原始文件移入回收站"
              "（可在回收站恢复），释放微信占用的空间。\n是否继续？",
        "en": "About to copy %d files (the types you selected) to:\n%s\n\n"
              "Afterwards, the WeChat originals that were copied successfully "
              "will be moved to the Recycle Bin (recoverable) to free up space.\n"
              "Continue?",
    },
    "msg.organized": {
        "zh": "已复制 %d 个文件到:\n%s",
        "en": "Copied %d files to:\n%s",
    },
    "msg.cleaned_append": {
        "zh": "\n\n已清理 %d 个微信原始文件（回收站）\n释放空间 %s",
        "en": "\n\nCleaned up %d WeChat originals (Recycle Bin)\nFreed %s",
    },

    # ---------------- 扫描日志 ----------------
    "log.start_scan": {"zh": "开始扫描: ", "en": "Start scanning: "},
    "log.auto_compat": {
        "zh": "[INFO] 未检测到传统 FileStorage/File 结构，已自动启用兼容模式（递归扫描）。",
        "en": "[INFO] Classic FileStorage/File layout not found — compatibility "
              "mode (recursive scan) enabled automatically.",
    },
    "log.merge_on": {
        "zh": "[INFO] 多账号合并扫描已开启，共 %d 个微信目录：",
        "en": "[INFO] Merged multi-account scan enabled, %d WeChat folders in "
              "total:",
    },
    "log.merge_off": {
        "zh": "[INFO] 未发现其他微信账号目录，只扫描当前选择的文件夹。",
        "en": "[INFO] No other WeChat accounts found — scanning the selected "
              "folder only.",
    },
    "log.scan_mode": {"zh": "[INFO] 扫描模式：%s", "en": "[INFO] Scan mode: %s"},
    "mode.whole": {"zh": "扫描整个文件夹", "en": "Whole folder"},
    "mode.received": {
        "zh": "只整理微信收到的文件", "en": "Received files only",
    },
    "log.per_root": {
        "zh": "[INFO]   %s -> %d 个文件", "en": "[INFO]   %s -> %d files",
    },
    "log.skip_no_files": {
        "zh": "[SKIP] 未发现可归类的文件。",
        "en": "[SKIP] No files to organize.",
    },
    "log.scan_stats": {
        "zh": "[INFO] 扫描统计：原始命中 %d → 时间筛选后 %d → 大小筛选后 %d",
        "en": "[INFO] Scan stats: %d raw hits -> %d after date filter -> "
              "%d after size filter",
    },
    "log.hint": {"zh": "提示：%s", "en": "Hint: %s"},
    "log.hint_compat": {
        "zh": "      如果微信文件在新版自定义目录，请展开「高级选项」选择「扫描整个文件夹」。",
        "en": "      If your files live in a newer custom folder, open "
              "\"Advanced options\" and choose \"Scan the whole folder\".",
    },
    "log.cur_dir": {
        "zh": "      当前扫描目录：%s", "en": "      Current folder: %s",
    },
    "log.scan_done": {
        "zh": "扫描完成: 共 %d 个文件，总大小 %s",
        "en": "Scan complete: %d files, %s in total",
    },
    "log.by_account": {"zh": "按微信账号: ", "en": "By account: "},
    "log.by_cat": {"zh": "按类型: ", "en": "By type: "},
    "log.account_entry": {"zh": "%s %d", "en": "%s %d"},
    "log.cat_entry": {"zh": "%s %d", "en": "%s %d"},
    "log.dup_found": {
        "zh": "发现重复文件 %d 个，去重可节省 %s（勾选「去重」后归类会跳过重复项）",
        "en": "Found %d duplicate files — dedupe would save %s "
              "(tick \"Deduplicate\" to skip them while organizing)",
    },
    "log.enc_found": {
        "zh": "另检测到 %d 个微信加密文件（收藏/附件），已被微信私有加密存储，"
              "原文件名与内容均无法直接读取；如需备份请在「②」勾选「微信加密文件」"
              "（复制后可能无法直接打开）。",
        "en": "Also found %d encrypted WeChat files (saved items / attachments). "
              "They are encrypted by WeChat, so neither name nor content can be "
              "read directly. To back them up, tick \"Encrypted WeChat Files\" "
              "in step ② (copies may not open).",
    },
    "log.preview_ready": {
        "zh": "预览就绪。点击「开始整理」将勾选类别复制到输出目录（源文件不动）。",
        "en": "Preview ready. Click \"Organize Now\" to copy the selected types "
              "to the output folder (originals stay put).",
    },
    "log.merged_accounts": {
        "zh": "已合并扫描 %d 个微信账号：%s（文件清单里可看到每个文件属于哪个账号）",
        "en": "Merged %d WeChat accounts: %s "
              "(the file list shows which account each file belongs to)",
    },

    "empty.preview": {
        "zh": "没有发现可以整理的文件（%s）",
        "en": "No files found to organize (%s)",
    },
    "empty.detail_none": {
        "zh": "该目录下没找到可整理的非系统文件。",
        "en": "No non-system files found in that folder.",
    },
    "empty.detail_time": {
        "zh": "时间筛选把文件都排除了，试试把时间范围改成「全部」。",
        "en": "The date filter excluded everything — try setting it back to "
              "\"All\".",
    },
    "empty.detail_size": {
        "zh": "大小筛选把文件都排除了，试试把文件大小改成「全部」。",
        "en": "The size filter excluded everything — try setting it back to "
              "\"All\".",
    },
    "empty.detail_ext": {
        "zh": "文件可能被微信系统扩展名过滤。",
        "en": "The files may have been filtered out as WeChat system files.",
    },

    # ---------------- 加密文件说明 ----------------
    "enc.dialog_title": {
        "zh": "关于「微信加密文件」", "en": "About \"Encrypted WeChat Files\"",
    },
    "enc.what_title": {
        "zh": "这是什么文件？", "en": "What is this file?",
    },
    "enc.body": {
        "zh": "这是微信的「加密存储」文件，不是普通文件：\n\n"
              "· 文件名被替换成一串哈希，看不到原来的名字\n"
              "· 文件内容被微信私有加密，双击、复制出来都打不开\n\n"
              "为什么工具还会把它列出来？\n"
              "只是为了让你「看到」微信里存了哪些文件，方便你判断。\n\n"
              "想真正使用这些文件，正确做法：\n"
              "1. 打开电脑版微信 → 文件管理 / 聊天记录\n"
              "2. 找到对应文件，右键 → 「另存为」到桌面或普通文件夹\n"
              "3. 微信会自动解密并还原文件名\n"
              "4. 另存出来的文件，再用本工具整理即可\n\n"
              "也可以先「复制文件路径」，去微信里对照定位。",
        "en": "This is a file in WeChat's private encrypted storage, not an "
              "ordinary file:\n\n"
              "- Its name was replaced by a hash, so the original name is gone\n"
              "- Its content is encrypted by WeChat, so it won't open even "
              "after copying it out\n\n"
              "Why does this tool still list it?\n"
              "Only so you can see what WeChat is storing and decide for "
              "yourself.\n\n"
              "To actually use these files, do this instead:\n"
              "1. Open WeChat on your computer -> Files / Chat history\n"
              "2. Find the file, right-click -> \"Save as\" to your Desktop or "
              "any normal folder\n"
              "3. WeChat decrypts it and restores the original name\n"
              "4. Organize the saved copy with this tool\n\n"
              "You can also \"Copy file path\" first and locate it in WeChat.",
    },

    # ---------------- 归类日志 ----------------
    "log.start_organize": {"zh": "开始整理到: ", "en": "Organizing into: "},
    "log.copy_failed": {"zh": "[WARN] 复制失败: ", "en": "[WARN] Copy failed: "},
    "log.verify_failed": {
        "zh": "[WARN] 副本校验未通过（已丢弃，不影响源文件）: ",
        "en": "[WARN] Copy failed verification (discarded, original untouched): ",
    },
    "log.manifest_ok": {
        "zh": "[INFO] 已生成整理清单: ", "en": "[INFO] Manifest written: ",
    },
    "log.manifest_fail": {
        "zh": "[WARN] 写入整理清单失败: ", "en": "[WARN] Failed to write manifest: ",
    },
    "log.dup_skipped": {
        "zh": "      去重跳过 %d 个重复文件",
        "en": "      %d duplicate files skipped by dedupe",
    },
    "log.cat_skipped": {
        "zh": "      因未勾选类别跳过 %d 个文件",
        "en": "      %d files skipped (type not selected)",
    },
    "log.verify_n": {
        "zh": "      %d 个文件副本校验未通过，已丢弃（源文件未受影响）",
        "en": "      %d copies failed verification and were discarded "
              "(originals untouched)",
    },
    "log.organize_done": {
        "zh": "[OK] 已整理完成，复制 %d 个文件到: %s",
        "en": "[OK] Done — copied %d files to: %s",
    },
    "log.cleaned": {
        "zh": "[OK] 已清理 %d 个微信原始文件（回收站），释放空间 %s",
        "en": "[OK] Cleaned up %d WeChat originals (Recycle Bin), freed %s",
    },
    "log.clean_failed": {
        "zh": "[WARN] 清理原始文件失败: ",
        "en": "[WARN] Failed to clean up original: ",
    },
    "log.open_dest_fail": {
        "zh": "[WARN] 无法自动打开输出文件夹: ",
        "en": "[WARN] Couldn't open the output folder automatically: ",
    },
    "log.preview_fail": {
        "zh": "[WARN] 无法打开预览: ", "en": "[WARN] Couldn't open preview: ",
    },
    "log.open_fail": {
        "zh": "[WARN] 无法用系统程序打开: ",
        "en": "[WARN] Couldn't open with the default app: ",
    },
    "log.open_folder_fail": {
        "zh": "[WARN] 无法打开所在文件夹: ",
        "en": "[WARN] Couldn't open the containing folder: ",
    },
    "log.copy_path_fail": {
        "zh": "[WARN] 复制路径失败: ", "en": "[WARN] Couldn't copy the path: ",
    },
    "log.del_fail": {"zh": "[WARN] 删除失败: ", "en": "[WARN] Delete failed: "},

    # ---------------- 右键菜单 ----------------
    "menu.what_is": {
        "zh": "这是什么？如何正确打开",
        "en": "What is this? How do I open it",
    },
    "menu.open": {"zh": "打开 / 预览", "en": "Open / Preview"},
    "menu.open_folder": {"zh": "打开所在文件夹", "en": "Open containing folder"},
    "menu.copy_path": {"zh": "复制文件路径", "en": "Copy file path"},
    "menu.del_copy": {"zh": "删除此归类副本", "en": "Delete this copy"},
    "menu.del_original": {
        "zh": "删除此原始文件（回收站）",
        "en": "Delete this original (Recycle Bin)",
    },

    # ---------------- 删除归类副本 ----------------
    "msg.select_copy": {
        "zh": "请先选择要删除的归类副本。",
        "en": "Please select the copy you want to delete.",
    },
    "msg.copy_gone": {
        "zh": "该归类副本已不存在。", "en": "That copy no longer exists.",
    },
    "del_copy.title": {"zh": "删除归类副本", "en": "Delete copy"},
    "del_copy.confirm": {
        "zh": "将删除输出目录中的副本（不影响微信源文件）:\n%s\n\n是否继续？",
        "en": "This deletes the copy in the output folder (your WeChat original "
              "is unaffected):\n%s\n\nContinue?",
    },
    "log.del_copy": {"zh": "[DEL] 已删除归类副本: ", "en": "[DEL] Deleted copy: "},

    # ---------------- 清空整理结果 ----------------
    "msg.dest_missing": {
        "zh": "输出文件夹不存在或尚未整理。",
        "en": "The output folder doesn't exist or nothing has been organized yet.",
    },
    "msg.dest_empty": {
        "zh": "输出文件夹为空，无需清理。",
        "en": "The output folder is already empty — nothing to clear.",
    },
    "clear.title": {
        "zh": "确认清空整理结果", "en": "Confirm clearing results",
    },
    "clear.confirm": {
        "zh": "将删除以下文件夹内的全部 %d 个文件（仅输出目录，不影响微信源文件）:"
              "\n%s\n\n此操作不可恢复！是否继续？",
        "en": "This permanently deletes all %d files in:\n%s\n"
              "(output folder only — your WeChat originals are unaffected)\n\n"
              "This cannot be undone! Continue?",
    },
    "log.cleared": {
        "zh": "[DEL] 已清空整理结果，删除 %d 个文件: %s",
        "en": "[DEL] Results cleared — deleted %d files: %s",
    },
    "msg.cleared": {
        "zh": "已删除 %d 个归类副本文件。",
        "en": "Deleted %d organized copies.",
    },

    # ---------------- 重复文件 ----------------
    "log.dup_start": {
        "zh": "[INFO] 开始查找重复文件（扫描整个文件夹，文件多时可能稍慢）...",
        "en": "[INFO] Looking for duplicates (scans the whole folder, may take "
              "a while)...",
    },
    "log.dup_none": {
        "zh": "[OK] 重复查找完成：扫描 %d 个文件，未发现重复。",
        "en": "[OK] Duplicate scan finished: %d files checked, no duplicates.",
    },
    "dup.title": {"zh": "查找重复文件", "en": "Find duplicates"},
    "dup.none_msg": {
        "zh": "扫描 %d 个文件，未发现重复。",
        "en": "Scanned %d files — no duplicates found.",
    },
    "log.dup_done": {
        "zh": "[OK] 重复查找完成：%d 组重复（%d 个文件），最多可释放约 %s",
        "en": "[OK] Duplicate scan finished: %d groups (%d files), up to %s "
              "reclaimable",
    },
    "dup.win_title": {
        "zh": "重复文件查找结果", "en": "Duplicate files",
    },
    "dup.head": {
        "zh": "发现 %d 组重复文件，勾选后可释放约 %s",
        "en": "%d duplicate groups found — selecting them frees about %s",
    },
    "dup.sub": {
        "zh": "每组默认保留一个（标 ● 保留），其余默认勾选删除；删除是移入回收站，可恢复。",
        "en": "One file per group is kept (marked ● Keep); the rest are "
              "pre-selected for deletion. Deleting moves files to the Recycle "
              "Bin, so it's recoverable.",
    },
    "dup.group": {
        "zh": "重复组 %d：每个 %s，共 %d 个",
        "en": "Group %d: %s each, %d files",
    },
    "dup.keep": {"zh": "● 保留", "en": "● Keep"},
    "dup.del": {"zh": "删除", "en": "Delete"},
    "dup.btn": {
        "zh": "删除勾选的重复文件（回收站）",
        "en": "Delete selected duplicates (Recycle Bin)",
    },
    "msg.no_dup_selected": {
        "zh": "没有勾选要删除的文件。",
        "en": "No files are selected for deletion.",
    },
    "dup.confirm_title": {
        "zh": "确认删除（回收站）", "en": "Confirm deletion (Recycle Bin)",
    },
    "dup.confirm": {
        "zh": "将把 %d 个重复文件移入回收站（可恢复）。\n是否继续？",
        "en": "%d duplicate files will be moved to the Recycle Bin "
              "(recoverable).\nContinue?",
    },
    "log.dup_cleaned": {
        "zh": "[OK] 重复清理：%d / %d 个移入回收站，释放空间 %s",
        "en": "[OK] Duplicate cleanup: %d / %d moved to the Recycle Bin, "
              "freed %s",
    },
    "log.dup_del_fail": {
        "zh": "[WARN] 删除重复文件失败: ",
        "en": "[WARN] Failed to delete duplicate: ",
    },
    "dup.partial": {
        "zh": "已清理 %d 个重复文件，释放 %s，%d 个失败（详见日志）。",
        "en": "Cleaned up %d duplicates, freed %s; %d failed "
              "(see the activity log).",
    },
    "dup.done": {
        "zh": "已清理 %d 个重复文件，释放空间 %s。",
        "en": "Cleaned up %d duplicates, freed %s.",
    },

    # ---------------- 清理原始文件 ----------------
    "msg.orig_gone": {
        "zh": "原始文件已不存在：\n", "en": "Original file no longer exists:\n",
    },
    "del_orig.has_copy": {
        "zh": "将把微信【原始文件】移入回收站（可在回收站恢复），输出目录中的副本会保留："
              "\n%s\n\n大小：%s\n\n是否继续？",
        "en": "This WeChat original will be moved to the Recycle Bin "
              "(recoverable); the copy in the output folder is kept:\n%s\n\n"
              "Size: %s\n\nContinue?",
    },
    "del_orig.no_copy": {
        "zh": "【注意】该文件尚未整理（没有输出目录副本）。\n"
              "仍要把微信【原始文件】移入回收站（可在回收站恢复）：\n%s\n\n"
              "大小：%s\n\n是否继续？",
        "en": "[Warning] This file hasn't been organized yet (no copy in the "
              "output folder).\nStill move the WeChat original to the Recycle "
              "Bin (recoverable)?\n%s\n\nSize: %s\n\nContinue?",
    },
    "del_orig.title": {
        "zh": "删除原始文件（回收站）", "en": "Delete original (Recycle Bin)",
    },
    "log.del_orig": {
        "zh": "[DEL-ORIG] 已移入回收站: ",
        "en": "[DEL-ORIG] Moved to the Recycle Bin: ",
    },
    "log.del_orig_fail": {
        "zh": "[WARN] 删除原始文件失败: ",
        "en": "[WARN] Failed to delete original: ",
    },
    "msg.no_orig": {
        "zh": "当前没有可清理的原始文件。",
        "en": "There are no originals to clean up right now.",
    },
    "clean_orig.with_copy": {
        "zh": "即将把 %d 个微信【原始文件】移入回收站（可在回收站里恢复），\n"
              "其中 %d 个已有归类副本（输出目录副本会保留），\n"
              "%d 个尚未整理。\n\n文件总大小：%s\n\n是否继续？",
        "en": "%d WeChat originals will be moved to the Recycle Bin "
              "(recoverable):\n%d of them already have organized copies "
              "(those copies stay),\n%d have not been organized yet.\n\n"
              "Total size: %s\n\nContinue?",
    },
    "clean_orig.no_copy": {
        "zh": "即将把 %d 个微信【原始文件】移入回收站（可在回收站里恢复）。\n"
              "这些文件都尚未整理（没有输出目录副本）。\n\n"
              "文件总大小：%s\n\n是否继续？",
        "en": "%d WeChat originals will be moved to the Recycle Bin "
              "(recoverable).\nNone of them have been organized yet "
              "(no copies in the output folder).\n\nTotal size: %s\n\n"
              "Continue?",
    },
    "clean_orig.title": {
        "zh": "清理原始文件（回收站）", "en": "Clean up originals (Recycle Bin)",
    },
    "log.clean_start": {
        "zh": "开始清理原始文件（移入回收站），共 %d 个，%s",
        "en": "Cleaning up %d originals (moving to the Recycle Bin), %s",
    },
    "log.clean_done": {
        "zh": "[OK] 已将 %d / %d 个原始文件移入回收站，释放空间 %s",
        "en": "[OK] Moved %d / %d originals to the Recycle Bin, freed %s",
    },
    "clean.partial": {
        "zh": "已将 %d / %d 个原始文件移入回收站，释放空间 %s，%d 个失败（详见日志）。",
        "en": "Moved %d / %d originals to the Recycle Bin, freed %s; %d failed "
              "(see the activity log).",
    },
    "clean.done": {
        "zh": "已将 %d 个微信原始文件移入回收站（可在回收站恢复），\n"
              "释放空间 %s，输出目录的副本已保留。",
        "en": "Moved %d WeChat originals to the Recycle Bin (recoverable).\n"
              "Freed %s; the copies in the output folder are kept.",
    },

    # ---------------- 筛选 ----------------
    "filter.time_bad": {
        "zh": "[WARN] 自定义日期格式应为 YYYY-MM-DD，已忽略时间筛选。",
        "en": "[WARN] Custom dates must be YYYY-MM-DD — date filter ignored.",
    },
    "filter.time_applied": {
        "zh": "[FILTER] 时间范围「%s」已过滤 %d 个文件，剩余 %d 个",
        "en": "[FILTER] Date filter \"%s\" excluded %d files, %d remaining",
    },
    "filter.size_bad": {
        "zh": "[WARN] 自定义最小大小应为数字(MB)，已忽略大小筛选。",
        "en": "[WARN] Custom minimum size must be a number (MB) — size filter "
              "ignored.",
    },
    "filter.size_applied": {
        "zh": "[FILTER] 大小筛选「≥%s」已过滤 %d 个文件，剩余 %d 个",
        "en": "[FILTER] Size filter \"≥%s\" excluded %d files, %d remaining",
    },

    # ---------------- 整理方式示例 ----------------
    "scheme.hint.type": {
        "zh": "所有文件会按类型分文件夹，如",
        "en": "Files are grouped into one folder per type, e.g.",
    },
    "scheme.hint.month": {
        "zh": "所有文件会按月份分文件夹，如",
        "en": "Files are grouped into one folder per month, e.g.",
    },
    "scheme.hint.year": {
        "zh": "所有文件会按年份分文件夹，如",
        "en": "Files are grouped into one folder per year, e.g.",
    },
    "scheme.hint.type-month": {
        "zh": "先按类型、再按月份分文件夹，如",
        "en": "Grouped by type, then by month, e.g.",
    },
    "scheme.hint.type-year": {
        "zh": "先按类型、再按年份分文件夹，如",
        "en": "Grouped by type, then by year, e.g.",
    },
    "scheme.hint.year-month": {
        "zh": "先按年份、再按月份分文件夹，如",
        "en": "Grouped by year, then by month, e.g.",
    },
    "scheme.hint.type-year-month": {
        "zh": "先按类型、再按年份、最后按月份分文件夹，如",
        "en": "Grouped by type, then year, then month, e.g.",
    },
    "scheme.hint.default": {
        "zh": "文件会被整理到", "en": "Files will be organized into",
    },
    "scheme.sample_name": {"zh": "文件名.pdf", "en": "example.pdf"},

    # ---------------- 回收站（按平台分派名称） ----------------
    "trash.win": {"zh": "回收站", "en": "Recycle Bin"},
    "trash.mac": {"zh": "废纸篓", "en": "Trash"},
    "trash.linux": {"zh": "废纸篓", "en": "Trash"},
    "trash.linux_skip": {
        "zh": "Linux 暂不支持移入%s，已跳过（未删除任何文件）",
        "en": "Moving to the %s isn't supported on Linux yet — skipped "
              "(nothing was deleted)",
    },
    "trash.mac_fail": {
        "zh": "移入%s失败: %s", "en": "Couldn't move to the %s: %s",
    },
    "trash.win_unavailable": {
        "zh": "无法调用系统%s，已跳过（未删除任何文件）",
        "en": "Can't call the system %s — skipped (nothing was deleted)",
    },
    "trash.still_exists": {
        "zh": "仍存在于磁盘 (rc=%r)", "en": "Still on disk (rc=%r)",
    },
}


# ---------------------------------------------------------------------------
# Web 管理页专用词条（GUI 其余词条原样复用，保证两端文案一致）
# 占位符统一用 {name}，前端 T() 与后端 .format() 都按此解析。
# ---------------------------------------------------------------------------
STRINGS.update({
    # 页面 / 侧栏
    "web.title": {"zh": "文档管理", "en": "Document Manager"},
    "web.sym_top": {"zh": "微信文件 / 已归档", "en": "WECHAT FILES / ARCHIVED"},
    "web.archived_unit": {"zh": "份文件已归档", "en": "files archived"},
    "web.pending_short": {"zh": "待归类", "en": "Pending"},
    "web.all_char": {"zh": "全", "en": "All"},
    "web.all_short": {"zh": "全部", "en": "All"},
    "web.pending_unit": {"zh": "份", "en": "files"},
    "web.select_all_filtered": {
        "zh": "全选当前筛选结果", "en": "Select all filtered results",
    },
    "web.path_tip": {"zh": "点击更改归类目录", "en": "Click to change the output folder"},
    "web.path_change": {"zh": "点击更改", "en": "Click to change"},

    # 页签 / 工具栏
    "web.tab_a": {"zh": "已整理文件", "en": "Organized files"},
    "web.tab_b": {"zh": "待归类新文件", "en": "New files"},
    "web.search_ph": {
        "zh": "搜索文件名 / 路径（按 / 聚焦）",
        "en": "Search name / path (press / to focus)",
    },
    "web.cat_all": {"zh": "全部分类", "en": "All categories"},
    "web.select_all": {"zh": "全选", "en": "Select all"},
    "web.select_none": {"zh": "全不选", "en": "Deselect all"},
    "web.open_sel": {"zh": "打开选中", "en": "Open selected"},
    "web.del_sel": {"zh": "删除选中", "en": "Delete selected"},
    "web.scan": {"zh": "扫描微信源目录", "en": "Scan WeChat folders"},
    "web.scanning": {"zh": "扫描中…", "en": "Scanning…"},
    "web.apply": {"zh": "归类选中", "en": "Organize selected"},
    "web.applying": {"zh": "归类中有…", "en": "Organizing…"},
    "web.empty_b": {
        "zh": "点击「扫描微信源目录」查找尚未归类的新文件",
        "en": 'Click "Scan WeChat folders" to find new unorganized files',
    },

    # 表格
    "web.col_act": {"zh": "操作", "en": "Actions"},
    "web.col_account": {"zh": "账号", "en": "Account"},
    "web.col_month": {"zh": "月份", "en": "Month"},
    "web.col_mtime": {"zh": "修改时间", "en": "Modified"},
    "web.act_open": {"zh": "打开", "en": "Open"},
    "web.act_locate": {"zh": "定位", "en": "Locate"},
    "web.act_copy": {"zh": "复制", "en": "Copy"},
    "web.act_del": {"zh": "删除", "en": "Delete"},

    # 分页
    "web.page_all": {"zh": "全部", "en": "All"},
    "web.per_page": {"zh": "条/页", "en": "/ page"},
    "web.first": {"zh": "首页", "en": "First"},
    "web.prev": {"zh": "上一页", "en": "Prev"},
    "web.next": {"zh": "下一页", "en": "Next"},
    "web.last": {"zh": "末页", "en": "Last"},
    "web.page_info": {
        "zh": "第 {p} / {pages} 页 · 共 {total} 条",
        "en": "Page {p} / {pages} · {total} items",
    },
    "web.ps_title": {"zh": "每页条数", "en": "Items per page"},
    "web.count_a": {"zh": "{n} / {total} 项", "en": "{n} / {total} items"},
    "web.count_a_sel": {"zh": "· 已选 {sel}", "en": "· {sel} selected"},
    "web.count_b": {"zh": "{n} 个新文件", "en": "{n} new files"},
    "web.count_b_sel": {"zh": "· 已选 {sel}", "en": "· {sel} selected"},

    # 归类目录设置
    "web.dlg_title": {"zh": "更改归类目录", "en": "Change output folder"},
    "web.dlg_hint": {
        "zh": "修改后，当前归类目录里的所有文件会自动迁移到新目录。源文件（微信接收目录）不受影响。",
        "en": "All files in the current folder are moved to the new folder automatically. "
              "Your WeChat originals are untouched.",
    },
    "web.newdest": {"zh": "新目录路径", "en": "New folder path"},
    "web.newdest_ph": {"zh": "例如 D:\\我的微信文件", "en": "e.g. D:\\My WeChat Files"},
    "web.preview_ph": {
        "zh": "输入路径后点「预览」查看将迁移的文件",
        "en": 'Enter a path, then click "Preview" to see what will be moved',
    },
    "web.cancel": {"zh": "取消", "en": "Cancel"},
    "web.preview": {"zh": "预览", "en": "Preview"},
    "web.migrate_apply": {"zh": "迁移并应用", "en": "Migrate & apply"},
    "web.migrating": {"zh": "迁移中…", "en": "Migrating…"},
    "web.preview_to": {"zh": "迁移至：", "en": "Move to:"},
    "web.preview_count": {
        "zh": "将迁移 <b>{n}</b> 个文件（{size}）",
        "en": "<b>{n}</b> files will be moved ({size})",
    },
    "web.preview_exists": {
        "zh": "目标目录已存在，同名文件按内容校验、冲突自动改名",
        "en": "Target folder exists — identical files are skipped, conflicts renamed",
    },

    # 提示 / 确认 / 错误
    "web.err_request": {"zh": "请求失败", "en": "Operation failed"},
    "web.err_service_down": {
        "zh": "无法连接本地服务，请确认服务已启动后刷新页面",
        "en": "Cannot reach the local service — make sure it is running, then refresh",
    },
    "web.err_session": {
        "zh": "会话已过期或服务已重启，请刷新页面重新打开",
        "en": "Session expired or service restarted — refresh to reopen",
    },
    "web.err_forbidden": {
        "zh": "访问被拒绝，请刷新页面重试",
        "en": "Access denied — refresh and try again",
    },
    "web.err_open": {"zh": "打开失败", "en": "Failed to open"},
    "web.err_locate": {"zh": "定位失败", "en": "Failed to locate"},
    "web.err_fail": {"zh": "失败", "en": "Failed"},
    "web.err_invalid_path": {"zh": "路径无效", "en": "Invalid path"},
    "web.err_unknown": {"zh": "未知错误", "en": "Unknown error"},
    "web.err_file_missing": {"zh": "文件不存在", "en": "File not found"},
    "web.err_recycle_unavailable": {
        "zh": "回收站功能不可用", "en": "Recycle Bin unavailable",
    },
    "web.err_code": {"zh": "错误码 {rc}", "en": "Error code {rc}"},
    "web.toast_opened": {"zh": "已打开 {n} 个文件", "en": "Opened {n} files"},
    "web.toast_trashed": {"zh": "已移入回收站 {n} 个", "en": "Moved {n} to the Recycle Bin"},
    "web.toast_copied": {"zh": "路径已复制", "en": "Path copied"},
    "web.toast_scan_done": {"zh": "扫描完成", "en": "Scan complete"},
    "web.toast_no_sel": {"zh": "没有选中文件", "en": "No files selected"},
    "web.toast_migrated": {
        "zh": "已迁移 {moved} 个文件，跳过 {skipped} 个",
        "en": "Migrated {moved} files, skipped {skipped}",
    },
    "web.toast_apply": {
        "zh": "已复制 {copied} 个，跳过 {skipped} 个",
        "en": "Copied {copied}, skipped {skipped}",
    },
    "web.confirm_trash": {
        "zh": "确定将选中的 {n} 个文件移入回收站？\n{list}",
        "en": "Move {n} selected files to the Recycle Bin?\n{list}",
    },
    "web.confirm_open_many": {
        "zh": "一次打开 {n} 个文件可能导致卡顿，仍要继续？",
        "en": "Opening {n} files at once may slow things down. Continue?",
    },
    "web.confirm_del_one": {
        "zh": "确定移入回收站？\n{path}",
        "en": "Move to the Recycle Bin?\n{path}",
    },
    "web.confirm_apply": {
        "zh": "将 {n} 个文件复制到归类目录？源文件保持不变。",
        "en": "Copy {n} files to the output folder? Your originals stay untouched.",
    },
    "web.confirm_migrate": {
        "zh": "确定把归类目录改为：\n{dest}\n\n当前目录的所有文件会移动到新目录。"
              "此操作不可自动撤销，请确认路径无误。",
        "en": "Change the output folder to:\n{dest}\n\nAll files in the current folder "
              "will be moved. This cannot be undone automatically — please check the path.",
    },
    "web.scan_msg": {
        "zh": "扫描 {roots} 个源目录 / {src} 个源文件，发现 {n} 个未归类文件"
              "（已有 {h} 个内容哈希）",
        "en": "Scanned {roots} source folders / {src} files; found {n} unorganized files "
              "({h} known hashes)",
    },
    "web.migrate_fail": {"zh": "迁移失败：{err}", "en": "Migration failed: {err}"},
    "web.err_migrate_rolled_back": {
        "zh": "部分文件迁移失败，已回滚", "en": "Some files failed to migrate; rolled back",
    },
    "web.err_rollback_incomplete": {
        "zh": "回滚未完成: {err}", "en": "Rollback incomplete: {err}",
    },

    # 后端目录校验错误
    "web.err_empty_path": {"zh": "路径不能为空", "en": "Path cannot be empty"},
    "web.err_same_path": {
        "zh": "新路径与当前路径相同", "en": "The new path is the same as the current one",
    },
    "web.err_root": {"zh": "路径不能是磁盘根目录", "en": "The path cannot be a drive root"},
    "web.err_nested": {
        "zh": "新路径不能是当前目录的父目录或子目录",
        "en": "The new path cannot be a parent or child of the current folder",
    },
    "web.err_cross_drive": {
        "zh": "路径不在同一磁盘，无法安全迁移", "en": "Cross-drive moves are not supported",
    },
    "web.err_home": {
        "zh": "不能设置为系统或用户主目录", "en": "Cannot use a system or home folder",
    },
    "web.err_source": {
        "zh": "不能设置为微信源目录", "en": "Cannot use a WeChat source folder",
    },

    # 控制台
    "web.start_title": {
        "zh": "微信文档管理器已启动：", "en": "WeChat Document Manager started:",
    },
    "web.start_dest": {"zh": "归类目录：", "en": "Output folder:"},
    "web.start_hint": {
        "zh": "按 Ctrl+C 停止（或直接关闭窗口）",
        "en": "Press Ctrl+C to stop (or just close the window)",
    },
})


# ---------------------------------------------------------------------------
# 语言切换
# ---------------------------------------------------------------------------
def set_lang(code):
    """设置当前语言；无法识别的代码会被忽略。返回最终生效的语言代码。"""
    global _current
    if normalize(code) in LANGS:
        _current = normalize(code)
    return _current


def get_lang():
    return _current


def normalize(code):
    """把各种写法（zh_CN / en-US / 中文 …）归一化成 zh / en，识别不了返回 ''。"""
    if not code:
        return ""
    c = str(code).strip().lower().replace("-", "_")
    if c in _ALIASES:
        return _ALIASES[c]
    base = c.split("_")[0].split(".")[0]
    return _ALIASES.get(base, "")


def lang_code_of_name(name):
    """界面下拉框显示名 -> 语言代码。"""
    for code, disp in LANG_NAMES.items():
        if disp == name:
            return code
    return ""


def detect_lang():
    """按系统语言自动选择：中文环境 -> zh，其它已知英文环境 -> en，未知默认 zh。

    优先级：环境变量 WFO_LANG / WECHAT_ORG_LANG > 系统 locale > Windows UI 语言。
    """
    for var in ("WFO_LANG", "WECHAT_ORG_LANG"):
        code = normalize(os.environ.get(var, ""))
        if code:
            return code

    loc = ""
    try:
        loc, _ = locale.getdefaultlocale()
    except Exception:
        loc = ""
    loc = loc or os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    code = normalize(loc)
    if code:
        return code

    if sys.platform == "win32" or os.name == "nt":
        try:
            import ctypes
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # 主语言 ID：0x04 = 中文，其余（含 0x09 英文）按英文处理
            return "zh" if (lcid & 0x3FF) == 0x04 else "en"
        except Exception:
            pass

    if loc.lower().startswith("en"):
        return "en"
    return "zh"


# ---------------------------------------------------------------------------
# 取词
# ---------------------------------------------------------------------------
def t(key, **kwargs):
    """取当前语言的文案。缺词条时回退 zh，再缺则返回 key 本身。"""
    entry = STRINGS.get(key)
    if not entry:
        return key
    text = entry.get(_current) or entry.get("zh") or key
    if kwargs:
        try:
            text = text % kwargs
        except (TypeError, ValueError, KeyError):
            pass
    return text


def cat_name(key):
    """类别内部 key -> 显示名（同时用作输出目录里的文件夹名）。"""
    return t("cat." + key) if key in CATEGORY_ORDER else (key or t("unknown"))


def scheme_label(key):
    return t("scheme." + key)


def scheme_key_of_label(label):
    """显示名 -> 整理方式 key（兼容旧版配置里保存的中文与 key 两种写法）。"""
    for k in SCHEME_KEYS:
        if label == t("scheme." + k) or label == k:
            return k
    return SCHEME_MIGRATION.get(label, "type")


def time_label(key):
    return t("time." + key)


def time_key_of_label(label):
    for k in TIME_KEYS:
        if label == t("time." + k) or label == k:
            return k
    return TIME_MIGRATION.get(label, "all")


def size_label(key):
    return t("size." + key)


def size_key_of_label(label):
    for k in SIZE_KEYS:
        if label == t("size." + k) or label == k:
            return k
    return SIZE_MIGRATION.get(label, "all")


def trash_label(platform):
    """回收站在该平台上的叫法（会随语言变化）。"""
    return t("trash." + platform)


def join_list(items):
    """按语言习惯拼接列表（中文用「、」，英文用 ", "）。"""
    return t("list_sep").join(str(i) for i in items)


# ---------------------------------------------------------------------------
# 字体：中文用雅黑/苹方，英文用 Segoe UI / Helvetica
# ---------------------------------------------------------------------------
_FONT_FAMILIES = {
    "zh": {"win": "Microsoft YaHei UI", "mac": "PingFang SC", "other": "Noto Sans CJK SC"},
    "en": {"win": "Segoe UI", "mac": "Helvetica Neue", "other": "DejaVu Sans"},
}


def _platform_key():
    if sys.platform == "darwin":
        return "mac"
    if os.name == "nt" or sys.platform == "win32":
        return "win"
    return "other"


def ui_font(size, weight="normal", extra=None):
    """返回 Tk 字体元组：中文/英文、不同平台自动选族。

    extra 可传 "underline"、"italic" 等 Tk 支持的修饰。
    """
    fam = _FONT_FAMILIES.get(_current, _FONT_FAMILIES["zh"])[_platform_key()]
    parts = [fam, size]
    if weight and weight != "normal":
        parts.append(weight)
    if extra:
        parts.append(extra)
    return tuple(parts)

# ---------------------------------------------------------------------------
# 无头脚本 organize.py 专用词条（CLI 参数 / 控制台报告 / HTML 报告）
# 与 GUI/Web 语言包同源，重叠词条文案一致，此处仅补入脚本独有部分。
# ---------------------------------------------------------------------------
# 无头脚本 organize.py 专用词条（CLI 参数 / 控制台报告 / HTML 报告）
# 与 GUI/Web 语言包同源，重叠词条文案一致，此处仅补入脚本独有部分。
_ORGANIZE_EXTRA = {
    "trash.held": {
        "zh": "该卷无法保证经系统回收站恢复，已保留原文件（原因: {reason}）",
        "en": "Recovery via the system recycle bin cannot be guaranteed on "
              "this volume; original kept (reason: {reason})",
    },
    'app.desc': {'zh': '微信文件自动归类（零依赖，默认只读 dry-run，与 GUI 版扫描逻辑一致）', 'en': 'WeChat file organizer (zero dependencies, read-only dry-run by default; same scan logic as the GUI app)'},
    'arg.apply': {'zh': '真正复制归类（默认仅 dry-run 报告，不改动任何文件）', 'en': 'Actually copy and organize (default is a dry-run report, nothing is modified)'},
    'arg.dedupe': {'zh': '去重：相同内容的文件只保留一份（配合 --apply 生效）', 'en': 'Deduplicate: keep one copy of identical files (needs --apply)'},
    'arg.dest': {'zh': '归类输出目录；默认在 source 同级建 WeChatFiles_Organized', 'en': 'Output folder; defaults to WeChatFiles_Organized next to the source folder'},
    'arg.html': {'zh': '生成单文件 HTML 可视化报告（内嵌样式，无外部依赖）', 'en': 'Write a self-contained HTML report (inline styles, no external dependencies)'},
    'arg.include_media': {'zh': '连 Image/Video 里的 .dat 也处理（默认跳过）', 'en': 'Also handle .dat files under Image/Video (skipped by default)'},
    'arg.incremental': {'zh': '增量模式（默认关闭）：只处理新增或变更文件，游标由 --cursor 指定', 'en': 'Incremental mode (off by default): process only new or changed files; cursor set by --cursor'},
    'arg.cursor': {'zh': '增量游标 JSON 文件路径（仅 --incremental 生效；默认 ~/.wechat_file_organizer_cursor.json）', 'en': 'Incremental cursor JSON path (only with --incremental; default ~/.wechat_file_organizer_cursor.json)'},
    'arg.ocr_sidecar': {'zh': '为归档副本生成 .ocr.txt 全文侧车（默认关闭，仅 --apply 生效，pathguard 守卫）', 'en': 'Write .ocr.txt sidecars for archived copies (off by default, apply only, pathguard-guarded)'},
    'arg.json': {'zh': '输出 JSON（便于脚本/定时任务消费）', 'en': 'Emit JSON (for scripts / scheduled tasks)'},
    'arg.lang': {'zh': '界面语言：zh / en（默认按系统语言自动判定）', 'en': 'Language: zh / en (defaults to the system language)'},
    'arg.old_days': {'zh': '超过该天数的文件计为“老旧”（默认 365）', 'en': 'Files older than this many days count as "old" (default 365)'},
    'arg.rules': {'zh': '自定义归类规则 JSON 文件（按文件名/路径匹配到指定目录，先命中先生效）', 'en': 'Custom classification rules JSON file (match file name/path to a target folder; first match wins)'},
    'arg.scan_all': {'zh': '扫描 FileStorage 接收媒体子目录（Image/Video/Voice/Attachment，不含表情/收藏）', 'en': 'Scan received-media subfolders of FileStorage (Image/Video/Voice/Attachment; excludes emoticons/favorites)'},
    'arg.scheme': {'zh': '归类方式（默认 type：按类型）', 'en': 'Organization method (default: type)'},
    'arg.source': {'zh': '微信根目录；默认自动探测本机所有微信目录（多账号合并）', 'en': 'WeChat root folder; by default all WeChat folders on this machine are detected and merged'},
    'arg.top': {'zh': '报告里列出最大的前 N 个文件（默认 10，0 关闭）', 'en': 'List the N largest files in the report (default 10, 0 disables)'},
    'arg.trash': {'zh': '配合 --apply：复制成功后把源文件移入%s（可恢复），Linux 跳过', 'en': 'With --apply: after copying, move the originals to the %s (recoverable); skipped on Linux'},
    'err.no_dir': {'zh': '找不到微信文件目录', 'en': 'WeChat folder not found'},
    'err.no_dir_hint': {'zh': '请用 --source 指定微信目录，或设置 WECHAT_FILES_DIR 环境变量', 'en': 'Pass --source /path/to/wechat, or set the WECHAT_FILES_DIR environment variable'},
    'err.no_dir_text': {'zh': '[FAIL] 找不到微信文件目录。请用 --source 指定，或设置 WECHAT_FILES_DIR。', 'en': '[FAIL] WeChat folder not found. Use --source, or set WECHAT_FILES_DIR.'},
    'err.unrecognized_source': {'zh': '未识别的微信接收目录', 'en': 'Unrecognized WeChat received-files folder'},
    'err.unrecognized_source_hint': {'zh': '--source 必须是微信 FileStorage/File 或 msg/file 目录，拒绝任意通用目录', 'en': '--source must be a WeChat FileStorage/File or msg/file folder; arbitrary directories are rejected'},
    'err.unrecognized_source_text': {'zh': '[FAIL] --source 不是可识别的微信接收文件目录，已拒绝扫描。', 'en': '[FAIL] --source is not a recognized WeChat received-files folder; scan refused.'},
    'err.rules_format': {'zh': '[FAIL] 规则文件格式错误: %s（应为 {"version":1,"rules":[...]}）', 'en': '[FAIL] Bad rules format: %s (expected {"version":1,"rules":[...]})'},
    'err.rules_json': {'zh': '[FAIL] 规则文件不是合法 JSON %s: %s', 'en': '[FAIL] Rules file is not valid JSON %s: %s'},
    'err.rules_read': {'zh': '[FAIL] 读取规则文件失败 %s: %s', 'en': '[FAIL] Could not read rules file %s: %s'},
    'err.rules_regex': {'zh': '[FAIL] 规则 #%d 的 regex 无效: %s', 'en': '[FAIL] Invalid regex in rule #%d: %s'},
    'html.account': {'zh': '账号', 'en': 'Account'},
    'html.account_count': {'zh': '微信账号', 'en': 'Accounts'},
    'html.backup_hint': {'zh': '源文件未被改动（除非使用 --trash；该项走回收站，可恢复）', 'en': 'Source files were not modified (unless --trash was used, which moves them to the recycle bin)'},
    'html.by_ext': {'zh': '按扩展名排行', 'en': 'By extension'},
    'html.by_month': {'zh': '按月份趋势', 'en': 'By month'},
    'html.by_type': {'zh': '按类型分布', 'en': 'By type'},
    'html.click_expand': {'zh': '点击展开路径', 'en': 'Click to expand paths'},
    'html.click_open': {'zh': '点击打开文件', 'en': 'Click to open file'},
    'html.colophon_1': {'zh': '源文件未被改动（除非使用 --trash；该项走系统回收站语义且 fail-closed，脚本不调用永久删除接口，能否恢复取决于操作系统与目标卷）。', 'en': 'Source files were not modified (unless --trash was used, which uses the OS recycle-bin semantics with fail-closed checks; the script calls no permanent-delete interface, and recoverability depends on the OS and volume).'},
    'html.colophon_2': {'zh': '完全本地运行，无外部通信、不读取微信凭据；搜索与收藏行为只在本机使用。', 'en': 'Fully local — no external communication, no WeChat credentials are read; searches and favorites stay on this machine.'},
    'html.copied': {'zh': '已复制', 'en': 'Copied'},
    'html.copies': {'zh': '份数', 'en': 'Copies'},
    'html.copy': {'zh': '复制', 'en': 'Copy'},
    'html.count_pct': {'zh': '数量占比', 'en': 'Count share'},
    'html.count_unit': {'zh': '个', 'en': ''},
    'html.dek': {'zh': '单文件可视化报告，内嵌样式与脚本，无需外部资源', 'en': 'Self-contained visual report with inline styles and scripts'},
    'html.dup_detail': {'zh': '重复文件明细', 'en': 'Duplicate file details'},
    'html.dup_groups': {'zh': '重复文件组', 'en': 'Duplicate groups'},
    'html.ext': {'zh': '扩展名', 'en': 'Extension'},
    'html.hits': {'zh': '命中', 'en': 'Hits'},
    'html.local_link_hint': {'zh': '当前并非在本机打开，系统限制直接打开本地文件；请使用「复制」按钮获取路径。', 'en': 'Opened outside the local machine; the local file path cannot be opened directly. Use the Copy button instead.'},
    'html.kicker': {'zh': '微信文件整理', 'en': 'WeChat File Organizer'},
    'html.lang_name': {'zh': '简体中文', 'en': 'English'},
    'html.library_empty': {'zh': '暂无可索引文件', 'en': 'No indexable files'},
    'html.library_text': {'zh': '全文 / 识别文本', 'en': 'Full text / OCR'},
    'html.library_title': {'zh': '归档文档库索引', 'en': 'Archive library index'},
    'html.meta_generated': {'zh': '生成时间', 'en': 'Generated'},
    'html.meta_lang': {'zh': '语言', 'en': 'Language'},
    'html.meta_mode': {'zh': '模式', 'en': 'Mode'},
    'html.mode_apply': {'zh': '已执行归档', 'en': 'Apply mode'},
    'html.mode_dry': {'zh': '仅预览（dry-run）', 'en': 'Dry-run preview'},
    'html.no_dupes': {'zh': '未发现重复文件', 'en': 'No duplicate files found'},
    'html.no_ext': {'zh': '无扩展名', 'en': 'No extension'},
    'html.no_rules': {'zh': '未加载自定义规则', 'en': 'No custom rules loaded'},
    'html.old_files': {'zh': '超期文件', 'en': 'Old files'},
    'html.path': {'zh': '路径', 'en': 'Path'},
    'html.reclaimable': {'zh': '可释放空间', 'en': 'Reclaimable space'},
    'html.rule_name': {'zh': '规则名称', 'en': 'Rule name'},
    'html.rule_stats': {'zh': '规则命中统计', 'en': 'Rule match statistics'},
    'html.search': {'zh': '搜索文件与全文（空格分隔多关键词）…', 'en': 'Search files and full text (space-separated terms)...'},
    'html.search_clear': {'zh': '清除', 'en': 'Clear'},
    'html.search_hits': {'zh': '命中 %d 个', 'en': '%d match(es)'},
    'html.search_nomatch': {'zh': '没有匹配的文件', 'en': 'No matching files'},
    'html.sec_note_dup': {'zh': '按内容哈希分组，仅提示重复，不自动删除源文件。', 'en': 'Grouped by content hash; duplicates are reported only, sources are never deleted.'},
    'html.sec_note_library': {'zh': '共 %d 条，其中 %d 条含全文侧车；顶部搜索框支持多关键词检索与高亮。', 'en': '%d entries, %d with full-text sidecars; the search box supports multi-term matching and highlighting.'},
    'html.sec_note_ext': {'zh': '按扩展名统计文件数量与体积。', 'en': 'File counts and sizes by extension.'},
    'html.sec_note_month': {'zh': '按月份分组，便于按月归档。', 'en': 'Grouped by month for monthly filing.'},
    'html.sec_note_rule': {'zh': '仅展示命中的自定义规则，不改动源文件。', 'en': 'Shows matches of custom rules without touching source files.'},
    'html.sec_note_top': {'zh': '按体积排序的最大文件。', 'en': 'Largest files sorted by size.'},
    'html.sec_note_type': {'zh': '按文件类别统计，与默认归类方案一致。', 'en': 'Counts by file category, matching the default scheme.'},
    'html.size': {'zh': '大小', 'en': 'Size'},
    'html.size_pct': {'zh': '占比', 'en': 'Share'},
    'html.title': {'zh': '微信文件整理报告', 'en': 'WeChat File Organization Report'},
    'html.top_files': {'zh': '最大的文件', 'en': 'Largest files'},
    'html.total_files': {'zh': '文件总数', 'en': 'Total files'},
    'html.total_size': {'zh': '总大小', 'en': 'Total size'},
    'html.type_short': {'zh': '类型', 'en': 'Type'},
    'report.accounts': {'zh': '账号', 'en': 'Accounts'},
    'report.accounts_line': {'zh': '%s：%d 个（%s）', 'en': '%s: %d (%s)'},
    'report.apply': {'zh': '已复制', 'en': 'Copied'},
    'report.by_type': {'zh': '按类型统计', 'en': 'By type'},
    'report.copied': {'zh': '已复制文件', 'en': 'Copied files'},
    'report.dedupe_skip': {'zh': '去重跳过', 'en': 'Skipped as duplicates'},
    'report.dryrun': {'zh': '仅预览模式，未改动任何文件', 'en': 'Dry-run mode: no files were modified'},
    'report.dryrun_hint': {'zh': '加 --apply 参数才会真正复制文件', 'en': 'Pass --apply to actually copy files'},
    'report.dup': {'zh': '重复', 'en': 'Duplicates'},
    'report.dup_line': {'zh': '%d 组重复，共 %d 个副本，可释放 %s', 'en': '%d duplicate groups, %d copies, %s reclaimable'},
    'report.html_saved': {'zh': 'HTML 报告已保存：%s', 'en': 'HTML report saved: %s'},
    'report.incremental_skipped': {'zh': '增量跳过', 'en': 'Incremental skipped'},
    'report.multi_source': {'zh': '多来源', 'en': 'Multiple sources'},
    'report.ocr_sidecar': {'zh': '      已生成 OCR 全文侧车 %d 个（拒绝或失败 %d 个）', 'en': '      OCR sidecars written: %d (refused or failed: %d)'},
    'report.ok': {'zh': '完成', 'en': 'Done'},
    'report.old': {'zh': '超期', 'en': 'Old'},
    'report.old_line': {'zh': '%d 个文件早于 %d 天', 'en': '%d files older than %d days'},
    'report.rules_loaded': {'zh': '已加载 %d 条规则', 'en': 'Loaded %d rule(s)'},
    'report.source': {'zh': '来源', 'en': 'Source'},
    'report.title': {'zh': '微信文件整理报告', 'en': 'WeChat File Organization Report'},
    'report.top': {'zh': '最大的文件', 'en': 'Largest files'},
    'report.total_files': {'zh': '文件总数', 'en': 'Total files'},
    'trash.linux_skip': {'zh': 'Linux 无法保证系统回收站恢复，%s 已保留原文件', 'en': 'Linux cannot guarantee recycle-bin recovery; %s kept originals'},
    'trash.mac_fail': {'zh': '移入%s失败：%s', 'en': 'Failed to move to %s: %s'},
    'trash.win_unavailable': {'zh': '无法使用%s，已保留原文件', 'en': '%s unavailable; originals kept'},
    'report.total_size': {'zh': '总大小', 'en': 'Total size'},
    'report.trashed': {'zh': '      移入%s %d 个（失败 %d 个）', 'en': '      To the %s: %d moved, %d failed'},
    'report.type_line': {'zh': '  %s  %5d 个  %s', 'en': '  %s  %5d file(s)  %s'},
    'skip.none': {'zh': '未发现可归类的文件', 'en': 'No files to organize'},
    'skip.none_text': {'zh': '[SKIP] 未发现可归类的文件。', 'en': '[SKIP] No files to organize.'},
    'warn.copy_failed': {'zh': '[WARN] 复制失败 %s: %s', 'en': '[WARN] Copy failed %s: %s'},
    'warn.cursor_invalid': {'zh': '[WARN] 增量游标损坏或版本不符，已按全量扫描处理：%s', 'en': '[WARN] Incremental cursor is invalid or unsupported; falling back to a full scan: %s'},
    'warn.cursor_save_failed': {'zh': '[WARN] 增量游标写入失败：%s', 'en': '[WARN] Could not save incremental cursor: %s'},
    'warn.html_failed': {'zh': '[WARN] HTML 报告写入失败 %s: %s', 'en': '[WARN] Could not write HTML report %s: %s'},
    'warn.sidecar_failed': {'zh': '[WARN] 侧车写入被守卫拒绝或失败：%s', 'en': '[WARN] Sidecar write refused or failed: %s'},
    'warn.trash_failed': {'zh': '[WARN] 把 %s 移入%s失败: %s', 'en': "[WARN] Couldn't move %s to the %s: %s"},
}
for _k, _v in _ORGANIZE_EXTRA.items():
    STRINGS.setdefault(_k, _v)


def lang_from_argv(argv, default=None):
    """从命令行里先取出 --lang，好让 --help 也用对应语言显示。"""
    for i, a in enumerate(argv):
        if a == "--lang" and i + 1 < len(argv):
            code = normalize(argv[i + 1])
            if code:
                return code
        elif a.startswith("--lang="):
            code = normalize(a.split("=", 1)[1])
            if code:
                return code
    return default or detect_lang()
