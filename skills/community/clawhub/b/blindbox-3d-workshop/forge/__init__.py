# -*- coding: utf-8 -*-
"""blindbox-3d-workshop: 本地 3D 虚拟盲盒工坊 Skill。

架构（对齐 openvino-dev-samples/local-ai-skill-authoring 官方规范）：
1. 随机基因引擎 + 角色 DNA：纯 Python，主题基因池约束随机范围；
2. Hunyuan3D-2mini（腾讯开源，与云端混元3D API 同源）：本地文生3D/图生3D；
3. Kokoro-82M v1.1-zh：OpenVINO Runtime 加载 ONNX 推理（iGPU 优先，CPU 回退）；
4. U2Netp：OpenVINO Runtime 主体分割，草图模式预处理；
5. Windows 命名管道对外提供 Client/Server 服务，Agent 宿主
   （WorkBuddy / Qoder / TRAE Work）经 run.ps1 稳定调用。

全程零云端 API、零密钥、数据不出本机。
"""

__version__ = "0.1.0"
PIPE_NAME = r"\\.\pipe\blindbox-3d-workshop"
AUTH_KEY = b"blindbox-3d-workshop-v1"
