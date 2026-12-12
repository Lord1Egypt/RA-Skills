"""pytest 配置 - 将 scripts/ 加入 sys.path。"""

import os
import sys

_scripts_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if _scripts_dir not in sys.path:
    sys.path.insert(0, _scripts_dir)