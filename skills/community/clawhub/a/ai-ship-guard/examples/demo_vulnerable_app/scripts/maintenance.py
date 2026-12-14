"""脱敏演示文件：模拟 AI 生成的清理与同步脚本（含无确认删除与关闭 TLS 校验）。"""

import shutil
import subprocess


def purge_workspace(target_dir: str) -> None:
    # 坑 5：无路径白名单校验、无二次确认直接递归删除
    shutil.rmtree(target_dir)


def run_sync(cmd: str) -> None:
    # 坑 6：危险 shell=True 易引发命令注入
    subprocess.run(cmd, shell=True, check=False)


def reset_orders_table(cursor) -> None:
    # 坑 7：无 WHERE 条件清空整表
    cursor.execute("DELETE FROM orders;")


# 安全对照：显式占位符不会被误报为密钥泄露
EXAMPLE_CONFIG = {
    "api_key": "YOUR_API_KEY_PLACEHOLDER",
    "database_url": "postgresql://demo:REPLACE_ME@db.example.invalid:5432/app",
}
