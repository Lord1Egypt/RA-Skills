#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从115挂载目录复制电影到本地NAS并自动重命名
格式:电影名称(发行年份).后缀
自动从TMDB刮削元数据,符合Kodi/Emby/Plex标准
"""
import os
import re
import time
import json
import shutil
import subprocess
import requests
from datetime import datetime

# 配置
CONFIG = {
    "source_dir": "/mnt/public/CloudDrive/115open/云下载",
    "target_dir": "/mnt/media/115",
    "processed_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/copy_processed.json"),
    "log_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/copy_rename.log"),
    # 去重检查目录列表,任意一个目录存在同名电影即跳过
    "deduplication_dirs": [
        "/mnt/media/电影",
        "/mnt/media/115",
        "/mnt/media/媒体预处理/电影"
    ],
    # TMDB元数据刮削配置
    "tmdb_api_key": "761b40a8cb731a3536972c14ef8fbb80",
    "tmdb_language": "zh-CN",
    "enable_scraping": True,
    # 图片下载专用代理（用于 TMDB poster/fanart/logo 等图片资源，任务结束后自动关闭）
    # 不需要代理留空 None
    "image_proxy": "http://127.0.0.1:7890",
    # 普通代理（用于 TMDB API 查询，不需要留空）
    "proxy": None
}


def _get_fallback_proxy():
    """从环境变量读取备用代理"""
    for k in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
        v = os.environ.get(k)
        if v:
            return v
    return None


def _tmdb_get(url, proxies, **kwargs):
    """
    发送 TMDB 请求，自动降级代理策略（优先级从高到低）：
    1. 环境变量代理（HTTP_PROXY/https_proxy）
    2. CONFIG 显式配置的代理
    3. 直连（兜底）
    返回 (response, used_proxy)，若完全失败则 response 为 None
    """
    env_proxy_dict = {"http": _get_fallback_proxy(), "https": _get_fallback_proxy()} if _get_fallback_proxy() else None
    cfg_proxy_dict = proxies  # 已是 {"http": ..., "https": ...} 或 None
    direct = {}

    # 优先级：环境变量代理 > CONFIG代理 > 直连
    candidates = []
    if env_proxy_dict and env_proxy_dict.get("http"):
        candidates.append(("env_proxy", env_proxy_dict))
    if cfg_proxy_dict and cfg_proxy_dict.get("http"):
        candidates.append(("config_proxy", cfg_proxy_dict))
    candidates.append(("direct", direct))  # 兜底

    last_err = None
    for label, p in candidates:
        try:
            resp = requests.get(url, proxies=p, timeout=kwargs.pop("timeout", 30), verify=False, **kwargs)
            return resp, p
        except Exception as e:
            last_err = e

    log(f"请求失败（已尝试所有代理）: {last_err}", "WARN")
    return None, None


# 垃圾文件后缀
GARBAGE_EXTS = [".mht", ".url", ".html", ".htm", ".txt", ".lnk"]
RENAMER_SCRIPT = "/home/skyone/.openclaw/scripts/115-renamer/115.js"
CLOUD_CID = "1870455255659183041"  # 云下载目录 CID


def _get_115_id_by_name(name, cid):
    """根据文件名/夹名查找115上的cid或fid"""
    try:
        result = subprocess.run(
            ["/usr/bin/node", RENAMER_SCRIPT, "ls", cid],
            capture_output=True, text=True, timeout=30
        )
        for line in result.stdout.split("\n"):
            if f" ({name})" in line or f" {name} (" in line:
                # 解析行: [dir ] 名称 (id: xxx, cid: yyy) 或 [file] 名称 (id: xxx, cid: yyy)
                import re
                m = re.search(r"id:\s*(\d+)", line)
                if m:
                    fid = m.group(1)
                    is_dir = "[dir ]" in line
                    return fid, is_dir
        return None, None
    except Exception:
        return None, None


def _rename_115(name, new_name, cid):
    """调用115重命名脚本"""
    fid, is_dir = _get_115_id_by_name(name, cid)
    if not fid:
        return False, f"未找到{name}"
    try:
        result = subprocess.run(
            ["/usr/bin/node", RENAMER_SCRIPT, "rename", fid, new_name, cid],
            capture_output=True, text=True, timeout=30
        )
        if "重命名成功" in result.stdout:
            return True, ""
        return False, result.stdout[:200]
    except Exception as e:
        return False, str(e)


def rename_115_folder_and_file(old_folder_name, new_folder_name, new_file_name):
    """重命名115云端的文件夹及里面的视频文件，与NAS保持一致"""
    # 1. 查找并重命名文件夹
    folder_fid, _ = _get_115_id_by_name(old_folder_name, CLOUD_CID)
    if not folder_fid:
        log(f"⚠ 115文件夹未找到，跳过云端重命名: {old_folder_name}", "WARN")
        return

    ok, err = _rename_115(old_folder_name, new_folder_name, CLOUD_CID)
    if ok:
        log(f"✓ 115文件夹重命名: {old_folder_name} -> {new_folder_name}")
    else:
        log(f"⚠ 115文件夹重命名失败 [{err[:80]}]", "WARN")
        return  # 文件夹改名失败就不继续重命名文件了

    # 2. 在新文件夹名下查找文件并重命名
    new_folder_fid, _ = _get_115_id_by_name(new_folder_name, CLOUD_CID)
    if not new_folder_fid:
        log(f"⚠ 重命名后找不到新文件夹: {new_folder_name}", "WARN")
        return

    # 从 new_file_name 提取旧文件名（从文件名反推，找最后一个 "." 之前的部分做匹配）
    # 更可靠：从 src_path 遍历找文件
    # 但这里没有 src_path，换个方式：列出新文件夹内所有文件，取第一个视频文件
    try:
        result = subprocess.run(
            ["/usr/bin/node", RENAMER_SCRIPT, "ls", new_folder_fid],
            capture_output=True, text=True, timeout=30
        )
        import re
        file_fid = None
        for line in result.stdout.split("\n"):
            if "[file]" in line:
                m = re.search(r"id:\s*(\d+)", line)
                if m:
                    file_fid = m.group(1)
                    break
        if not file_fid:
            log(f"⚠ 新文件夹{new_folder_name}内未找到文件，跳过文件重命名", "WARN")
            return

        ok2, err2 = _rename_115_by_fid(file_fid, new_file_name, new_folder_fid)
        if ok2:
            log(f"✓ 115文件重命名: -> {new_file_name}")
        else:
            log(f"⚠ 115文件重命名失败 [{err2[:80]}]", "WARN")
    except Exception as e:
        log(f"⚠ 115文件重命名异常: {e}", "WARN")


def _rename_115_by_fid(fid, new_name, cid):
    """通过fid直接重命名文件/夹"""
    try:
        result = subprocess.run(
            ["/usr/bin/node", RENAMER_SCRIPT, "rename", fid, new_name, cid],
            capture_output=True, text=True, timeout=30
        )
        if "重命名成功" in result.stdout:
            return True, ""
        return False, result.stdout[:200]
    except Exception as e:
        return False, str(e)



GARBAGE_KEYWORDS = ["新片合集", "社区地址", "核工厂", "1024", "1022", "找樂子", "注册", "地址发布页", "收藏不迷路", "www.", ".net", ".com", "6v电影", "6v123"]
# 画质关键词,需要移除
QUALITY_KEYWORDS = ["4K", "2160p", "1080p", "720p", "HDR", "HD", "BD", "WEB-DL", "蓝光", "国粤双语", "国语中字", "中英双字", "粤语中字", "中字", "双语"]

def parse_episode_number(filename):
    """
    从文件名提取集数编号，返回 (season, episode) 元组。
    支持格式：
      - S01E01 / s01e01 / E01 / E1
      - 第01集 / 第1集 / [01]
      - 01. / 01.mp4（纯数字开头）
      - Kimetsu no Yaiba - 56
    未找到时返回 (1, 1) 表示第1季第1集。
    """
    base = os.path.splitext(filename)[0]
    # S01E01 / s01e01
    m = re.search(r'[Ss](\d+)[Ee](.+?)\b', base)
    if m:
        return int(m.group(1)), int(m.group(2))
    # E01 / E1（独立E码）
    m = re.search(r'(?:^|[^a-zA-Z])[Ee](\d+)\b', base)
    if m:
        return 1, int(m.group(1))
    # 第01集 / 第1集
    m = re.search(r'第(\d+)集', base)
    if m:
        return 1, int(m.group(1))
    # [01] 括号内数字
    m = re.search(r'\[(\d+)\]', base)
    if m:
        return 1, int(m.group(1))
    # 纯数字开头（01.xxx / 01 - xxx）
    m = re.match(r'^(\d+)[\.\- ]', base)
    if m:
        return 1, int(m.group(1))
    # Kimetsu no Yaiba - 56
    m = re.search(r'\s-\s(\d+)\s', base)
    if m:
        return 1, int(m.group(1))
    return None, None  # 无法识别

def log(message, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] [{level}] {message}"
    print(log_entry)
    with open(CONFIG["log_file"], "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")

def load_processed():
    if os.path.exists(CONFIG["processed_file"]):
        try:
            with open(CONFIG["processed_file"], "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {"processed": []}

def save_processed(processed_list):
    with open(CONFIG["processed_file"], "w", encoding="utf-8") as f:
        json.dump({"processed": processed_list}, f, ensure_ascii=False, indent=2)

def get_core_movie_name(filename):
    """提取核心电影名用于去重匹配(去掉所有年份、画质、后缀、特殊符号,大小写不敏感)"""
    # 移除扩展名
    base_name = os.path.splitext(filename)[0]
    # 移除所有垃圾关键词和画质关键词
    clean_name = base_name
    for keyword in GARBAGE_KEYWORDS + QUALITY_KEYWORDS:
        clean_name = re.sub(re.escape(keyword), '', clean_name, flags=re.IGNORECASE)
    # 移除年份(四位数字1900-2099)
    clean_name = re.sub(r'(19|20)\d{2}', '', clean_name)
    # 移除特殊符号和多余空格
    clean_name = re.sub(r'[.\-_·【】\[\]()()《》<>/\\|?*!@#$%^&+=,,]', ' ', clean_name)
    clean_name = re.sub(r'\s+', ' ', clean_name).strip()
    # 转为小写,大小写不敏感匹配
    return clean_name.lower()


def fetch_year_from_page(url):
    """从下载页面抓取◎年代字段"""
    if not url:
        return None
    try:
        resp = requests.get(url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        # 尝试GB2312解码(6v520.cc使用该编码)
        try:
            html = resp.content.decode("gb2312", errors="ignore")
        except:
            html = resp.text
        # 匹配◎年代 或 年份 字段
        for pattern in [r'◎\s*年\s*代[::]?\s*(\d{4})', r'年\s*份[::]?\s*(\d{4})']:
            m = re.search(pattern, html)
            if m:
                return m.group(1)
    except Exception as e:
        log(f"抓取页面年份失败 {url}: {e}", "WARN")
    return None


def get_movie_info_from_pending(movie_name):
    """从pending.json中查找电影对应的URL和预存年份

    年份来源优先级:
    1. 下载页面◎年代字段(网络抓取,最准确)
    2. pending.json 预存的 year 字段(monitor抓取时已提取)
    3. 目录名中的四位数字(不可靠,可能是上传日期)
    """
    pending_file = os.path.expanduser("~/.openclaw/scripts/movie-monitor/pending.json")
    if not os.path.exists(pending_file):
        return None
    try:
        with open(pending_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for task in data.get('tasks', []):
            title = task.get('title', '')
            # 从标题中提取《》内的电影名做核心名匹配
            name_m = re.search(r'《([^》]+)》', title)
            if not name_m:
                continue
            title_movie_name = name_m.group(1)
            title_core = get_core_movie_name(title_movie_name)
            movie_core = get_core_movie_name(movie_name)
            if title_core and movie_core and title_core == movie_core:
                return {
                    "url": task.get('url'),
                    "year": task.get('year'),
                    "title": title
                }
    except Exception as e:
        log(f"读取pending.json失败: {e}", "WARN")
    return None

def tmdb_scrape_movie(movie_name, movie_year, target_base_path):
    """从TMDB刮削电影元数据,生成Kodi标准的nfo和海报/背景图"""
    if not CONFIG.get("enable_scraping", False):
        return False

    api_key = CONFIG.get("tmdb_api_key")
    lang = CONFIG.get("tmdb_language", "zh-CN")
    base_url = "https://api.themoviedb.org/3"
    image_base_url = "https://image.tmdb.org/t/p/original"

    try:
        # 1. 搜索电影
        search_params = {
            "api_key": api_key,
            "query": movie_name,
            "language": lang,
            "page": 1
        }
        if movie_year:
            search_params["year"] = movie_year

        proxies = {"http": CONFIG.get("proxy"), "https": CONFIG.get("proxy")} if CONFIG.get("proxy") else None
        resp, _ = _tmdb_get(f"{base_url}/search/movie", proxies, params=search_params)
        if resp is None or resp.status_code != 200:
            log(f"TMDB搜索失败{'(代理亦失败)' if resp is None else f': HTTP {resp.status_code}'}", "WARN")
            return False

        search_result = resp.json()
        if not search_result.get("results"):
            log(f"TMDB未找到匹配电影: {movie_name}", "WARN")
            return False

        # 取第一个搜索结果
        movie_id = search_result["results"][0]["id"]

        # 2. 获取电影详情（不包含images，避免冗余字段）
        detail_params = {
            "api_key": api_key,
            "language": lang,
            "append_to_response": "credits,images"
        }
        resp, _ = _tmdb_get(f"{base_url}/movie/{movie_id}", proxies, params=detail_params)
        if resp is None or resp.status_code != 200:
            log(f"获取TMDB详情失败{'(-代理亦失败)' if resp is None else f': HTTP {resp.status_code}'}", "WARN")
            return False

        movie_detail = resp.json()
        images_data = movie_detail.get("images", {}) or {}
        all_backdrops = images_data.get("backdrops") or []
        all_logos = images_data.get("logos") or []
        all_cleararts = images_data.get("cleararts") or []
        all_character_arts = images_data.get("characterarts") or []
        all_posters = images_data.get("posters") or []

        # 3. 生成NFO文件(Kodi标准XML格式)
        base_name = os.path.splitext(target_base_path)[0]
        nfo_path = f"{base_name}.nfo"

        nfo_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<movie>
  <title>{movie_detail.get("title", movie_name)}</title>
  <originaltitle>{movie_detail.get("original_title", "")}</originaltitle>
  <sorttitle>{movie_detail.get("title", movie_name)}</sorttitle>
  <rating>{movie_detail.get("vote_average", 0)}</rating>
  <votes>{movie_detail.get("vote_count", 0)}</votes>
  <year>{movie_detail.get("release_date", "").split("-")[0] if movie_detail.get("release_date") else movie_year}</year>
  <outline>{movie_detail.get("overview", "")}</outline>
  <plot>{movie_detail.get("overview", "")}</plot>
  <runtime>{movie_detail.get("runtime", 0)}</runtime>
  <thumb>{image_base_url}{movie_detail.get("poster_path", "")}</thumb>
  <fanart>{image_base_url}{movie_detail.get("backdrop_path", "")}</fanart>
  <id>tmdb{movie_id}</id>
  <tmdbid>{movie_id}</tmdbid>
  <releasedate>{movie_detail.get("release_date", "")}</releasedate>
  <studio>{movie_detail.get("production_companies", [{}])[0].get("name", "") if movie_detail.get("production_companies") else ""}</studio>
  <mpaa>{movie_detail.get("certification", "")}</mpaa>
"""

        # 添加导演
        for crew in movie_detail.get("credits", {}).get("crew", []):
            if crew.get("job") == "Director":
                nfo_content += f"  <director>{crew.get('name', '')}</director>\n"

        # 添加演员
        for cast in movie_detail.get("credits", {}).get("cast", [])[:10]:  # 最多10个演员
            nfo_content += f"  <actor><name>{cast.get('name', '')}</name><role>{cast.get('character', '')}</role><thumb>{image_base_url}{cast.get('profile_path', '')}</thumb></actor>\n"

        # 添加流派
        for genre in movie_detail.get("genres", []):
            nfo_content += f"  <genre>{genre.get('name', '')}</genre>\n"

        nfo_content += "</movie>"

        # 写入NFO
        with open(nfo_path, "w", encoding="utf-8") as f:
            f.write(nfo_content)
        log(f"✓ 生成元数据: {os.path.basename(nfo_path)}")

        # 4. 下载海报（优先选中文语言）
        def pick_lang_image(images_list, lang="zh-CN"):
            # 优先返回指定语言的图片，其次返回第一张
            for img in images_list:
                if img.get("iso_639_1") == (lang if lang else "zh"):
                    return img
            return images_list[0] if images_list else None

        def _dl(img_key, img_list, suffix, lang_filter):
            img = pick_lang_image(img_list, lang_filter) if lang_filter else (img_list[0] if img_list else None)
            if not img or not img.get("file_path"):
                return
            path = f"{base_name}-{suffix}"
            # 图片下载使用专用代理（image_proxy），不影响其他网络访问
            img_proxies = {"http": CONFIG.get("image_proxy"), "https": CONFIG.get("image_proxy")} if CONFIG.get("image_proxy") else proxies
            resp, _ = _tmdb_get(f"{image_base_url}{img['file_path']}", img_proxies)
            if resp is None or resp.status_code != 200:
                log(f"下载{suffix}失败", "WARN")
                return
            with open(path, "wb") as f:
                f.write(resp.content)
            log(f"✓ 下载{suffix}: {os.path.basename(path)}")

        if all_posters:
            _dl("poster", all_posters, "poster.jpg", lang)
        if all_backdrops:
            _dl("fanart", all_backdrops, "fanart.jpg", lang)
        if all_logos:
            _dl("logo", all_logos, "logo.png", None)
        if all_cleararts:
            _dl("clearart", all_cleararts, "clearart.png", None)
        if all_character_arts:
            _dl("character", all_character_arts, "character.png", None)

        return True

    except Exception as e:
        log(f"TMDB刮削失败: {str(e)}", "WARN")
        return False

