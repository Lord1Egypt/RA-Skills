# AI 应用开发完整模板

> 注：所有代码基于官方 OpenAI SDK（兼容豆包/DeepSeek/通义千问等所有OpenAI兼容接口），不依赖重型框架，复制即可运行，避免框架版本变动导致代码失效。需要更复杂流程时再引入LangChain/LlamaIndex。
>
> ⚠️ **数据外发提示**：下面示例会把提示词、用户输入、检索到的文档发送给你配置的模型服务商（可以是第三方云）。上线前必须：① 只发送完成任务所必需的内容，过滤密钥/令牌/个人信息/客户数据；② 在隐私政策或界面上明确告知用户数据会发送给哪个服务商；③ 敏感场景改用私有化部署或本地模型；④ 日志中不要落盘完整原文；检索到的文档与对话记录若需留存须脱敏并设置保留期/删除机制。

## 一、基础 LLM 对话接口

### 1. OpenAI/豆包兼容 SDK 流式对话（SSE）
```typescript
import OpenAI from 'openai';
import { randomUUID } from 'node:crypto';

// 初始化客户端（豆包/DeepSeek/通义都兼容OpenAI格式，改baseURL即可）
// 凭据与端点必须配套：不要把 A 厂商的 Key 发给 B 厂商的地址
const provider = process.env.LLM_PROVIDER || (process.env.ARK_API_KEY ? 'ark' : 'openai');
const apiKey = provider === 'ark' ? process.env.ARK_API_KEY : process.env.OPENAI_API_KEY;
if (!apiKey) throw new Error('缺少模型 API Key：按 LLM_PROVIDER 设置 ARK_API_KEY 或 OPENAI_API_KEY');
const client = new OpenAI({
  apiKey,
  baseURL: process.env.OPENAI_BASE_URL || (provider === 'ark' ? 'https://ark.cn-beijing.volces.com/api/v3' : undefined),
});

// 流式对话接口 (Fastify)
export default async function chatRoute(fastify) {
  fastify.post('/api/chat', async (request, reply) => {
    const { messages, model = process.env.MODEL } = request.body as {
      messages: Array<{ role: 'system' | 'user' | 'assistant'; content: string }>;
      model?: string;
    };
    if (!model) {
      reply.code(400).send({ code: 400, message: '缺少 MODEL 配置' });
      return;
    }

    // 设置 SSE 响应头
    reply.raw.setHeader('Content-Type', 'text/event-stream; charset=utf-8');
    reply.raw.setHeader('Cache-Control', 'no-cache, no-transform');
    reply.raw.setHeader('Connection', 'keep-alive');
    reply.raw.setHeader('X-Accel-Buffering', 'no'); // Nginx 关闭缓冲，流式立即返回
    const requestId = randomUUID();
    reply.raw.write(`data: ${JSON.stringify({ requestId, type: 'start' })}\n\n`);

    try {
      // 隐私提示：此请求会把输入/上下文发给外部模型服务商；先去掉密钥、个人信息与客户数据，并已告知用户。
      const stream = await client.chat.completions.create({
        model,
        messages: [
          { role: 'system', content: '你是一个专业的助手，回答准确、简洁。' },
          ...messages,
        ],
        stream: true,
        temperature: 0.3,
        max_tokens: 2000,
      });

      let fullContent = '';
      for await (const chunk of stream) {
        const content = chunk.choices[0]?.delta?.content || '';
        if (content) {
          fullContent += content;
          reply.raw.write(`data: ${JSON.stringify({ type: 'chunk', content, requestId })}\n\n`);
        }
      }

      reply.raw.write(`data: ${JSON.stringify({ type: 'end', fullContent, requestId })}\n\n`);
    } catch (error) {
      reply.raw.write(`data: ${JSON.stringify({ type: 'error', message: error.message, requestId })}\n\n`);
    } finally {
      reply.raw.end();
    }
  });
}
```

