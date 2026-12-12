# 英语精听材料生成器（本地文件版）

把**本地**英语音频/视频变成一套完整精听教材：

- `精听逐句.md`：逐句 `[时间码] 原句` + 中文翻译 + 对应切片音频
- `audio_clips/`：每句一个 mp3，跟读/复述神器
- `生词表.md`：只收 transcript 里真实出现的词（带原句引用和时间码）
- `听写练习.md`：挖空听写卷 + 答案区

## 安装

```sh
python -m pip install -r scripts/requirements.txt
```

## 用法

> 把这个英语播客做成精听材料：D:\podcasts\ep3.mp3

或手动：

```sh
python scripts/transcribe_local.py --media "ep3.mp3" --out "工作区" --language en
python scripts/make_drills.py --transcript "工作区\ep3\transcript.json" --media "ep3.mp3" --out "工作区\ep3"
```

## 隐私

完全本地处理，不上传文件。