def extract_movie_info(filename, source_base=None):
    """从原始文件名/目录名提取电影名和年份

    名称提取:优先从《电影名》中提取
    年份提取:优先从详情页(◎年 代 2026)获取,其次从目录名中匹配
    """
    base_name = os.path.splitext(filename)[0]

    # 从《电影名》中提取核心名称
    name_match = re.search(r'《([^》]+)》', base_name)
    if name_match:
        movie_name = name_match.group(1)
    else:
        clean_name = base_name
        for keyword in GARBAGE_KEYWORDS + QUALITY_KEYWORDS:
            clean_name = re.sub(re.escape(keyword), '', clean_name, flags=re.IGNORECASE)
        clean_name = re.sub(r'\d{4}', '', clean_name)
        clean_name = re.sub(r'[.\-_·【】\[\]()()《》<>\\/\\|?*!@#$%^&+=,,]', ' ', clean_name)
        clean_name = re.sub(r'\s+', ' ', clean_name).strip()
        movie_name = clean_name.strip(' .,-_·')

    if not movie_name:
        return {"name": None, "year": None}

    # 年份提取:优先从详情页获取(◎年 代 格式)
    year = None
    if source_base:
        src_path = os.path.join(source_base, filename)
        if os.path.isdir(src_path):
            for root, _, files in os.walk(src_path):
                for f in files:
                    if f.endswith(('.html', '.txt', '.nfo')):
                        try:
                            with open(os.path.join(root, f), 'r', encoding='utf-8', errors='ignore') as fh:
                                content = fh.read()
                            for pattern in [r'◎\s*年\s*代[::]?\s*(\d{4})', r'年\s*份[::]?\s*(\d{4})']:
                                ym = re.search(pattern, content)
                                if ym:
                                    year = ym.group(1)
                                    break
                        except:
                            pass
                        if year:
                            break
                if year:
                    break

    # 备选:从目录名中提取年份
    if not year:
        year_match = re.search(r'(19|20)\d{2}', base_name)
        if year_match:
            year = year_match.group()

    return {
        "name": movie_name,
        "year": year
    }