### 2. 前端消费 SSE 流式响应（原生Fetch，无依赖）
```typescript
interface ChatOptions {
  messages: Array<{ role: string; content: string }>;
  onChunk: (fullText: string, delta: string) => void;
  onDone?: (fullText: string) => void;
  onError?: (error: string) => void;
  signal?: AbortSignal;
}

export async function streamChat({ messages, onChunk, onDone, onError, signal }: ChatOptions) {
  let fullText = '';

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ messages }),
      signal,
    });

    if (!response.ok) throw new Error(`请求失败: ${response.status}`);
    if (!response.body) throw new Error('浏览器不支持流式响应');

    const reader = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split('\n\n');
      buffer = parts.pop() || ''; // 保留最后一个不完整片段

      for (const part of parts) {
        const line = part.replace(/^data:\s*/, '').trim();
        if (!line || line === '[DONE]') continue;
        try {
          const data = JSON.parse(line);
          if (data.type === 'chunk') {
            fullText += data.content;
            onChunk(fullText, data.content);
          } else if (data.type === 'error') {
            throw new Error(data.message);
          } else if (data.type === 'end') {
            onDone?.(fullText);
          }
        } catch (e) {
          console.warn('解析SSE消息失败:', e, line);
        }
      }
    }

    return fullText;
  } catch (error) {
    if (error.name !== 'AbortError') {
      onError?.(error.message);
    }
    throw error;
  }
}

// 使用示例
// streamChat({
//   messages: [{ role: 'user', content: '你好' }],
//   onChunk: (full, delta) => setAnswer(full),
//   onDone: (full) => console.log('完成', full),
// });
```

## 二、最小 RAG 检索增强问答系统
不依赖重型框架，核心流程100行代码实现，方便理解原理：

```typescript
import OpenAI from 'openai';
const client = new OpenAI({ /* 同上 */ });

// 1. 文本切分（按字符+重叠，简单可靠）
export function splitText(text: string, chunkSize = 800, overlap = 100) {
  const chunks: { content: string; index: number }[] = [];
  let i = 0;
  while (i < text.length) {
    chunks.push({
      content: text.slice(i, i + chunkSize),
      index: chunks.length,
    });
    i += chunkSize - overlap;
  }
  return chunks;
}

// 2. 生成Embedding向量
export async function embed(texts: string[]): Promise<number[][]> {
  // 隐私提示：此请求会把输入/上下文发给外部模型服务商；先去掉密钥、个人信息与客户数据，并已告知用户。
  const response = await client.embeddings.create({
    model: 'doubao-embedding', // 或 text-embedding-3-small
    input: texts,
  });
  return response.data.map(d => d.embedding);
}

// 3. 余弦相似度计算
function cosineSimilarity(a: number[], b: number[]) {
  let dot = 0, normA = 0, normB = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }
  return dot / (Math.sqrt(normA) * Math.sqrt(normB));
}

// 4. RAG问答类
export class SimpleRAG {
  private chunks: { content: string; embedding: number[] }[] = [];

  // 添加文档
  async addDocument(text: string) {
    const chunks = splitText(text);
    const embeddings = await embed(chunks.map(c => c.content));
    chunks.forEach((chunk, i) => {
      this.chunks.push({ content: chunk.content, embedding: embeddings[i] });
    });
  }

  // 检索相关片段
  async query(question: string, topK = 3) {
    const qEmbedding = (await embed([question]))[0];
    const results = this.chunks
      .map(chunk => ({
        content: chunk.content,
        score: cosineSimilarity(qEmbedding, chunk.embedding),
      }))
      .sort((a, b) => b.score - a.score)
      .slice(0, topK);
    return results;
  }

  // 带引用回答
  async answer(question: string) {
    const contexts = await this.query(question, 3);
    const contextText = contexts.map((c, i) => `[${i+1}] ${c.content}`).join('\n\n');

    // 隐私提示：此请求会把输入/上下文发给外部模型服务商；先去掉密钥、个人信息与客户数据，并已告知用户。
    const response = await client.chat.completions.create({
      model: 'doubao-seed-2-1-pro',
      temperature: 0.1,
      messages: [
        {
          role: 'system',
          content: `根据以下上下文回答用户问题。如果上下文里没有答案，直接说"资料中未找到相关信息"，不要编造答案。回答末尾引用来源编号。

