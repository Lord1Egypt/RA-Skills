#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从已解密的微信数据库导出纯文本聊天记录。

用法：
    python just_export.py

需要先运行 export_wx.py 解密数据库，或已有 decrypted_db/ 目录。

如需修改导出路径，改下面 OUTPUT_DIR 变量即可。
"""
import os, sys, json

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# ---- 导出路径（修改这里即可自定义输出位置）----
OUTPUT_BASE = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop', 'wx logs')

# ---- 解密后的数据库路径 ----
DECRYPTED_DB = os.path.join(PROJECT_ROOT, 'decrypted_db', 'db_storage')


from wxManager import DatabaseConnection, MessageType


def main():
    if not os.path.exists(DECRYPTED_DB):
        print(f"[-] 解密数据库未找到: {DECRYPTED_DB}")
        print("    请先运行 export_wx.py 解密数据库")
        return

    dest = os.path.join(OUTPUT_BASE, 'chat_records')
    os.makedirs(dest, exist_ok=True)

    conn = DatabaseConnection(DECRYPTED_DB, 4)
    db = conn.get_interface()
    if not db:
        print("[-] 数据库连接失败！")
        return

    contacts = db.get_contacts()
    print(f"[+] {len(contacts)} 个联系人")

    bad_chars = '/\\:*?"<>|'
    total, saved = 0, 0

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

            fpath = os.path.join(dest, safe + '.json')
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            total += len(data)
            saved += 1
            if saved <= 20 or saved % 100 == 0:
                print(f"  [{saved}] {safe}: {len(data)} 条")
        except Exception as e:
            print(f"  [-] {getattr(c, 'wxid', '?')}: {e}")

    # 汇总
    summary_path = os.path.join(OUTPUT_BASE, 'contacts_summary.json')
    summary = [{
        'wxid': str(c.wxid),
        'remark': str(c.remark or ''),
        'nickname': str(c.nickname or ''),
        'is_chatroom': bool(c.is_chatroom),
    } for c in contacts]
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n[+] 完成！{saved} 个联系人，{total:,} 条消息")
    print(f"[+] 聊天记录: {dest}")
    print(f"[+] 联系人汇总: {summary_path}")


if __name__ == '__main__':
    main()