def main():
    log("=" * 60)
    log("开始执行电影复制重命名任务")

    # 新增:检查关键目录是否正确挂载,未挂载直接暂停任务
    required_mounts = ["/mnt/public", "/mnt/media"]
    for mount_path in required_mounts:
        if not os.path.ismount(mount_path):
            log(f"❌ 关键目录未正确挂载: {mount_path},任务暂停执行!请检查NAS/115网盘的挂载状态后重试。", "ERROR")
            return

    # 检查源目录是否存在
    if not os.path.exists(CONFIG["source_dir"]):
        log(f"源目录不存在: {CONFIG['source_dir']}", "ERROR")
        return

    # 创建目标目录
    os.makedirs(CONFIG["target_dir"], exist_ok=True)

    # 加载已处理文件列表
    processed = load_processed()
    processed_list = processed["processed"]

    copied_count = 0
    skipped_count = 0

    # 遍历源目录
    for filename in os.listdir(CONFIG["source_dir"]):
        src_path = os.path.join(CONFIG["source_dir"], filename)

        # 如果是目录,处理目录里面的视频文件
        if os.path.isdir(src_path):
            # 跳过72小时未修改的旧目录，减少无效遍历
            dir_mtime = os.path.getmtime(src_path)
            if dir_mtime < time.time() - 3 * 86400:
                continue
            log(f"处理目录: {filename}")
            # 提取目录名的电影信息
            dir_movie_info = extract_movie_info(filename, CONFIG["source_dir"])
            movie_name = dir_movie_info["name"]
            movie_year = dir_movie_info["year"]

            # 从pending.json查找电影对应的下载页面URL和预存年份
            pending_info = get_movie_info_from_pending(movie_name)
            if pending_info:
                # 优先从下载页面抓取◎年代字段
                if pending_info.get('url'):
                    page_year = fetch_year_from_page(pending_info['url'])
                    if page_year:
                        log(f"年份(从页面抓取):《{movie_name}》{page_year} <- {pending_info['url']}")
                        movie_year = page_year
                    elif pending_info.get('year'):
                        # fallback 到预存的 year(monitor抓取时已提取)
                        log(f"年份(预存):《{movie_name}》{pending_info['year']}(页面抓取失败)")
                        movie_year = pending_info['year']
                elif pending_info.get('year'):
                    movie_year = pending_info['year']

            if not movie_name:
                log(f"无法从目录名提取电影名,跳过目录: {filename}", "WARN")
                skipped_count += 1
                continue

            # 新增:多目录模糊去重检查,任意一个目录已存在相同电影即跳过
            movie_exists = False
            # 先提取待同步电影的核心名(用于匹配)
            core_name = get_core_movie_name(movie_name)
            if not core_name:
                log(f"无法提取电影核心名,跳过: {movie_name}", "WARN")
                skipped_count += 1
                continue

            # 遍历所有去重检查目录
            for check_dir in CONFIG["deduplication_dirs"]:
                if not os.path.exists(check_dir):
                    log(f"去重目录不存在,跳过检查: {check_dir}", "WARN")
                    continue
                # 遍历目录下的所有文件和子目录
                for root, dirs, files in os.walk(check_dir):
                    # 检查是否有同名目录
                    for exist_dir in dirs:
                        exist_core_name = get_core_movie_name(exist_dir)
                        if exist_core_name == core_name:
                            log(f"检测到重复电影:《{movie_name}》已存在于目录 {check_dir}/{exist_dir},跳过同步")
                            movie_exists = True
                            break
                    if movie_exists:
                        break
                    # 检查是否有同名文件
                    for exist_file in files:
                        ext = os.path.splitext(exist_file)[1].lower()
                        if ext not in [".mp4", ".mkv", ".avi", ".rmvb", ".mov", ".flv", ".wmv", ".mpeg", ".mpg", ".iso"]:
                            continue
                        exist_core_name = get_core_movie_name(exist_file)
                        if exist_core_name == core_name:
                            log(f"检测到重复电影:《{movie_name}》已存在于目录 {check_dir},跳过同步")
                            movie_exists = True
                            break
                    if movie_exists:
                        break
                if movie_exists:
                    break

            if movie_exists:
                skipped_count += 1
                continue

            # 构建规范的目标目录名
            if movie_year:
                target_dir_name = f"{movie_name}({movie_year})"
            else:
                target_dir_name = movie_name

            # 处理目录重名
            target_dir_path = os.path.join(CONFIG["target_dir"], target_dir_name)
            counter = 1
            while os.path.exists(target_dir_path):
                target_dir_name = f"{movie_name}({movie_year})_{counter}" if movie_year else f"{movie_name}_{counter}"
                target_dir_path = os.path.join(CONFIG["target_dir"], target_dir_name)
                counter += 1

            # 创建目标目录
            os.makedirs(target_dir_path, exist_ok=True)
            log(f"创建目标目录: {target_dir_name}")

            # 遍历目录里面的文件
            video_count = 0
            for root, _, files in os.walk(src_path):
                for file_in_dir in files:
                    file_in_dir_path = os.path.join(root, file_in_dir)
                    ext = os.path.splitext(file_in_dir)[1].lower()

                    # 只处理视频文件
                    if ext not in [".mp4", ".mkv", ".avi", ".rmvb", ".mov", ".flv", ".wmv", ".mpeg", ".mpg", ".iso"]:
                        continue

                    # 新增:只处理72小时内新增的文件
                    file_mtime = os.path.getmtime(file_in_dir_path)
                    if file_mtime < time.time() - 3 * 86400:
                        log(f"跳过超过72小时的旧文件: {file_in_dir}")
                        continue

                    # 跳过已处理文件
                    process_key = f"{filename}/{file_in_dir}"
                    if process_key in processed_list:
                        log(f"跳过已处理文件: {file_in_dir}")
                        continue

                    # 构建目录内视频文件的规范名称：多集使用 S01E## 格式
                    season, episode = parse_episode_number(file_in_dir)
                    video_count += 1
                    if video_count > 1:
                        # 多集文件，优先用提取的集数，否则用序号递增
                        if episode:
                            ep_str = f"S{season:02d}E{episode:02d}"
                        else:
                            ep_str = f"S01E{video_count:02d}"
                    else:
                        ep_str = ""  # 单集电影不加集数后缀

                    if movie_year:
                        target_file_base = f"{movie_name}({movie_year}){ep_str}{ext}" if ep_str else f"{movie_name}({movie_year}){ext}"
                    else:
                        target_file_base = f"{movie_name}{ep_str}{ext}" if ep_str else f"{movie_name}{ext}"

                    target_file_path = os.path.join(target_dir_path, target_file_base)

                    # 复制文件
                    log(f"复制: {file_in_dir} -> {target_dir_name}/{target_file_base}")
                    try:
                        shutil.copy2(file_in_dir_path, target_file_path)
                        copied_count += 1
                        processed_list.append(process_key)
                        log(f"✓ 复制成功: {target_dir_name}/{target_file_base}")

                        # 新增:复制成功后自动刮削TMDB元数据,元数据生成到目标目录下
                        tmdb_scrape_movie(movie_name, movie_year, target_file_path)

                        # 新增:复制成功后重命名115云端文件夹及文件
                        rename_115_folder_and_file(filename, target_dir_name, target_file_base)

                    except Exception as e:
                        log(f"✗ 复制失败: {file_in_dir}, 错误: {str(e)}", "ERROR")
                        continue

            if video_count == 0:
                log(f"目录 {filename} 中未找到有效视频文件,删除空目标目录")
                os.rmdir(target_dir_path)
            continue

        # 处理单个文件
        ext = os.path.splitext(filename)[1].lower()

        # 跳过垃圾文件
        ext = os.path.splitext(filename)[1].lower()
        if ext in GARBAGE_EXTS:
            log(f"跳过垃圾文件: {filename}")
            skipped_count += 1
            continue

        # 新增:只处理72小时内新增的文件
        file_mtime = os.path.getmtime(src_path)
        if file_mtime < time.time() - 3 * 86400:
            log(f"跳过超过72小时的旧文件: {filename}")
            skipped_count += 1
            continue

        # 跳过已经处理过的文件
        if filename in processed_list:
            log(f"跳过已处理文件: {filename}")
            skipped_count += 1
            continue

        # 提取电影信息
        movie_info = extract_movie_info(filename, CONFIG["source_dir"])
        movie_name = movie_info["name"]
        movie_year = movie_info["year"]

        if not movie_name:
            log(f"无法提取电影名,跳过: {filename}", "WARN")
            skipped_count += 1
            continue

        # 新增:多目录模糊去重检查,任意一个目录已存在相同电影即跳过
        movie_exists = False
        # 先提取待同步电影的核心名(用于匹配)
        core_name = get_core_movie_name(movie_name)
        if not core_name:
            log(f"无法提取电影核心名,跳过: {movie_name}", "WARN")
            skipped_count += 1
            continue

        # 遍历所有去重检查目录
        for check_dir in CONFIG["deduplication_dirs"]:
            if not os.path.exists(check_dir):
                log(f"去重目录不存在,跳过检查: {check_dir}", "WARN")
                continue
            # 遍历目录下的所有文件(包括子目录)
            for root, _, files in os.walk(check_dir):
                for exist_file in files:
                    # 只检查视频文件
                    ext = os.path.splitext(exist_file)[1].lower()
                    if ext not in [".mp4", ".mkv", ".avi", ".rmvb", ".mov", ".flv", ".wmv", ".mpeg", ".mpg", ".iso"]:
                        continue
                    # 提取现有文件的核心名
                    exist_core_name = get_core_movie_name(exist_file)
                    # 核心名完全相等即视为同一部电影(大小写不敏感)
                    if exist_core_name == core_name:
                        log(f"检测到重复电影:《{movie_name}》已存在于目录 {check_dir},跳过同步")
                        movie_exists = True
                        break
                    if movie_exists:
                        break
                if movie_exists:
                    break
            if movie_exists:
                break

        if movie_exists:
            skipped_count += 1
            continue

        # 构建目标文件名
        if movie_year:
            target_base = f"{movie_name}({movie_year}){ext}"
        else:
            target_base = f"{movie_name}{ext}"

        # 处理重名
        target_path = os.path.join(CONFIG["target_dir"], target_base)
        counter = 1
        while os.path.exists(target_path):
            base, ext = os.path.splitext(target_base)
            target_base = f"{base}_{counter}{ext}"
            target_path = os.path.join(CONFIG["target_dir"], target_base)
            counter += 1

        # 复制文件
        log(f"复制: {filename} -> {target_base}")
        try:
            shutil.copy2(src_path, target_path)
            copied_count += 1
            processed_list.append(filename)
            log(f"✓ 复制成功: {target_base}")

            # 新增:复制成功后自动刮削TMDB元数据
            tmdb_scrape_movie(movie_name, movie_year, target_path)

            # 新增:复制成功后重命名115云端文件（单文件场景）
            _rename_115(filename, target_base, CLOUD_CID)

        except Exception as e:
            log(f"✗ 复制失败: {filename}, 错误: {str(e)}", "ERROR")
            continue

    # 保存处理记录
    save_processed(processed_list)

    log(f"任务完成: 复制 {copied_count} 个文件,跳过 {skipped_count} 个文件")
    log("=" * 60)

if __name__ == "__main__":
    main()