上下文：
${contextText}`,
        },
        { role: 'user', content: question },
      ],
    });

    return {
      answer: response.choices[0].message.content,
      references: contexts,
    };
  }
}

// 使用：
// const rag = new SimpleRAG();
// await rag.addDocument(你的文档内容);
// const result = await rag.answer('用户问题');
```

> 注：生产环境向量存储用 PGVector/Pinecone/Chroma 替换内存存储即可，核心逻辑不变。

## 三、Function Calling 工具调用
```typescript
// 工具定义（OpenAI标准格式）
const tools = [
  {
    type: 'function' as const,
    function: {
      name: 'get_weather',
      description: '查询指定城市的实时天气',
      parameters: {
        type: 'object',
        properties: {
          city: { type: 'string', description: '城市名称，如：北京' },
        },
        required: ['city'],
      },
    },
  },
];

// 工具实现
async function callTool(name: string, args: any) {
  switch (name) {
    case 'get_weather':
      // 这里写实际的天气API调用
      return { city: args.city, temperature: '25°C', weather: '晴' };
    default:
      return { error: '未知工具' };
  }
}

// 带工具调用的对话循环
export async function chatWithTools(messages: any[]) {
  // 隐私提示：此请求会把输入/上下文发给外部模型服务商；先去掉密钥、个人信息与客户数据，并已告知用户。
  const response = await client.chat.completions.create({
    model: 'doubao-seed-2-1-pro',
    messages,
    tools,
    tool_choice: 'auto',
  });

  const message = response.choices[0].message;
  messages.push(message);

  // 如果有工具调用，执行工具后二次调用
  if (message.tool_calls?.length) {
    for (const toolCall of message.tool_calls) {
      const args = JSON.parse(toolCall.function.arguments);
      const result = await callTool(toolCall.function.name, args);
      messages.push({
        tool_call_id: toolCall.id,
        role: 'tool',
        name: toolCall.function.name,
        content: JSON.stringify(result),
      });
    }
    // 把工具结果发给模型生成最终回答
    // 隐私提示：此请求会把输入/上下文发给外部模型服务商；先去掉密钥、个人信息与客户数据，并已告知用户。
    const finalResponse = await client.chat.completions.create({
      model: 'doubao-seed-2-1-pro',
      messages,
      tools,
    });
    return finalResponse.choices[0].message.content;
  }

  return message.content;
}
```

## 四、AI 应用约定
1. **流式输出必做**：用户等待体验提升巨大，不要等全部生成完再返回
2. **温度设置**：知识问答/代码生成/工具调用用低温度(0-0.3)，创意写作可以高温度(0.7-1)
3. **Token控制**：system prompt + 检索上下文 + 用户输入不要超过模型context window，长文档先做摘要
4. **错误降级**：LLM调用失败要有友好提示，不要直接crash，配置超时和重试（最多1次）
5. **敏感词过滤**：用户输入和模型输出都建议过一遍敏感词检测
6. **成本控制**：记录每次调用的token用量，设置用户配额，大模型用贵的模型，简单分类用小模型
7. **幻觉防控**：RAG场景明确要求"只能根据上下文回答"，要求给出处引用，不要让模型自由发挥
8. **Embedding缓存**：相同内容的embedding不要重复生成，缓存到数据库，省钱省时间
9. **RAG 数据隐私**：入库的原文、向量与缓存可能含用户隐私、密钥或内部文档——入库前脱敏/过滤，设置保留期与访问控制，支持按用户删除时同步清理向量库与缓存，不要把整份私有数据无限期留库
