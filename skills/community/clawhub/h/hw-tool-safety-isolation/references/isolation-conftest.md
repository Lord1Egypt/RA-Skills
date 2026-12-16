# 隔离用 conftest：三层可抄版

放在项目测试根目录的 `conftest.py`。三层缺一层就会漏：只锁档位不封端口，测试照样能开真串口；
只封端口不替换构造，代码里换个构造入口就绕过去了。

```python
# -*- coding: utf-8 -*-
"""测试默认不碰硬件：档位保守 + 端口全禁 + 设备构造替换。"""
import os
import pytest

_ALLOW_ENV = "HW_TEST_ALLOW_HW"          # 显式授权才允许真机
_PORTS = ("HW_SERIAL_PORT", "HW_CAN_IFACE", "HW_USB_DEVICE")


@pytest.fixture(scope="session", autouse=True)
def _conservative_profile():
    """第 1 层：默认锁在保守档位，任何写操作都应被拒。"""
    saved = {k: os.environ.get(k) for k in _PORTS}
    os.environ.setdefault("HW_PROFILE", "conservative")
    for k in _PORTS:
        os.environ[k] = "*_DENY=*"       # 第 2 层：端口全禁
    yield
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


@pytest.fixture(autouse=True)
def _no_real_device(monkeypatch):
    """第 3 层：隔离期间构造真设备直接 AssertionError；显式放行时抛设备层异常。"""
    if os.environ.get(_ALLOW_ENV) == "1":
        pytest.skip("已显式授权真机，跳过隔离夹具")

    def _blocked(*a, **kw):
        raise AssertionError(
            "测试里构造了真实设备。要测真机请设 %s=1；要测降级逻辑请用 relaxed_env()。" % _ALLOW_ENV
        )

    monkeypatch.setattr("hw_bridge.device.Device.open", _blocked, raising=False)


class relaxed_env:
    """唯一临时放行入口：模拟「设备打不开」，让降级分支仍能被测。"""

    def __init__(self, **env):
        self.env = env
        self.old = {}

    def __enter__(self):
        for k, v in self.env.items():
            self.old[k] = os.environ.get(k)
            os.environ[k] = v
        return self

    def __exit__(self, *exc):
        for k, v in self.old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return False
```

## 三个必须知道的坑

| 坑 | 后果 | 对策 |
|---|---|---|
| `autouse fixture` 对 `unittest.TestCase` 不生效 | 老测试类完全绕过隔离，真机照样被碰 | 用 conftest 模块级 hook（`pytest_collection_modifyitems`）兜，或把老测试迁到函数式 |
| 就地改 `os.environ` 不放回 | 单跑绿、全跑红，互相污染 | 一律 `monkeypatch.setenv` 或上面的 `relaxed_env` |
| 只封端口不替换构造 | 新增构造入口直接绕过 | 见「检查侧」：构造点静态对账，断言只出现在指定函数内 |

## 验收

```bash
pytest -q                                   # 全绿，且没有任何真机访问
HW_TEST_ALLOW_HW=1 pytest -q -k real        # 显式授权才跑真机用例
```
