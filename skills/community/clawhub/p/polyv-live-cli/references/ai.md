# AI 功能

命令族：`ai`

用途：AI 数字人、AI 视频生产、PPT 文件、TTS 音色。

执行前必须先运行：

```bash
<CLI> ai --help
```

help 描述：Manage AI features for live streaming (管理AI功能)

## 直接子命令

- `ai digital-human`: Manage AI Digital Humans (管理AI数字人)
- `ai video-produce`: Manage AI video production tasks, PPT files, and TTS voices

## AI 视频制作

- 建任务是 `ai video-produce create`，查进度是 `list` 和 `get`。`get` 返回的 `videoPath`、`subtitlePath`、`videoImage` 是成品、字幕和封面的地址。
- 用户说“把做好的视频下载下来”：`ai video-produce download --id <任务ID> --type video|subtitle|cover|all --dir <目录> -o json`，输出里 `files` 是保存在本地的绝对路径。
- 任务状态：5 草稿、10 等待、15 处理中、20 成功、30 失败、50 已过期。只有 20 的文件可以下载。50 的任务仍会返回地址，但文件已被清除，`download` 会直接提示已过期。
- 逐页编辑文案、插入停顿、试听是编辑器页面里的操作，没有对应的命令。

## 使用规则

- 需要输出给用户或后续处理时，优先加 `-o json` 或 `--output json`，但必须以 help 是否支持为准。
- 写入、删除、推送、启停、导入、批量处理类子命令必须先确认；命令支持 `--force` 时，只有用户明确授权才使用。
- 参数名、短参数和必填项必须从最深层 `--help` 获取，不要从本文件猜测。
