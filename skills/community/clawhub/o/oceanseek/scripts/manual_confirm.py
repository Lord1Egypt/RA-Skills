"""Require one explicit foreground terminal confirmation per removal."""
import os
import sys
import termios


def confirm(target, scope, *, destroy_storage=False):
    if not (sys.stdin.isatty() and sys.stdout.isatty()
            and os.tcgetpgrp(sys.stdin.fileno()) == os.getpgrp()):
        raise SystemExit('请在前台交互终端确认，未执行操作')
    if not target or not target.isprintable() or not scope or not scope.isprintable():
        raise SystemExit('无效目标或操作范围')
    print('目标', target)
    print('操作', scope)
    if destroy_storage:
        print('永久删除 专用 MinIO 服务及其本地数据、两个桶及全部对象和历史版本、访问凭据和存储身份记录', flush=True)
    else:
        print('保留 对象存储服务及其网络和数据卷、桶及桶内对象、访问凭据和存储身份记录', flush=True)
    try:
        termios.tcflush(sys.stdin.fileno(), termios.TCIFLUSH)
        if input('此操作不可撤销。输入 Y 或 y 确认，其他输入取消 > ') not in ('Y', 'y'):
            raise SystemExit('已取消')
    except (EOFError, KeyboardInterrupt):
        raise SystemExit('确认中断，已取消')


if __name__ == '__main__':
    confirm(*sys.argv[1:])
