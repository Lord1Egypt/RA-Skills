# 分册 B：网络与镜像

结论先行：**「装不上」不等于「用不了」**。装包失败要先确认目标功能是否已经在别的解释器/环境里可用，
再决定是换源、钉版本，还是根本不用装。

## 症状二：包管理器被墙，但功能其实可用

被墙（pip/npm 装不上）≠ 这个能力在本机不可用。**先挖本机已有的环境。**

```python
# 扫描本机所有 Python 解释器，逐个试目标包（比装包快得多）
import glob, subprocess
pats = [r"C:\Python*\python.exe",
        r"<USER_HOME>\AppData\Local\Programs\Python\Python*\python.exe",
        r"<USER_HOME>\anaconda3\python.exe", r"<USER_HOME>\miniconda3\python.exe",
        r"<TOOLS_ROOT>\*\python.exe", r"C:\Program Files\Python*\python.exe"]
for p in sorted({x for pat in pats for x in glob.glob(pat)}):
    r = subprocess.run([p, "-c", "import <pkg>; print(<pkg>.__version__)"],
                       capture_output=True, text=True, timeout=15)
    print(p, r.stdout.strip() or "无")
```

要点：
- **受管运行时未必是功能最全的那个**。本平台的受管 Python 是干净隔离环境（常缺包），而系统 Python 可能早就装好了需要的库——**能用就别装**。
- 只读包（无需修改环境）→ 直接换解释器跑测试即可，不影响项目代码。
- 只有**真的全都没有**，才去考虑装包/换源/离线 wheel。

同理适用于 Node（多版本 nvm/系统 node）、以及各类 CLI 工具（`shutil.which` + 常见安装路径候选列表）。
