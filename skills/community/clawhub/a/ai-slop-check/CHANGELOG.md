# Changelog

All notable changes to this skill will be documented in this file.

## [1.0.0] - 2026-12-12  ✅ 首次发布

- **新增**：中文内容 AI 味离线检测，三件套（check_prose.py + rules.yaml + SKILL.md）
- **规则**：12 类 AI 味特征，分 P0/P1/P2 三级，P1 级设阈值避免误伤真人
  - 句式：破折号滥用、伪精确数字、空转抒情、虚空否定、上一秒下一秒、这意味着、高频过渡词、万能开头、负面排比、模糊限定
  - 词汇：黑话词（心智模型/飞轮/底层逻辑…）、浮夸形容词、空洞评价
  - 结构：段落均匀度、结尾升华
- **来源**：参考 humanizer（Wikipedia Signs of AI writing）24 类模式中文化 + 2026-12-12 轮询发现的中文特有特征（腾讯新闻「AI毁了破折号」热搜、鹅厂员工盘点等）
- **自测**：12 类 AI 味全命中；真人文字零误杀
