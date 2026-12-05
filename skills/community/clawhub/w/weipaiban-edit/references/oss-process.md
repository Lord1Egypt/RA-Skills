# OSS 剪裁与压缩

站内 CDN 原图用 `x-oss-process` 按元素宽高裁切，并把长边压到 1080。AI 素材库的 `url` 和上传得到的 `src` 只要在 `svg-cdn.creatby.com`，就走这个脚本，不必再上传。

不要手写 process 字符串。跑 `$SKILL_DIR/scripts/build_oss_src.py`（`SKILL_DIR` 见本技能 SKILL.md）。什么时候用 `cover` 或 `contain` 见 [assets.md](assets.md)。

```bash
python3 "$SKILL_DIR/scripts/build_oss_src.py" \
  --url "https://svg-cdn.creatby.com/{hash}.png" \
  --natural-w 2048 --natural-h 2048 \
  --target-w 750 --target-h 1200 \
  --crop-mode cover \
  --gravity center \
  --max-edge 1080
```

stdout 的 `src` 原样写入补丁。同时还有 `originSrc`、`ossProcess`、`outputWidth`、`outputHeight`。

| 项 | 行为 |
| --- | --- |
| 域名 | 只接受 `svg-cdn.creatby.com` |
| 原图 | 去掉 `_large`、`_middle`、`_thumb` 和旧的 process |
| `cover` | 按目标宽高比切溢出，重力默认 center |
| `contain` | 不按目标比裁，只缩长边 |
| resize | 长边不超过 1080，只缩小不放大 |
