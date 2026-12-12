# 决策模型

OpenRouter 的 `perplexity/pplx-decider-v1.3:free` 同时接收文字和图片，并返回具名问题的分类和选项概率。你可以在生码任一阶段使用它，按需组合 `MB show`、`MB diff`、`prepare` 帧图、实现代码或运行结果。问题、判断选项和调用时机由当前任务决定。

## 请求规模

- 此模型公开的上下文窗口是 **262,144 token**。OpenRouter 的 Perplexity 适配器未公布固定的图片数量和 HTTP 请求体字节上限，实际还受上游限制。图片放在顶层 `state` 数组，用内联 data URL。
- 约会稿实测同一请求可传 **38 张帧图、约 160 KiB 的 AST 和 18 道题**，HTTP JSON 请求体约 **2.20 MB**，计 **79,804 输入 token**。这是成功样本的规模。纯文字对照是 **72,389 token**。
- 同一个 `state` 可以供多道题共享。帧图可以独立传入，各题通过文字引用图或节点的 ID。图片范围与批次由任务决定，例如保留整帧判断布局，或用局部图看小元素。
- 免费额度按请求计数。收到 `429` 时按返回额度或冷却信息处理，也可以使用现有 MelonBuild 资料继续完成任务。使用已配置且允许的模型与账户。

参考 [模型规格](https://openrouter.ai/perplexity/pplx-decider-v1.3:free) · [图片输入限制](https://openrouter.ai/docs/guides/community/multimodal-decisions) · [免费额度](https://openrouter.ai/docs/api_reference/limits)

## Node.js 示例

```js
import { readFile } from 'node:fs/promises';

const key = process.env.OPENROUTER_API_KEY;
if (!key) throw new Error('Missing OPENROUTER_API_KEY');

const state = [
  { type: 'text', text: '图 A 是约会页设计参考。' },
  {
    type: 'image_url',
    image_url: { url: `data:image/png;base64,${await readFile('frame-a.png', 'base64')}` },
  },
];

const response = await fetch('https://openrouter.ai/api/alpha/decisions', {
  method: 'POST',
  headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
  body: JSON.stringify({
    model: 'perplexity/pplx-decider-v1.3:free',
    state,
    questions: {
      card_boundary: {
        type: 'choice',
        instructions: '图 A 中的活动卡片是否适合作为同一组件的状态变体？',
        criteria: {
          same_component: '职责相同，变化可用数据或状态表达。',
          separate_components: '内容职责或操作明显不同。',
          uncertain: '缺少区分职责或状态的证据。',
        },
      },
    },
  }),
});

if (!response.ok) throw new Error(`OpenRouter HTTP ${response.status}`);
const { answers, usage } = await response.json();
console.log(answers.card_boundary.choice, answers.card_boundary.probabilities, usage);
```
