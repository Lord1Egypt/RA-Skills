#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从115网盘下载文件到本地NAS
支持监控离线下载完成状态、下载文件、重命名
"""

import requests
import json
import os
import time
from datetime import datetime, timedelta
from client_115 import Client115

# 配置
CONFIG = {
    "local_download_dir": "/mnt/media/115",  # 本地下载目录
    "pending_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/download_pending.json"),
    "log_file": os.path.expanduser("~/.openclaw/scripts/movie-monitor/download_from_115.log"),
    "min_free_space_gb": 50,  # 最小剩余空间(GB)
}


class DownloadFrom115:
    def __init__(self):
        self.client = Client115()
        self.pending_tasks = self.load_pending()
        self.log_messages = []
        
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        self.log_messages.append(log_entry)
        print(log_entry)
        
    def load_pending(self):
        """加载待下载任务"""
        if os.path.exists(CONFIG["pending_file"]):
            try:
                with open(CONFIG["pending_file"], "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                pass
        return {"tasks": [], "last_check": None}
    
    def save_pending(self):
        """保存待下载任务"""
        self.pending_tasks["last_check"] = datetime.now().isoformat()
        # 清理已完成超过7天的任务
        cutoff = (datetime.now() - timedelta(days=7)).isoformat()
        self.pending_tasks["tasks"] = [
            t for t in self.pending_tasks["tasks"]
            if not (t.get("completed") and t.get("completed_time", "") < cutoff)
        ]
        with open(CONFIG["pending_file"], "w", encoding="utf-8") as f:
            json.dump(self.pending_tasks, f, ensure_ascii=False, indent=2)
    
    def check_disk_space(self):
        """检查磁盘空间"""
        try:
            stat = os.statvfs(CONFIG["local_download_dir"])
            free_gb = (stat.f_bavail * stat.f_frsize) / (1024**3)
            return free_gb >= CONFIG["min_free_space_gb"], free_gb
        except:
            return False, 0
    
    def get_download_url(self, pickcode):
        """
        获取文件的下载链接
        115的下载需要先获取下载地址
        """
        try:
            # 使用115的webapi下载接口
            api_url = "https://webapi.115.com/files/download"
            params = {
                "pickcode": pickcode,  # 115使用pickcode作为文件标识
            }
            resp = self.client.session.get(api_url, params=params, timeout=10)
            data = resp.json()

            if data.get("state"):
                # 获取下载链接
                download_url = data.get("file_url")
                if download_url:
                    return {"success": True, "url": download_url}

            return {"success": False, "error": data.get("msg", "获取下载链接失败")}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def download_file(self, file_info, target_path):
        """
        下载单个文件
        
        参数:
            file_info: 文件信息（包含file_id, file_name等）
            target_path: 本地保存路径
        """
        file_id = file_info.get("file_id")
        file_name = file_info.get("file_name", "unknown")
        
        # 从原始数据中获取 pickcode (pc字段)
        raw_data = file_info.get("_raw", {})
        pickcode = raw_data.get("pc") if raw_data else None
        
        if not pickcode:
            self.log(f"无法获取 pickcode，跳过: {file_name}", "ERROR")
            return False
        
        self.log(f"开始下载: {file_name}")
        
        # 获取下载链接
        url_result = self.get_download_url(pickcode)
        if not url_result.get("success"):
            self.log(f"获取下载链接失败: {url_result.get('error')}", "ERROR")
            return False
        
        download_url = url_result.get("url")
        
        # 下载文件
        try:
            resp = self.client.session.get(download_url, stream=True, timeout=300)
            total_size = int(resp.headers.get('content-length', 0))
            
            downloaded = 0
            with open(target_path, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        # 每100MB打印一次进度
                        if downloaded % (100 * 1024 * 1024) == 0:
                            progress = (downloaded / total_size * 100) if total_size > 0 else 0
                            self.log(f"下载进度: {progress:.1f}% ({downloaded/(1024**2):.0f}MB / {total_size/(1024**2):.0f}MB)")
            
            self.log(f"✓ 下载完成: {file_name}", "SUCCESS")
            return True
            
        except Exception as e:
            self.log(f"下载失败: {e}", "ERROR")
            # 清理未完成的文件
            if os.path.exists(target_path):
                os.remove(target_path)
            return False
    
    def check_and_download(self):
        """
        检查115云下载目录，下载已完成的文件
        """
        # 两次尝试登录
        if not self.client.is_logged_in():
            self.log("首次登录检查失败，尝试重新加载Cookie...", "WARN")
            # 强制重新加载Cookie
            self.client.logged_in = False
            if not self.client.load_cookie() or not self.client.is_logged_in():
                self.log("115未登录，跳过下载检查", "ERROR")
                return
        
        # 检查磁盘空间
        has_space, free_gb = self.check_disk_space()
        if not has_space:
            self.log(f"磁盘空间不足: {free_gb:.1f}GB < {CONFIG['min_free_space_gb']}GB", "ERROR")
            return
        
        self.log(f"磁盘剩余空间: {free_gb:.1f}GB")
        
        # 确保本地目录存在
        os.makedirs(CONFIG["local_download_dir"], exist_ok=True)
        
        # 获取云下载目录的文件
        cloud_cid = self.client.get_cloud_download_cid()
        files = self.client.list_files(cid=cloud_cid, limit=50)
        
        if not files:
            self.log("云下载目录为空")
            return
        
        self.log(f"云下载目录有 {len(files)} 个文件/目录")
        
        downloaded_count = 0
        # 垃圾文件后缀和关键词过滤
        garbage_exts = [".mht", ".url", ".html", ".htm"]
        garbage_keywords = ["社区", "核工厂", "新片合集", "找樂子", "1024", "1022", "地址", "注册", "福利", "导航", "网址", "步兵", "骑兵"]
        
        for file_info in files:
            file_name = file_info.get("file_name", "")
            file_id = file_info.get("file_id")
            is_dir = file_info.get("is_cat", False)
            
            # 跳过目录（只处理文件）
            if is_dir:
                self.log(f"跳过目录: {file_name}")
                continue
                
            # 过滤垃圾文件
            if any(file_name.lower().endswith(ext) for ext in garbage_exts) or \
               any(keyword in file_name for keyword in garbage_keywords):
                self.log(f"跳过垃圾文件: {file_name}")
                continue
            
            # 检查是否已经下载过
            if any(t.get("file_id") == file_id and t.get("downloaded") for t in self.pending_tasks["tasks"]):
                self.log(f"已下载过，跳过: {file_name}")
                continue
            
            # 构建目标文件名（清理非法字符）
            target_name = file_name
            target_path = os.path.join(CONFIG["local_download_dir"], target_name)
            
            # 如果文件已存在，添加序号
            base, ext = os.path.splitext(target_name)
            counter = 1
            while os.path.exists(target_path):
                target_name = f"{base}_{counter}{ext}"
                target_path = os.path.join(CONFIG["local_download_dir"], target_name)
                counter += 1
            
            self.log(f"准备下载: {file_name} -> {target_name}")
            
            # 下载文件
            if self.download_file(file_info, target_path):
                # 记录下载完成的任务
                self.pending_tasks["tasks"].append({
                    "file_id": file_id,
                    "file_name": file_name,
                    "target_name": target_name,
                    "local_path": target_path,
                    "downloaded": True,
                    "downloaded_time": datetime.now().isoformat(),
                    "completed": False,  # 标记是否已完成（包括重命名等后续处理）
                })
                downloaded_count += 1
            
            # 短暂休息，避免请求过快
            time.sleep(1)
        
        self.save_pending()
        self.log(f"本次下载完成: {downloaded_count} 个文件")
    
    def run(self):
        """主执行流程"""
        self.log("=" * 50)
        self.log("开始执行115下载任务")
        
        self.check_and_download()
        
        self.log("=" * 50)
        self.log("任务执行完成")


if __name__ == "__main__":
    downloader = DownloadFrom115()
    downloader.run()