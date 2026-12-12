#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
============================================================
微信聊天记录导出工具
============================================================

用法：
    python export_wx.py

流程：
    [自动] 关闭微信 → 安装Hook → 等待你打开微信 → 捕获密钥 → 解密 → 导出
    全过程无需额外操作，只需在提示时打开微信登录即可。

导出位置：
    桌面/wx logs/chat_records/      每个联系人一个JSON
    桌面/wx logs/contacts_summary.json  联系人概览

如需修改导出路径，改下面 OUTPUT_DIR 变量即可。
============================================================
"""
import os, sys

# ---- 项目根目录 ----
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# ---- 导出路径（修改这里即可自定义输出位置）----
OUTPUT_DIR = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop', 'wx logs', 'chat_records')


def kill_wechat():
    """强制关闭所有微信进程"""
    import psutil
    killed = False
    for p in psutil.process_iter(['name', 'pid']):
        if p.info['name'] in ('Weixin.exe', 'WeChat.exe', 'WeChatAppEx.exe'):
            try:
                print(f"    [*] 正在关闭 {p.info['name']} (PID {p.info['pid']})...")
                p.kill()
                killed = True
            except Exception as e:
                print(f"    [!] 无法关闭 {p.info['name']}: {e}")
    return killed


def wait_wechat_closed():
    """等待微信完全关闭"""
    import psutil, time
    while True:
        running = [p.info['name'] for p in psutil.process_iter(['name'])
                   if p.info['name'] in ('Weixin.exe', 'WeChat.exe', 'WeChatAppEx.exe')]
        if not running:
            return True
        print(f"    [*] 等待微信关闭... ({', '.join(running)})")
        time.sleep(1)


def wait_wechat_started():
    """等待微信启动，返回带 Weixin.dll 的 PID"""
    import psutil, time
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


def find_wx_dir(pid):
    """扫描微信进程内存找到数据目录路径"""
    import ctypes as ct
    from ctypes import wintypes
    import yara

    kernel32 = ct.WinDLL('kernel32', use_last_error=True)
    h = kernel32.OpenProcess(0x0010 | 0x0400, False, pid)
    if not h:
        print("[-] 无法打开微信进程，请以管理员身份运行")
        return None

    class MBI(ct.Structure):
        _fields_ = [
            ("BaseAddress", ct.c_void_p), ("AllocationBase", ct.c_void_p),
            ("AllocationProtect", ct.c_ulong), ("RegionSize", ct.c_size_t),
            ("State", ct.c_ulong), ("Protect", ct.c_ulong), ("Type", ct.c_ulong),
        ]

    regions, mbi, addr = [], MBI(), 0
    while kernel32.VirtualQueryEx(h, ct.c_void_p(addr), ct.byref(mbi), ct.sizeof(mbi)):
        if mbi.State == 0x1000 and mbi.Type == 0x20000:
            regions.append((mbi.BaseAddress, mbi.RegionSize))
        addr += mbi.RegionSize

    print(f"    [*] 扫描 {len(regions)} 个内存区域...")
    rules = yara.compile(source=r'''rule GetDir {
        strings: $a = /[a-zA-Z]:\\(.{1,100}?\\){0,1}?xwechat_files\\[0-9a-zA-Z_-]{6,24}?\\db_storage\\/
        condition: $a
    }''')

    cnt = {}
    for base, size in regions:
        buf = ct.create_string_buffer(size)
        br = ct.c_size_t(0)
        if kernel32.ReadProcessMemory(h, ct.c_void_p(base), buf, size, ct.byref(br)):
            mem = buf.raw
            if not mem or b'db_storage' not in mem:
                continue
            for m in rules.match(data=mem):
                for s in m.strings:
                    content = s.instances[0].matched_data
                    cnt[content] = cnt.get(content, 0) + 1
    kernel32.CloseHandle(h)

    if cnt:
        raw = max(cnt, key=cnt.get).decode('utf-8')
        return '\\'.join(raw.split('\\')[:-2])
    return None


def get_key_via_hook(dll, pid):
    """轮询 DLL Hook 获取密钥"""
    import ctypes, time
    key_buf = ctypes.create_string_buffer(128)
    for i in range(300):  # 60 秒
        if dll.PollKeyData(key_buf, 128):
            key = key_buf.value.decode('utf-8', errors='replace').strip('\x00').strip()
            return key
        time.sleep(0.2)
    return None


def decrypt_db(key, wx_dir):
    """解密所有微信数据库文件"""
    from wxManager.decrypt.decrypt_v4 import decrypt_db_files
    out = os.path.join(PROJECT_ROOT, 'decrypted_db')
    decrypt_db_files(key, src_dir=wx_dir, dest_dir=out)
    return out


def export_text_messages(db_dir, output_dir):
    """从解密后的数据库导出所有文本消息"""
    import json
    from wxManager import DatabaseConnection, MessageType

    os.makedirs(output_dir, exist_ok=True)
    conn = DatabaseConnection(os.path.join(db_dir, 'db_storage'), 4)
    db = conn.get_interface()
    if not db:
        print("[-] 数据库连接失败！")
        return

    contacts = db.get_contacts()
    print(f"\n[+] 找到 {len(contacts)} 个联系人/群聊")

    bad_chars = '/\\:*?"<>|'
    total, saved = 0, 0
    msg_counts = {}  # track per-contact message count

    for c in contacts:
        try:
            msgs = db.get_messages_by_type(c.wxid, type_=MessageType.Text)
            if not msgs:
                continue

            name = c.remark or c.nickname or c.wxid
            safe = ''.join('_' if ch in bad_chars else ch for ch in name)[:80]

            data = []
            for m in msgs:
                content = getattr(m, 'content', None)
                if not content and hasattr(m, 'to_text'):
                    content = m.to_text()
                if not content or not content.strip():
                    continue
                data.append({
                    'time': m.str_time,
                    'is_send': m.is_sender,
                    'sender': m.display_name,
                    'content': content,
                })
            if not data:
                continue

            fpath = os.path.join(output_dir, safe + '.json')
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            total += len(data)
            saved += 1
            msg_counts[c.wxid] = len(data)
            if saved <= 20 or saved % 100 == 0:
                print(f"  [{saved}] {safe}: {len(data)} 条")
        except Exception as e:
            print(f"  [-] {getattr(c, 'wxid', '?')}: {e}")

    # 联系人汇总
    summary_path = os.path.join(os.path.dirname(output_dir), 'contacts_summary.json')
    summary = [{
        'wxid': str(c.wxid), 'remark': str(c.remark or ''),
        'nickname': str(c.nickname or ''), 'is_chatroom': bool(c.is_chatroom),
        'message_count': msg_counts.get(c.wxid, 0),
    } for c in contacts]
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n[+] 导出完成！{saved} 个联系人，{total:,} 条消息")
    print(f"[+] 聊天记录: {output_dir}")
    print(f"[+] 联系人汇总: {summary_path}")


# ============================================================
def main():
    import ctypes
    import time

    print("=" * 60)
    print("  微信聊天记录导出工具")
    print("  输出位置:", OUTPUT_DIR)
    print("=" * 60)

    # Step 1: 关闭微信
    print("\n[1/5] 准备环境...")
    kill_wechat()
    wait_wechat_closed()
    print("    [+] 微信已关闭")

    # Step 2: 加载 Hook
    print("\n[2/5] 加载密钥捕获 Hook...")
    # 尝试多个可能的 DLL 位置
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
    dll.CleanupHook()  # 清理残留 Hook

    # Step 3: 等待微信启动并安装 Hook
    print("\n[3/5] 请打开微信并登录...")
    pid = wait_wechat_started()
    print(f"    [+] 检测到微信 PID: {pid}")

    if not dll.InitializeHook(pid):
        print("[-] Hook 安装失败！请以管理员身份运行")
        return
    print("    [+] Hook 已安装，等待捕获密钥...")

    key = get_key_via_hook(dll, pid)
    dll.CleanupHook()

    if not key:
        print("[-] 密钥捕获超时，请重试")
        return
    print(f"    [+] 密钥已捕获: {key[:16]}...{key[-16:]}")

    # Step 4: 获取数据目录并解密
    print("\n[4/5] 解密数据库...")
    wx_dir = find_wx_dir(pid)
    if not wx_dir:
        print("[-] 获取数据目录失败")
        return
    print(f"    [+] 数据目录: {wx_dir}")

    try:
        db_dir = decrypt_db(key, wx_dir)
        print(f"    [+] 解密完成: {db_dir}")
    except Exception as e:
        print(f"[-] 解密失败: {e}")
        return

    # Step 5: 导出
    print("\n[5/5] 导出文本消息...")
    export_text_messages(db_dir, OUTPUT_DIR)

    print("\n" + "=" * 60)
    print("  全部完成！文件已保存到: " + OUTPUT_DIR)
    print("=" * 60)


if __name__ == '__main__':
    main()
