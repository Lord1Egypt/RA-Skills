#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电影下载完整流程
1. 从6v520抓取电影
2. 添加到115离线下载
3. 等待下载完成
4. 从115下载到本地NAS (/mnt/media/115)
5. 重命名文件
"""

import os
import sys
import json
import time
from datetime import datetime, timedelta

# 添加脚本目录到路径
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from movie_monitor_simple import MovieMonitor, CONFIG as MONITOR_CONFIG
from download_from_115 import DownloadFrom115, CONFIG as DOWNLOAD_CONFIG
from client_115 import Client115


class MoviePipeline:
    def __init__(self):
        self.monitor = MovieMonitor()
        self.downloader = DownloadFrom115()
        self.log_messages = []
        
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        self.log_messages.append(log_entry)
        print(log_entry)
        
    def step1_fetch_and_add(self):
        """步骤1: 抓取电影并添加到115离线下载"""
        self.log("=" * 60)
        self.log("步骤1: 抓取电影并添加到115离线下载")
        self.log("=" * 60)
        
        # 先处理待处理任务（重命名之前下载完成的）
        self.monitor.process_pending_tasks()
        
        # 抓取电影
        movies = self.monitor.fetch_movies()
        if not movies:
            self.log("没有新电影")
            return False
        
        # 过滤已处理的电影
        new_movies = []
        for movie in movies:
            import hashlib
            movie_id = hashlib.md5(movie["title"].encode()).hexdigest()
            if movie_id not in self.monitor.processed_movies["processed"]:
                new_movies.append(movie)
                self.monitor.processed_movies["processed"].append(movie_id)
        
        if not new_movies:
            self.log("没有未处理的新电影")
            return False
        
        self.log(f"发现 {len(new_movies)} 部新电影")

        # 评分过滤：只有IMDb或豆瓣评分>=6才下载
        RATING_THRESHOLD = 6.0
        rated_movies = []
        skipped_low_rating = []
        for movie in new_movies:
            douban = movie.get('douban_rating')
            imdb = movie.get('imdb_rating')
            if (douban is not None and douban >= RATING_THRESHOLD) or (imdb is not None and imdb >= RATING_THRESHOLD):
                rated_movies.append(movie)
            else:
                d_str = f"{douban}" if douban is not None else "无"
                i_str = f"{imdb}" if imdb is not None else "无"
                skipped_low_rating.append((movie['title'], d_str, i_str))

        skipped_count = len(skipped_low_rating)
        if skipped_count > 0:
            self.log(f"评分过低（豆瓣<6 且 IMDb<6）跳过 {skipped_count} 部：")
            for title, d, i in skipped_low_rating:
                self.log(f"  弃: {title}（豆瓣:{d} IMDb:{i}）", "WARN")
        if not rated_movies:
            self.log("没有评分达标的新电影")
            return False
        self.log(f"评分达标 {len(rated_movies)} 部，开始添加到115...")

        # 添加到115
        for movie in rated_movies:
            best_magnet = self.monitor.select_best_magnet(movie["magnets"])
            if not best_magnet:
                self.log(f"《{movie['title']}》- 无可用磁力链接", "WARN")
                continue
            
            result = self.monitor.add_to_115(best_magnet["magnet"], movie["title"], movie.get('year'), movie.get('url'))
            
            if result.get('success'):
                self.monitor.added_movies.append({
                    "title": movie["title"],
                    "quality": best_magnet["quality"],
                    "rating": movie.get('rating'),
                    "rating_source": movie.get('rating_source'),
                    "douban_rating": movie.get('douban_rating'),
                    "imdb_rating": movie.get('imdb_rating'),
                    "year": movie.get('year'),
                    "target_name": result.get('target_name', movie["title"]),
                    "renamed": result.get('renamed', False),
                    "magnet": best_magnet["magnet"]
                })
                # 等待10秒让任务启动
                time.sleep(10)
            else:
                self.monitor.failed_movies.append({
                    "title": movie["title"],
                    "error": result.get('error', '未知错误')
                })
        
        self.monitor.save_state()
        self.monitor.save_pending()
        
        self.log(f"步骤1完成: 成功添加 {len(self.monitor.added_movies)} 部，失败 {len(self.monitor.failed_movies)} 部")
        return len(self.monitor.added_movies) > 0
    
    def step2_download_from_115(self):
        """步骤2: 从115下载文件到本地NAS"""
        self.log("=" * 60)
        self.log("步骤2: 从115下载文件到本地NAS")
        self.log("=" * 60)
        
        # 检查115登录状态
        if not self.downloader.client.is_logged_in():
            self.log("115未登录，无法下载", "ERROR")
            return False
        
        # 检查并下载
        self.downloader.check_and_download()
        
        return True
    
    def step3_rename_local_files(self):
        """步骤3: 重命名本地文件"""
        self.log("=" * 60)
        self.log("步骤3: 重命名本地文件")
        self.log("=" * 60)
        
        download_dir = DOWNLOAD_CONFIG["local_download_dir"]
        if not os.path.exists(download_dir):
            self.log(f"下载目录不存在: {download_dir}", "ERROR")
            return
        
        # 获取已下载但未重命名的任务
        pending_downloads = [t for t in self.downloader.pending_tasks["tasks"] 
                            if t.get("downloaded") and not t.get("renamed")]
        
        if not pending_downloads:
            self.log("没有需要重命名的文件")
            return
        
        self.log(f"需要重命名 {len(pending_downloads)} 个文件")
        
        for task in pending_downloads:
            old_path = task.get("local_path")
            old_name = task.get("target_name")
            
            # 尝试从电影信息中提取更好的文件名
            # 这里可以根据需要实现更复杂的重命名逻辑
            # 例如: 电影名(年份).分辨率.格式
            
            # 简单的重命名示例：如果文件名包含乱码或过长，进行清理
            new_name = self._clean_filename(old_name)
            
            if new_name != old_name:
                new_path = os.path.join(download_dir, new_name)
                
                # 避免覆盖
                base, ext = os.path.splitext(new_name)
                counter = 1
                while os.path.exists(new_path):
                    new_name = f"{base}_{counter}{ext}"
                    new_path = os.path.join(download_dir, new_name)
                    counter += 1
                
                try:
                    os.rename(old_path, new_path)
                    self.log(f"✓ 重命名: {old_name} -> {new_name}", "SUCCESS")
                    task["renamed"] = True
                    task["renamed_name"] = new_name
                    task["final_path"] = new_path
                except Exception as e:
                    self.log(f"✗ 重命名失败: {e}", "ERROR")
            else:
                task["renamed"] = True
                task["final_path"] = old_path
        
        self.downloader.save_pending()
        self.log(f"步骤3完成")
    
    def _clean_filename(self, filename):
        """清理文件名"""
        import re
        
        # 移除非法字符
        filename = re.sub(r'[<>:"/\\|?*]', '', filename)
        
        # 限制长度
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200 - len(ext)] + ext
        
        return filename.strip()
    
    def send_notification(self):
        """发送通知"""
        message = "🎬 电影下载流程完成\n\n"
        
        # 添加新电影信息
        if self.monitor.added_movies:
            message += "📥 新添加到115:\n"
            for m in self.monitor.added_movies[:5]:  # 最多显示5个
                message += f"  • {m['title']} ({m['quality']})\n"
            if len(self.monitor.added_movies) > 5:
                message += f"  ... 还有 {len(self.monitor.added_movies) - 5} 部\n"
            message += "\n"
        
        # 添加下载信息
        downloaded = [t for t in self.downloader.pending_tasks["tasks"]
                     if t.get("downloaded") and t.get("downloaded_time", "") > (datetime.now() - timedelta(days=1)).isoformat()]
        if downloaded:
            message += f"📂 下载到NAS: {len(downloaded)} 个文件\n"
            message += f"   目录: /mnt/media/115\n\n"
        
        # 添加失败信息
        if self.monitor.failed_movies:
            message += f"⚠️ 添加失败: {len(self.monitor.failed_movies)} 部\n\n"
        
        # 添加待处理信息
        pending = len([t for t in self.downloader.pending_tasks["tasks"] if not t.get("downloaded")])
        if pending > 0:
            message += f"⏳ 等待115下载完成: {pending} 个文件\n"
            message += "   将在下次运行时继续下载\n"
        
        print(f"\n{'='*50}\n{message}\n{'='*50}\n")
        
        # 保存到通知文件
        notify_file = os.path.expanduser("~/.openclaw/scripts/movie-monitor/pipeline_notify.txt")
        with open(notify_file, "w", encoding="utf-8") as f:
            f.write(message)
    
    def run(self, mode="full"):
        """
        运行完整流程
        
        参数:
            mode: "full" - 完整流程, "monitor" - 只监控添加, "download" - 只下载
        """
        self.log("=" * 60)
        self.log("🎬 电影下载流水线启动")
        self.log("=" * 60)
        
        try:
            if mode in ["full", "monitor"]:
                self.step1_fetch_and_add()
            
            if mode in ["full", "download"]:
                self.step2_download_from_115()
                self.step3_rename_local_files()
            
            self.send_notification()
            
        except Exception as e:
            self.log(f"执行出错: {e}", "ERROR")
            import traceback
            self.log(traceback.format_exc(), "ERROR")
        
        self.log("=" * 60)
        self.log("流水线执行完成")
        self.log("=" * 60)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="电影下载流水线")
    parser.add_argument("--mode", choices=["full", "monitor", "download"], default="full",
                       help="运行模式: full=完整流程, monitor=只监控添加, download=只下载")
    args = parser.parse_args()
    
    pipeline = MoviePipeline()
    pipeline.run(mode=args.mode)