"""生成更真实的会议音频样例 - 模拟多人对话、停顿、语调变化。"""
import numpy as np
import soundfile as sf
import os

sr = 16000

def _speech_segment(duration, base_freq, formant=True, noise_level=0.02):
    """模拟一段语音：基频 + 共振峰 + 微量噪声 + 包络调制。"""
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False)
    envelope = np.sin(np.pi * t / duration) ** 0.3
    sig = np.sin(2 * np.pi * base_freq * t)
    if formant:
        sig += 0.5 * np.sin(2 * np.pi * base_freq * 2 * t)
        sig += 0.3 * np.sin(2 * np.pi * base_freq * 3 * t)
    freq_mod = 1 + 0.05 * np.sin(2 * np.pi * 3 * t)
    sig = sig * freq_mod
    sig += noise_level * np.random.randn(n)
    return (0.35 * envelope * sig).astype(np.float32)

def _silence(duration):
    return np.zeros(int(sr * duration), dtype=np.float32)

def _build(segments):
    return np.concatenate(segments)

# === 单人中文会议 (~30s) ===
# 模拟：开场 → 议题1(项目进度) → 停顿 → 议题2(发布计划) → 停顿 → 议题3(待办分配) → 结束
np.random.seed(42)
single = _build([
    _speech_segment(3.0, 180),   # "大家好，今天我们召开项目进度回顾会议"
    _silence(0.5),
    _speech_segment(3.5, 170),   # "首先看第一个议题，目前后端开发已完成百分之八十"
    _silence(0.4),
    _speech_segment(3.0, 190),   # "前端进度稍慢，预计本周五可以追上"
    _silence(0.6),
    _speech_segment(3.5, 175),   # "接下来讨论发布计划，我们决定下周三正式发布版本二点零"
    _silence(0.5),
    _speech_segment(3.0, 185),   # "张三负责跟进测试工作，下周五前完成全部测试用例"
    _silence(0.4),
    _speech_segment(3.0, 165),   # "李四负责文档更新，同步推进"
    _silence(0.5),
    _speech_segment(2.5, 180),   # "如果没有其他问题，今天就到这里，散会"
    _silence(0.5),
])
sf.write('demo/samples/single_zh.wav', single, sr)
print(f'Created single_zh.wav: {os.path.getsize("demo/samples/single_zh.wav")} bytes, {len(single)/sr:.1f}s')

# === 双人中英混合会议 (~30s) ===
# S1(男,120Hz) 与 S2(女,220Hz) 交替发言，含中英混合
np.random.seed(123)
dual = _build([
    _speech_segment(2.5, 120),   # S1: "ok let's start the meeting"
    _silence(0.3),
    _speech_segment(3.0, 220),   # S2: "好的，我们先 review 一下上周的 progress"
    _silence(0.4),
    _speech_segment(3.5, 125),   # S1: "the backend API is ready, we can merge to main"
    _silence(0.3),
    _speech_segment(3.0, 215),   # S2: "前端还有几个 bug 需要 fix，我今天搞定"
    _silence(0.5),
    _speech_segment(3.0, 120),   # S1: "sounds good, let's deploy on Friday"
    _silence(0.4),
    _speech_segment(3.5, 220),   # S2: "同意，周五 deploy 到 production 环境"
    _silence(0.3),
    _speech_segment(2.5, 125),   # S1: "I will update the README and docs"
    _silence(0.4),
    _speech_segment(3.0, 218),   # S2: "那我负责写 release notes，明天发给大家"
    _silence(0.5),
])
sf.write('demo/samples/dual_zh_en.wav', dual, sr)
print(f'Created dual_zh_en.wav: {os.path.getsize("demo/samples/dual_zh_en.wav")} bytes, {len(dual)/sr:.1f}s')
