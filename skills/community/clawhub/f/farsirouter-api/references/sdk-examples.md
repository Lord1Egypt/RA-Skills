# SDK examples

Every example reads the key from `FARSIROUTER_API_KEY`. Model ids are examples: confirm them against `GET https://api.farsirouter.ir/v1/models`.

## Contents

- [curl](#curl)
- [OpenAI SDK: chat](#openai-sdk-chat)
- [OpenAI SDK: streaming](#openai-sdk-streaming)
- [OpenAI SDK: tool calls](#openai-sdk-tool-calls)
- [OpenAI SDK: embeddings and images](#openai-sdk-embeddings-and-images)
- [Anthropic SDK](#anthropic-sdk)
- [LangChain](#langchain)
- [LlamaIndex](#llamaindex)
- [Vercel AI SDK](#vercel-ai-sdk)
- [List models and prices](#list-models-and-prices)

## curl

```bash
curl https://api.farsirouter.ir/v1/chat/completions \
  -H "Authorization: Bearer $FARSIROUTER_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-v4-flash",
    "messages": [{"role": "user", "content": "Write one short sentence about Tehran."}],
    "max_tokens": 300
  }'
```

```bash
curl https://api.farsirouter.ir/anthropic/v1/messages \
  -H "x-api-key: $FARSIROUTER_API_KEY" \
  -H "anthropic-version: 2023-06-01" \
  -H "Content-Type: application/json" \
  -d '{"model": "claude-sonnet-4.6", "max_tokens": 256, "messages": [{"role": "user", "content": "hi"}]}'
```

## OpenAI SDK: chat

```python
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["FARSIROUTER_API_KEY"], base_url="https://api.farsirouter.ir/v1")

r = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[{"role": "user", "content": "Write one short sentence about Tehran."}],
    max_tokens=300,
)
print(r.choices[0].message.content)
print(r.usage)  # prompt_tokens, completion_tokens, total_tokens
```

```ts
import OpenAI from "openai";

const client = new OpenAI({ apiKey: process.env.FARSIROUTER_API_KEY, baseURL: "https://api.farsirouter.ir/v1" });

const r = await client.chat.completions.create({
  model: "deepseek-v4-flash",
  messages: [{ role: "user", content: "Write one short sentence about Tehran." }],
  max_tokens: 300,
});
console.log(r.choices[0].message.content);
```

The same client works for `embeddings.create`, `images.generate`, `responses.create` and `models.list`.

## OpenAI SDK: streaming

The stream ends with `data: [DONE]`. The last chunk always carries `usage`; `stream_options` is not needed.

```python
stream = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[{"role": "user", "content": "Count from 1 to 5"}],
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
```

```ts
const stream = await client.chat.completions.create({
  model: "deepseek-v4-flash",
  messages: [{ role: "user", content: "Count from 1 to 5" }],
  stream: true,
});
for await (const chunk of stream) {
  process.stdout.write(chunk.choices[0]?.delta?.content ?? "");
}
```

## OpenAI SDK: tool calls

Use a model with `tools` in its `supported_features`.

```python
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]

r = client.chat.completions.create(
    model="deepseek-v4-flash",
    messages=[{"role": "user", "content": "What is the weather in Tehran?"}],
    tools=tools,
)
call = r.choices[0].message.tool_calls[0]
print(call.function.name, call.function.arguments)
```

## OpenAI SDK: embeddings and images

```python
result = client.embeddings.create(model="venice-embed-1", input=["hello world", "second text"])
print(len(result.data), len(result.data[0].embedding))

image = client.images.generate(
    model="venice-flux-1.1-pro",
    prompt="A watercolor painting of the Tehran skyline at sunset",
    n=1,
)
print(image.data[0].url or image.data[0].b64_json[:40])
```

Images are charged per generated image. The cost of `n` images is reserved first, and only the images actually returned are charged.

## Anthropic SDK

The base URL has no `/v1`; the SDK adds it. `max_tokens` is required.

```python
import os
import anthropic

client = anthropic.Anthropic(api_key=os.environ["FARSIROUTER_API_KEY"], base_url="https://api.farsirouter.ir/anthropic")

m = client.messages.create(
    model="claude-sonnet-4.6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Hello!"}],
)
print(m.content[0].text)
```

```ts
import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic({ apiKey: process.env.FARSIROUTER_API_KEY, baseURL: "https://api.farsirouter.ir/anthropic" });

const m = await client.messages.create({
  model: "claude-sonnet-4.6",
  max_tokens: 1024,
  messages: [{ role: "user", content: "Hello!" }],
});
console.log(m.content);
```

Every text model in the catalogue answers on this endpoint, not only Claude models.

## LangChain

```python
import os
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="deepseek-v4-flash",
    base_url="https://api.farsirouter.ir/v1",
    api_key=os.environ["FARSIROUTER_API_KEY"],
)
print(llm.invoke("Hello!").content)
```

```ts
import { ChatOpenAI } from "@langchain/openai";

const llm = new ChatOpenAI({
  model: "deepseek-v4-flash",
  apiKey: process.env.FARSIROUTER_API_KEY,
  configuration: { baseURL: "https://api.farsirouter.ir/v1" },
});
console.log((await llm.invoke("Hello!")).content);
```

## LlamaIndex

```python
import os
from llama_index.llms.openai_like import OpenAILike

llm = OpenAILike(
    model="deepseek-v4-flash",
    api_base="https://api.farsirouter.ir/v1",
    api_key=os.environ["FARSIROUTER_API_KEY"],
    is_chat_model=True,
)
print(llm.complete("Hello!"))
```

## Vercel AI SDK

```ts
import { createOpenAICompatible } from "@ai-sdk/openai-compatible";
import { generateText } from "ai";

const farsirouter = createOpenAICompatible({
  name: "farsirouter",
  baseURL: "https://api.farsirouter.ir/v1",
  apiKey: process.env.FARSIROUTER_API_KEY,
});

const { text } = await generateText({ model: farsirouter("deepseek-v4-flash"), prompt: "Hello!" });
console.log(text);
```

## List models and prices

No key needed.

```python
import json
import urllib.request

with urllib.request.urlopen("https://api.farsirouter.ir/v1/models") as r:
    models = json.load(r)["data"]

text = [m for m in models if m["category"] == "text" and m["pricing"] and "tools" in (m["supported_features"] or [])]
for m in sorted(text, key=lambda m: m["pricing"]["input"])[:5]:
    p = m["pricing"]
    print(m["id"], p["input"], p["output"], p.get("discount_percent"))
```
