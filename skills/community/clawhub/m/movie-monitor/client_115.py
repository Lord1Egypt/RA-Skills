#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
115 网盘客户端 - 支持扫码登录、离线下载和文件管理

功能:
- 扫码登录
- Cookie 持久化
- 离线下载任务添加
- 文件搜索和重命名
- 最近文件列表
"""

import requests
import time
import json
import os
import re
from datetime import datetime

class Client115:
    # 115 API 字段映射
    FIELD_MAP = {
        'file_id': ['fid', 'cid'],      # 文件/目录 ID
        'file_name': ['n', 'ns', 'file_name'],  # 文件名
        'is_cat': ['is_cat', 'm'],       # 是否是目录
        'file_time': ['t', 'te', 'file_time'],  # 时间戳
    }
    
    def __init__(self, cookie_file=None):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://115.com/",
            "Origin": "https://115.com",
        })
        self.cookie_file = cookie_file or os.path.expanduser("~/.openclaw/scripts/movie-monitor/115_cookie_manual.json")
        self.logged_in = False
        self.cloud_download_cid = None  # 云下载目录 ID
        
    def load_cookie(self):
        """加载保存的 cookie"""
        if os.path.exists(self.cookie_file):
            try:
                with open(self.cookie_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if "cookie" in data:
                        cookie_str = data["cookie"]
                        for item in cookie_str.split(";"):
                            if "=" in item:
                                name, value = item.strip().split("=", 1)
                                self.session.cookies.set(name, value, domain=".115.com")
                    else:
                        for cookie in data.get("cookies", []):
                            self.session.cookies.set(
                                cookie["name"], 
                                cookie["value"], 
                                domain=cookie.get("domain", ".115.com")
                            )
                self.logged_in = True
                return True
            except Exception as e:
                print(f"加载 cookie 失败：{e}")
        return False
        
    def save_cookie(self):
        """保存 cookie"""
        cookies = []
        for cookie in self.session.cookies:
            cookies.append({
                "name": cookie.name,
                "value": cookie.value,
                "domain": cookie.domain
            })
        os.makedirs(os.path.dirname(self.cookie_file), exist_ok=True)
        with open(self.cookie_file, "w", encoding="utf-8") as f:
            json.dump({
                "cookies": cookies, 
                "saved_at": datetime.now().isoformat()
            }, f, ensure_ascii=False, indent=2)
            
    def get_qr_code(self):
        """获取登录二维码"""
        url = "https://qrcodeapi.115.com/api/1.0/web/1.0/token"
        try:
            resp = self.session.get(url)
            data = resp.json()
            if data.get("state") == 1 and data.get("data"):
                uid = data["data"].get("uid")
                sign = data["data"].get("sign", "")
                qr_url = f"https://qrcodeapi.115.com/?uid={uid}&sign={sign}"
                qr_img_url = f"https://qrcodeapi.115.com/getqrcode?data={uid}&size=200"
                return {"uid": uid, "qr_url": qr_url, "qr_img_url": qr_img_url}
        except Exception as e:
            print(f"获取二维码失败：{e}")
        return None
        
    def check_qr_status(self, uid):
        """检查扫码状态"""
        url = f"https://qrcodeapi.115.com/api/1.0/web/1.0/status?ac=scan_check_code&token={uid}"
        try:
            resp = self.session.get(url)
            data = resp.json()
            state = data.get("state", 0)
            status = data.get("data", {}).get("status")
            
            if state == 0:
                return "expired"
            
            if status == 2:
                cookie_url = f"https://qrcodeapi.115.com/api/1.0/web/1.0/cookie?ac=scan_get_cookie&token={uid}"
                resp = self.session.get(cookie_url)
                cookie_data = resp.json()
                if cookie_data.get("data") and cookie_data["data"].get("cookie"):
                    cookie_str = cookie_data["data"]["cookie"]
                    for item in cookie_str.split(";"):
                        if "=" in item:
                            name, value = item.strip().split("=", 1)
                            self.session.cookies.set(name, value, domain=".115.com")
                    self.save_cookie()
                    self.logged_in = True
                    return "logged_in"
            elif status == 1:
                return "scanned"
            return "waiting"
        except Exception as e:
            print(f"检查状态失败：{e}")
            return "error"
            
    def login_by_qr(self, timeout=120):
        """扫码登录"""
        print("获取二维码中...")
        qr_info = self.get_qr_code()
        if not qr_info:
            return False
            
        print("\n" + "=" * 50)
        print("请用 115 APP 扫描下方二维码：")
        print("=" * 50)
        print(f"\n二维码页面：{qr_info['qr_url']}")
        print(f"\n或在浏览器中打开上述链接")
        print("\n二维码有效期：2 分钟")
        print("=" * 50)
        
        start_time = time.time()
        print("\n等待扫码中...\n")
        
        while time.time() - start_time < timeout:
            status = self.check_qr_status(qr_info["uid"])
            if status == "logged_in":
                print("\n✓ 登录成功！")
                return True
            elif status == "expired":
                print("二维码已过期，重新生成...")
                qr_info = self.get_qr_code()
                if not qr_info:
                    return False
                print(f"\n新二维码：{qr_info['qr_url']}")
            elif status == "scanned":
                print("已扫码，请在手机上确认...")
            time.sleep(2)
            
        print("扫码超时")
        return False
        
    def is_logged_in(self):
        """检查是否已登录"""
        if self.logged_in:
            return True
        if self.load_cookie():
            try:
                # 改用获取云下载目录的方式检查登录状态，更可靠
                resp = self.session.get(
                    'https://aps.115.com/natsort/files.php',
                    params={'aid': 1, 'cid': 0, 'limit': 1, 'offset': 0, 'type': 0, 'format': 'json'},
                    timeout=30
                )
                data = resp.json()
                return data.get('state', False)
            except Exception as e:
                print(f"登录检查失败: {e}")
                return False
        return False
        
    def get_user_info(self):
        """获取用户信息"""
        try:
            resp = self.session.get("https://my.115.com/?ct=ajax&ac=nav", timeout=30)
            data = resp.json()
            return data.get("data", {})
        except:
            return None
    
    def _get_field(self, item, field_name):
        """
        获取字段值（支持 115 的不同字段名）
        
        115 API 使用缩写：
        - n/ns: 文件名
        - cid/fid: 文件 ID
        - is_cat/m: 是否目录
        - t/te: 时间戳
        """
        possible_names = self.FIELD_MAP.get(field_name, [field_name])
        for name in possible_names:
            if name in item:
                return item[name]
        return None
    
    def _normalize_file(self, item):
        """将 115 API 响应转换为标准格式"""
        return {
            'file_id': self._get_field(item, 'file_id'),
            'file_name': self._get_field(item, 'file_name'),
            'is_cat': self._get_field(item, 'is_cat'),
            'file_time': self._get_field(item, 'file_time'),
            '_raw': item  # 保留原始数据
        }
            
    def add_offline_download(self, url, save_dir="/auto_download"):
        """添加离线下载任务"""
        api_url = "https://115.com/web/lixian/?ct=lixian&ac=add_task_url"
        
        # 使用云下载目录
        dir_id = self.get_cloud_download_cid()
        
        data = {
            "url": url,
            "wp_app_id": "web",
            "target_fileid": dir_id,
        }
        
        try:
            resp = self.session.post(api_url, data=data, timeout=30)
            result = resp.json()
            
            if result.get("state"):
                task_id = result.get("data", {}).get("task_id")
                print(f"✓ 下载任务已添加，ID: {task_id}")
                return {"success": True, "task_id": task_id}
            else:
                error = result.get("error", "未知错误")
                error_msg = result.get("error_msg", "")
                # 处理"任务已存在"的情况
                if "重复" in str(error) or "存在" in str(error_msg):
                    print(f"⚠ 任务已存在")
                    return {"success": True, "exists": True, "error": "任务已存在"}
                print(f"添加失败：{error} {error_msg}")
                return {"success": False, "error": f"{error} {error_msg}".strip()}
                
        except Exception as e:
            print(f"添加下载任务失败：{e}")
            return {"success": False, "error": str(e)}
    
    def get_cloud_download_cid(self):
        """获取云下载目录 ID"""
        if self.cloud_download_cid:
            return self.cloud_download_cid
        
        # 查找云下载目录 - 使用aps端点
        try:
            resp = self.session.get(
                'https://aps.115.com/natsort/files.php',
                params={'aid': 1, 'cid': 0, 'limit': 100, 'offset': 0, 'type': 0, 'format': 'json'},
                timeout=10
            )
            data = resp.json()
            if data.get('state'):
                files = data.get('data', [])
                for f in files:
                    name = f.get('n', '')
                    if '云下载' in name or 'cloud' in name.lower():
                        self.cloud_download_cid = f.get('cid')
                        print(f"找到云下载目录：{name} (id={self.cloud_download_cid})")
                        return self.cloud_download_cid
        except Exception as e:
            print(f"查找云下载目录失败：{e}")
        
        # 默认使用根目录
        self.cloud_download_cid = '0'
        return self.cloud_download_cid
            
    def list_files(self, cid=0, limit=100, offset=0):
        """列出目录中的文件 - 使用aps端点"""
        api_url = "https://aps.115.com/natsort/files.php"
        params = {
            "aid": 1,
            "cid": cid,
            "offset": offset,
            "limit": limit,
            "type": 0,
            "format": "json",
        }
        try:
            resp = self.session.get(api_url, params=params, timeout=30)
            data = resp.json()
            if data.get('state'):
                raw_files = data.get('data', [])
                return [self._normalize_file(f) for f in raw_files]
            return []
        except Exception as e:
            print(f"列出文件失败：{e}")
            return []
    
    def get_recent_files(self, limit=20, cid=None):
        """获取最近添加的文件"""
        if cid is None:
            cid = self.get_cloud_download_cid()
        return self.list_files(cid=cid, limit=limit)
    
    def search_file(self, keyword, cid=None, limit=20):
        """搜索文件"""
        if cid is None:
            cid = self.get_cloud_download_cid()
        
        api_url = "https://webapi.115.com/files"
        params = {
            "aid": 1,
            "cid": cid,
            "search_value": keyword,
            "offset": 0,
            "limit": limit,
        }
        try:
            resp = self.session.get(api_url, params=params, timeout=30)
            data = resp.json()
            if data.get('state'):
                raw_files = data.get('data', [])
                return [self._normalize_file(f) for f in raw_files]
            return []
        except Exception as e:
            print(f"搜索文件失败：{e}")
            return []
    
    def rename_file(self, file_id, new_name):
        """重命名文件"""
        api_url = "https://webapi.115.com/files/edit_file"
        data = {
            "file_id": file_id,
            "file_name": new_name,
        }
        try:
            resp = self.session.post(api_url, data=data, timeout=30)
            result = resp.json()
            
            if result.get("state"):
                return {"success": True}
            else:
                error = result.get("error", "未知错误")
                error_msg = result.get("error_msg", "")
                return {"success": False, "error": f"{error} {error_msg}".strip()}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_download_task_status(self, task_id):
        """获取下载任务状态"""
        api_url = "https://115.com/lixian/?ct=lixian&ac=task_lists"
        try:
            resp = self.session.get(api_url, timeout=30)
            data = resp.json()
            tasks = data.get("data", {}).get("list", [])
            
            for task in tasks:
                if str(task.get("id")) == str(task_id):
                    return {
                        "success": True,
                        "status": "completed" if task.get("percent", 0) == 100 else "downloading",
                        "progress": task.get("percent", 0),
                        "file_name": task.get("file_name"),
                    }
            
            return {"success": False, "error": "任务未找到"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def find_directory(self, dir_name, cid=0):
        """
        在指定目录下查找子目录 - 使用aps端点
        
        返回: {"success": True, "dir_id": cid} 或 {"success": False, "error": msg}
        """
        try:
            resp = self.session.get(
                'https://aps.115.com/natsort/files.php',
                params={'aid': 1, 'cid': cid, 'limit': 100, 'type': 0, 'format': 'json'},
                timeout=10
            )
            data = resp.json()
            if data.get('state'):
                files = data.get('data', [])
                for f in files:
                    name = f.get('n', '')
                    if name == dir_name and f.get('m', 0) == 1:  # m=1 表示目录
                        return {"success": True, "dir_id": f.get('cid')}
                return {"success": False, "error": f"目录 '{dir_name}' 不存在"}
            return {"success": False, "error": data.get('error', '查询失败')}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def move_file(self, file_id, target_cid):
        """
        移动文件到指定目录
        
        参数:
            file_id: 文件ID
            target_cid: 目标目录ID
        
        返回: {"success": True} 或 {"success": False, "error": msg}
        """
        api_url = "https://webapi.115.com/files/move"
        data = {
            "fid": file_id,
            "cid": target_cid,
        }
        try:
            resp = self.session.post(api_url, data=data, timeout=30)
            result = resp.json()
            
            if result.get("state"):
                return {"success": True}
            else:
                error = result.get("error", "未知错误")
                error_msg = result.get("error_msg", "")
                return {"success": False, "error": f"{error} {error_msg}".strip()}
        except Exception as e:
            return {"success": False, "error": str(e)}


# 测试
if __name__ == "__main__":
    client = Client115()
    
    print("115 客户端测试")
    print("=" * 50)
    
    if client.is_logged_in():
        print("✓ 已登录")
        
        # 测试获取云下载目录
        cid = client.get_cloud_download_cid()
        print(f"云下载目录 ID: {cid}")
        
        # 测试获取最近文件
        print("\n最近文件：")
        recent = client.get_recent_files(limit=5)
        for f in recent:
            print(f"  - {f.get('file_name')}")
    else:
        print("✗ 未登录")
