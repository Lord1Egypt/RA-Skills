#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
单独捕获微信数据库密钥。

用法：
    python capture_key.py

流程：
    关闭微信 → 加载Hook → 等待你打开微信登录 → 捕获密钥 → 保存到文件
    密钥保存在脚本同目录下的 wx_db_key.txt
"""
import ctypes, time, psutil, os, sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


def kill_wechat():
    """强制关闭所有微信进程"""
    for p in psutil.process_iter(['name', 'pid']):
        if p.info['name'] in ('Weixin.exe', 'WeChat.exe', 'WeChatAppEx.exe'):
            try:
                print(f"    [*] 关闭 {p.info['name']} (PID {p.info['pid']})...")
                p.kill()
            except:
                pass


def wait_wechat_closed():
    """等待微信完全关闭"""
    while True:
        running = [p.info['name'] for p in psutil.process_iter(['name'])
                   if p.info['name'] in ('Weixin.exe', 'WeChat.exe', 'WeChatAppEx.exe')]
        if not running:
            return
        print("    [*] 等待微信关闭...")
        time.sleep(1)


def wait_wechat_started():
    """等待微信启动，返回带 Weixin.dll 的 PID"""
    print("    [*] 等待微信启动...")
    while True:
        for p in psutil.process_iter(['name', 'pid']):
            if p.info['name'] == 'Weixin.exe':
                pid = p.info['pid']
                try:
                    for mm in p.memory_maps(grouped=False):
                        if mm.path and 'Weixin.dll' in mm.path:
                            return pid
                except:
                    pass
        time.sleep(1)


def main():
    print("=" * 50)
    print("  微信密钥捕获工具")
    print("=" * 50)

    # 1. 关闭微信
    print("\n[1] 关闭微信...")
    kill_wechat()
    wait_wechat_closed()
    print("    [+] 微信已关闭")

    # 2. 加载 DLL
    print("\n[2] 加载 Hook DLL...")
    dll_paths = [
        os.path.join(PROJECT_ROOT, 'assets', 'wx_key.dll'),
        os.path.join(PROJECT_ROOT, 'example', 'wx_key.dll'),
        os.path.join(os.path.dirname(__file__), 'wx_key.dll'),
    ]
    dll_path = None
    for p in dll_paths:
        if os.path.exists(p):
            dll_path = p
            break
    if not dll_path:
        print(f"[-] DLL 未找到，已尝试: {dll_paths}")
        return

    dll = ctypes.CDLL(dll_path)
    dll.InitializeHook.argtypes = [ctypes.c_ulong]
    dll.InitializeHook.restype = ctypes.c_bool
    dll.PollKeyData.argtypes = [ctypes.c_char_p, ctypes.c_int]
    dll.PollKeyData.restype = ctypes.c_bool
    dll.CleanupHook.restype = ctypes.c_bool
    dll.CleanupHook()  # 清理残留

    # 3. 等待微信启动并安装 Hook
    print("\n[3] 请打开微信并登录...")
    pid = wait_wechat_started()
    print(f"    [+] 检测到微信 PID: {pid}")

    if not dll.InitializeHook(pid):
        print("[-] Hook 安装失败！请以管理员身份运行")
        return
    print("    [+] Hook 已安装")

    # 4. 轮询获取密钥
    print("\n[4] 等待捕获密钥...")
    key_buf = ctypes.create_string_buffer(128)
    for i in range(300):
        if dll.PollKeyData(key_buf, 128):
            key = key_buf.value.decode('utf-8', errors='replace').strip('\x00').strip()
            dll.CleanupHook()
            print(f"\n[+] 密钥: {key}")

            key_file = os.path.join(os.path.dirname(__file__), 'wx_db_key.txt')
            with open(key_file, 'w') as f:
                f.write(key)
            print(f"[+] 已保存到: {key_file}")
            return
        time.sleep(0.2)

    dll.CleanupHook()
    print("[-] 超时未捕获到密钥")


if __name__ == '__main__':
    main()
