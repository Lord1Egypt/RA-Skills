#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电影监控脚本 - 下载 6v520 当日更新的所有电影
自动选择最优画质（4K > 1080p > 720p）

修复内容:
1. 改进 115 文件查找和重命名逻辑
2. 修复 QQ 通知逻辑，区分"无新电影"和"下载失败"
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import time
import os
import sys
from datetime import datetime, timedelta
import hashlib

# 配置
CONFIG = {
    "target_url": "https://www.6v520.cc/gvod/zx.html",
    "save_dir": "/auto_download",
    "log_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/movie_monitor.log"),
    "state_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/state.json"),
    "pending_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/pending.json"),  # 待处理任务
    "notify_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/notify.txt"),
    "script_dir": os.path.expanduser("~/.openclaw/scripts/movie-monitor"),
}

class MovieMonitor:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        self.processed_movies = self.load_state()
        self.pending_tasks = self.load_pending()  # 待处理任务（已添加但未重命名）
        self.log_messages = []
        self.added_movies = []  # 本次新添加的电影
        self.renamed_movies = []  # 本次成功重命名的电影
        self.failed_movies = []  # 添加失败的电影
        
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        self.log_messages.append(log_entry)
        print(log_entry)
        
    def load_state(self):
        if os.path.exists(CONFIG["state_file"]):
            try:
                with open(CONFIG["state_file"], "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {"processed": [], "last_run": None}
        
    def save_state(self):
        self.processed_movies["last_run"] = datetime.now().isoformat()
        if len(self.processed_movies["processed"]) > 1000:
            self.processed_movies["processed"] = self.processed_movies["processed"][-1000:]
        with open(CONFIG["state_file"], "w", encoding="utf-8") as f:
            json.dump(self.processed_movies, f, ensure_ascii=False, indent=2)
    
    def load_pending(self):
        """加载待处理任务（已添加但未重命名）"""
        if os.path.exists(CONFIG["pending_file"]):
            try:
                with open(CONFIG["pending_file"], "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {"tasks": [], "last_check": None}
    
    def save_pending(self):
        """保存待处理任务"""
        self.pending_tasks["last_check"] = datetime.now().isoformat()
        # 清理超过7天的任务
        cutoff = (datetime.now() - timedelta(days=7)).isoformat()
        self.pending_tasks["tasks"] = [
            t for t in self.pending_tasks["tasks"] 
            if t.get("added_time", "") > cutoff
        ]
        with open(CONFIG["pending_file"], "w", encoding="utf-8") as f:
            json.dump(self.pending_tasks, f, ensure_ascii=False, indent=2)
            
    def fetch_movies(self):
        """抓取 6v520 电影列表"""
        self.log(f"开始抓取电影列表：{CONFIG['target_url']}")
        
        try:
            response = self.session.get(CONFIG["target_url"], timeout=30)
            try:
                html = response.content.decode("gb2312", errors="ignore")
            except:
                html = response.text
            
            soup = BeautifulSoup(html, "html.parser")
            movies = []
            
            # 查找三天内更新的电影
            today = datetime.now()
            three_days_ago = today - timedelta(days=3)
            
            for link_elem in soup.select('a[href^="/dy/"]'):
                title = link_elem.get_text(strip=True)
                link = link_elem.get("href", "")
                
                if not title or link == "/dy/" or len(title) < 2:
                    continue
                
                # 优先从页面提取置顶更新日期（[MM-DD]格式），其次从URL提取原始发布日期
                movie_date = None
                # 查找父元素中的日期标记
                parent_elem = link_elem.parent
                if parent_elem:
                    parent_text = parent_elem.get_text(strip=True)
                    page_date_match = re.search(r'\[(\d{2})-(\d{2})\]', parent_text)
                    if page_date_match:
                        month, day = page_date_match.groups()
                        current_year = datetime.now().year
                        # 处理跨年情况：如果当前是1月，日期是12月的，说明是去年的
                        if datetime.now().month == 1 and month == '12':
                            movie_year = current_year - 1
                        else:
                            movie_year = current_year
                        try:
                            movie_date = datetime.strptime(f"{movie_year}-{month}-{day}", "%Y-%m-%d")
                        except:
                            pass
                
                # 如果页面日期提取失败，回退到URL原始日期
                if not movie_date:
                    date_match = re.search(r'/dy/(\d{4}-\d{2}-\d{2})/', link)
                    if not date_match:
                        continue
                    try:
                        movie_date = datetime.strptime(date_match.group(1), "%Y-%m-%d")
                    except:
                        continue
                
                # 判断是否在近3天内
                if movie_date < three_days_ago:
                    continue
                
                detail_url = f"https://www.6v520.cc{link}"
                movie_info = self.extract_movie_info(detail_url)
                
                if movie_info["magnets"]:
                    movies.append({
                        "title": title,
                        "magnets": movie_info["magnets"],
                        "rating": movie_info["rating"],
                        "rating_source": movie_info["rating_source"],
                        "douban_rating": movie_info["douban_rating"],
                        "imdb_rating": movie_info["imdb_rating"],
                        "year": movie_info["year"],
                        "url": detail_url
                    })
                    
            self.log(f"找到 {len(movies)} 部近 3 天更新的电影")
            return movies
            
        except Exception as e:
            self.log(f"抓取失败：{str(e)}", "ERROR")
            return []
            
    def extract_movie_info(self, url):
        """从详情页提取电影信息"""
        try:
            response = self.session.get(url, timeout=10)
            try:
                html = response.content.decode("gb2312", errors="ignore")
            except:
                html = response.text
            
            soup = BeautifulSoup(html, "html.parser")
            
            # 提取评分（豆瓣和IMDb分别记录）
            douban_rating = None
            imdb_rating = None
            douban_match = re.search(r'豆瓣评分[：:\s]*([\d.]+)', html)
            if douban_match:
                douban_rating = float(douban_match.group(1))
            imdb_match = re.search(r'IMDb评分[：:\s]*([\d.]+)', html)
            if imdb_match:
                imdb_rating = float(imdb_match.group(1))
            # 优先取豆瓣评分（用于展示）
            rating = douban_rating if douban_rating is not None else imdb_rating
            rating_source = "豆瓣" if douban_rating is not None else ("IMDb" if imdb_rating is not None else None)
            
            # 提取年代
            year = None
            year_patterns = [
                r'◎\s*年\s*代 [：:]\s*(\d{4})',
                r'年\s*份 [：:]\s*(\d{4})',
                r'上\s*映\s*日\s*期 [：:]\s*(\d{4})',
            ]
            for pattern in year_patterns:
                year_match = re.search(pattern, html)
                if year_match:
                    year = year_match.group(1)
                    break
            
            # 提取磁力链接
            magnet_links = []
            for a in soup.select('a[href^="magnet:"]'):
                magnet = a.get("href", "")
                text = a.get_text(strip=True).lower()
                
                quality = "unknown"
                if "4k" in text or "2160p" in text or "uhd" in text:
                    quality = "4K"
                elif "1080p" in text or "fhd" in text:
                    quality = "1080p"
                elif "720p" in text:
                    quality = "720p"
                    
                magnet_links.append({"magnet": magnet, "quality": quality})
            
            return {
                "rating": rating,
                "rating_source": rating_source,
                "douban_rating": douban_rating,
                "imdb_rating": imdb_rating,
                "year": year,
                "magnets": magnet_links
            }
        except Exception as e:
            return {"rating": None, "rating_source": None, "year": None, "magnets": []}
            
    def select_best_magnet(self, magnets):
        """选择最佳画质，过滤垃圾广告链接"""
        quality_order = {"4K": 0, "1080p": 1, "720p": 2, "unknown": 3}
        # 垃圾关键词过滤（只要不包含这些明确垃圾关键词的都放行）
        spam_keywords = ["新片合集发布", "社区地址", "核工厂", "1024", "1022", "找樂子", "注册", "最新地址", "欢迎您", ".mht", ".url", ".html", "论坛", "步兵", "骑兵", "福利", "导航"]
        
        filtered_magnets = []
        for magnet in magnets:
            magnet_text = magnet.get("text", "").lower()
            magnet_url = magnet["magnet"].lower()
            
            # 过滤包含垃圾关键词的链接
            if any(keyword.lower() in magnet_text for keyword in spam_keywords) or \
               any(keyword.lower() in magnet_url for keyword in spam_keywords):
                continue
                
            filtered_magnets.append(magnet)
        
        if not filtered_magnets:
            return None
            
        sorted_magnets = sorted(filtered_magnets, key=lambda x: quality_order.get(x["quality"], 3))
        return sorted_magnets[0]
        
    def extract_magnet_hash(self, magnet):
        """从磁力链接提取 hash 值（用于追踪文件）"""
        # 磁力链接格式：magnet:?xt=urn:btih:HASH&...
        hash_match = re.search(r'btih:([a-zA-Z0-9]{40})', magnet)
        if hash_match:
            return hash_match.group(1).lower()
        return None
        
    def add_to_115(self, magnet, title, year=None, url=None):
        """
        添加到 115 离线下载，下载完成后重命名文件

        返回:
            {
                "success": True/False,  # 下载任务是否成功添加
                "renamed": True/False,  # 是否成功重命名
                "target_name": str,     # 目标文件名
                "error": str,           # 错误信息（如果有）
            }
        """
        from client_115 import Client115
        
        # 从原始标题中提取《电影名》
        name_match = re.search(r'《([^》]+)》', title)
        if name_match:
            clean_name = name_match.group(1)
        else:
            # 没有书名号，移除画质/类型前缀作为清理
            clean_name = re.sub(r'^\d{4}[^《]*', '', title)  # 移除开头的年份+类型
            clean_name = re.sub(r'\d+p\.?', '', clean_name)  # 移除画质
            clean_name = re.sub(r'\.?(HD|BD|WEB-DL|4K|2160p|1080p|720p|HDR).*$', '', clean_name, flags=re.IGNORECASE)
            clean_name = re.sub(r'\[.*?\]', '', clean_name)  # 移除方括号内容
            clean_name = clean_name.strip('. -_')
        
        # 构建目标文件名：电影名(年代)
        if year:
            target_name = f"{clean_name}({year})"
        else:
            target_name = clean_name
        
        # 清理文件名中的非法字符
        target_name = re.sub(r'[<>:"/\\|？*]', '', target_name)
        
        self.log(f"准备添加到 115: {title} -> 目标文件名：{target_name}")
        
        client = Client115()
        
        # 检查登录状态
        if not client.is_logged_in():
            self.log("115 未登录，尝试加载 cookie...", "ERROR")
            return {"success": False, "error": "115 未登录"}
            
        # 添加下载任务
        result = client.add_offline_download(magnet, CONFIG["save_dir"])
        
        if not result.get("success"):
            self.log(f"115 添加失败：{result.get('error')}", "ERROR")
            return {"success": False, "error": result.get('error')}
        
        self.log(f"✓ 下载任务已添加：{title}", "SUCCESS")
        
        # 提取磁力链接 hash 用于追踪文件
        magnet_hash = self.extract_magnet_hash(magnet)
        self.log(f"磁力链接 hash: {magnet_hash[:16]}..." if magnet_hash else "无法提取 hash")
        
        # 短暂等待让任务开始（10秒）
        self.log(f"等待任务启动（10秒）...")
        time.sleep(10)
        
        # 记录到待处理任务列表，下次运行时检查并重命名
        self.pending_tasks["tasks"].append({
            "title": title,
            "target_name": target_name,
            "magnet_hash": magnet_hash,
            "added_time": datetime.now().isoformat(),
            "renamed": False,
            "year": year,        # 来自下载页◎年代字段
            "url": url,          # 下载页面URL，用于复制重命名时抓取年份
        })
        self.save_pending()
        
        self.log(f"✓ 已记录待处理任务，下次运行时将检查并重命名", "SUCCESS")
        return {"success": True, "renamed": False, "moved": False, "target_name": target_name,
                "note": "下载任务已添加，将在下次运行时检查并重命名"}
    
    def process_pending_tasks(self):
        """处理待处理任务（检查下载完成并重命名）"""
        from client_115 import Client115
        
        if not self.pending_tasks["tasks"]:
            return
        
        self.log(f"检查 {len(self.pending_tasks['tasks'])} 个待处理任务...")
        
        client = Client115()
        if not client.is_logged_in():
            self.log("115 未登录，跳过待处理任务检查", "WARN")
            return
        
        # 获取云下载目录
        cloud_cid = client.get_cloud_download_cid()
        
        # 获取云下载目录中的文件列表
        try:
            recent_files = client.list_files(cid=cloud_cid, limit=50)
            self.log(f"云下载目录中有 {len(recent_files)} 个文件/目录")
        except Exception as e:
            self.log(f"获取文件列表失败: {e}", "ERROR")
            return
        
        # 检查每个待处理任务
        updated_tasks = []
        for task in self.pending_tasks["tasks"]:
            if task.get("renamed"):
                updated_tasks.append(task)
                continue
            
            title = task["title"]
            target_name = task["target_name"]
            magnet_hash = task.get("magnet_hash", "")
            
            self.log(f"查找任务: {title}")
            
            # 在云下载目录中查找匹配的文件
            found_file = None
            for file_info in recent_files:
                file_name = file_info.get("file_name", "")
                
                # 使用磁力链接hash匹配
                if magnet_hash and magnet_hash.lower() in file_name.lower():
                    found_file = file_info
                    self.log(f"✓ 找到文件（hash匹配）：{file_name}", "SUCCESS")
                    break
                # 或使用标题关键词匹配
                elif title[:6] in file_name:
                    found_file = file_info
                    self.log(f"✓ 找到文件（标题匹配）：{file_name}", "SUCCESS")
                    break
            
            if found_file:
                file_id = found_file.get("file_id")
                file_name = found_file.get("file_name")
                
                if file_id:
                    self.log(f"正在重命名: {file_name} -> {target_name}")
                    rename_result = client.rename_file(file_id, target_name)
                    
                    if rename_result.get("success"):
                        self.log(f"✓ 重命名成功：{target_name}", "SUCCESS")
                        task["renamed"] = True
                        task["actual_name"] = target_name
                        self.renamed_movies.append({
                            "title": title,
                            "target_name": target_name,
                            "old_name": file_name,
                        })
                    else:
                        self.log(f"⚠ 重命名失败：{rename_result.get('error')}", "WARN")
                        task["rename_error"] = rename_result.get('error')
            else:
                self.log(f"⚠ 未找到文件，可能还在下载中: {title}", "WARN")
            
            updated_tasks.append(task)
        
        self.pending_tasks["tasks"] = updated_tasks
        self.save_pending()
        
        if self.renamed_movies:
            self.log(f"✓ 成功重命名 {len(self.renamed_movies)} 个文件")
            
    def send_qq_notification(self, has_new_movies):
        """
        发送 QQ 通知
        
        参数:
            has_new_movies: 是否有新电影（即使下载失败）
        """
        if not has_new_movies:
            # 真的没有新电影
            message = "🎬 电影监控任务完成\n\n近 3 天没有新增电影。"
        elif not self.added_movies:
            # 有新电影但都下载失败了
            message = "🎬 电影监控任务完成\n\n"
            message += f"发现 {len(self.failed_movies)} 部新电影，但添加到 115 失败：\n\n"
            for movie in self.failed_movies:
                message += f"❌ {movie['title']}\n"
                message += f"   原因：{movie.get('error', '未知')}\n\n"
            message += "请检查 115 登录状态或网络连接。"
        else:
            # 有成功添加的电影
            message = "🎬 近 3 天新增电影：\n\n"
            for movie in self.added_movies:
                rating_str = f"{movie['rating_source']} {movie['rating']}" if movie.get('rating') else "无评分"
                year_str = f"{movie['year']}" if movie.get('year') else "未知"
                target_name = movie.get('target_name', movie['title'])
                
                # 构建状态字符串
                if movie.get('renamed'):
                    status_str = "✓ 已重命名"
                else:
                    status_str = "⚠ 未重命名"
                
                message += f"📽 {movie['title']}\n"
                message += f"   年代：{year_str}\n"
                message += f"   评分：{rating_str}\n"
                message += f"   画质：{movie['quality']}\n"
                message += f"   文件名：{target_name}\n"
                message += f"   状态：已添加 {status_str}\n\n"
            
            if self.failed_movies:
                message += f"\n⚠ 另有 {len(self.failed_movies)} 部添加失败\n"
            
            message += f"\n✅ 共成功添加 {len(self.added_movies)} 部电影"
            
            # 添加重命名信息
            if self.renamed_movies:
                message += f"\n\n📝 本次重命名 {len(self.renamed_movies)} 个文件：\n"
                for m in self.renamed_movies:
                    message += f"  ✓ {m['old_name']} → {m['target_name']}\n"
            
            # 添加待处理任务信息
            pending_count = len([t for t in self.pending_tasks["tasks"] if not t.get("renamed")])
            if pending_count > 0:
                message += f"\n⏳ 还有 {pending_count} 个文件等待下载完成（将在下次运行时重命名）"
        
        print(f"\n=== QQ 通知 ===\n{message}\n==============\n")
        
        with open(CONFIG["notify_file"], "w", encoding="utf-8") as f:
            f.write(message)
            
        self.log(f"QQ 通知已准备")
        return message
        
    def run(self):
        """主执行流程"""
        self.log("=" * 50)
        self.log("开始执行电影监控任务")
        
        # 0. 先处理待处理任务（检查之前添加的电影是否已下载完成）
        self.process_pending_tasks()
        
        # 1. 抓取今日更新的电影
        movies = self.fetch_movies()
        
        if not movies:
            self.log("今日没有新电影", "WARN")
            self.send_qq_notification(has_new_movies=False)
            self.save_state()
            self.save_log()
            return
            
        # 2. 过滤已处理的电影
        new_movies = []
        for movie in movies:
            movie_id = hashlib.md5(movie["title"].encode()).hexdigest()
            if movie_id not in self.processed_movies["processed"]:
                new_movies.append(movie)
                self.processed_movies["processed"].append(movie_id)
                
        self.log(f"新电影：{len(new_movies)} 部")
        
        if not new_movies:
            self.log("没有未处理的新电影")
            self.send_qq_notification(has_new_movies=False)
            self.save_state()
            self.save_log()
            return
        
        # 3. 添加到 115（下载所有新电影）
        has_new_movies = True  # 标记有新电影
        
        for movie in new_movies:
            best_magnet = self.select_best_magnet(movie["magnets"])
            if not best_magnet:
                self.log(f"《{movie['title']}》- 无可用磁力链接", "WARN")
                continue
            
            rating_info = f"{movie['rating_source']} {movie['rating']}" if movie.get('rating') else "无评分"
            year_info = f"{movie['year']}" if movie.get('year') else "未知年代"
            self.log(f"《{movie['title']}》- {rating_info} - {year_info} - 画质：{best_magnet['quality']}")
                
            result = self.add_to_115(best_magnet["magnet"], movie["title"], movie.get('year'))
            
            if result.get('success'):
                self.added_movies.append({
                    "title": movie["title"],
                    "quality": best_magnet["quality"],
                    "rating": movie.get('rating'),
                    "rating_source": movie.get('rating_source'),
                    "year": movie.get('year'),
                    "target_name": result.get('target_name', movie["title"]),
                    "renamed": result.get('renamed', False),
                    "moved": result.get('moved', False),
                    "magnet": best_magnet["magnet"]
                })
            else:
                self.failed_movies.append({
                    "title": movie["title"],
                    "error": result.get('error', '未知错误')
                })
            
            time.sleep(1)  # 避免请求过快
            
        # 4. 发送通知
        self.send_qq_notification(has_new_movies=has_new_movies)
        
        # 5. 保存状态和日志
        self.save_state()
        self.save_log()
        
        self.log(f"任务执行完成：成功{len(self.added_movies)}部，失败{len(self.failed_movies)}部")
        
    def save_log(self):
        log_path = CONFIG["log_file"]
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            for msg in self.log_messages:
                f.write(msg + "\n")
            f.write("\n")


if __name__ == "__main__":
    # 确保脚本目录存在
    os.makedirs(CONFIG["script_dir"], exist_ok=True)
    
    monitor = MovieMonitor()
    monitor.run()
