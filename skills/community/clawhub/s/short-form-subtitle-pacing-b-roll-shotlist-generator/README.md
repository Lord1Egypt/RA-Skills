# Short-Form Subtitle, Pacing & B-Roll Shotlist Generator

A zero-dependency, 100% offline YouTube Shorts, Instagram Reels, and TikTok production toolkit. Convert spoken scripts into editor-ready SubRip (`captions.srt`) subtitles sized for vertical 9:16 screens, generate timecoded B-Roll & visual-cut shotlists (`shotlist.md`), and audit pacing against 5 short-form retention rules (`SHRT-001` to `SHRT-005`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a high-energy demo Shorts script
python3 app.py init-demo --out ./shorts_pack/script.txt

# 3. Generate captions.srt, shotlist.md & pacing_audit.json
python3 app.py build-pack --script ./shorts_pack/script.txt --out-dir ./shorts_pack/output --wpm 165
```
