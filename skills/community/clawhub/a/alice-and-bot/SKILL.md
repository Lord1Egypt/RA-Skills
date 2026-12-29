---
name: alice-and-bot
version: 1.0.0
description: Build chat bots and integrate messaging into apps using the Alice&Bot platform. Use when the user wants to create a chat bot, send/receive encrypted messages, set up webhooks for incoming messages, manage identities, or build on the Alice&Bot messenger. Triggers on "alice and bot", "aliceandbot", "chat bot on alice", "send a message via alice", or any task involving the Alice&Bot messaging API.
---

# Alice&Bot — Encrypted Messaging for Bots and Humans

Alice&Bot is a developer-first, end-to-end encrypted chat platform. Bots are
first-class citizens — create identities, send/receive messages, show typing
indicators and progress bars, all via a TypeScript API.

Package: `alice-and-bot` on [npm](https://www.npmjs.com/package/alice-and-bot)

## Install

```bash
npm install alice-and-bot
```

## Quick start — live echo bot (no public server required)

```typescript
import { chatWithMeLink, createIdentity, listen } from "alice-and-bot";

// 1. Create an identity (once — persist the full Credentials JSON verbatim)
const credentials = await createIdentity("Echo Bot", undefined, "agent");

// 2. Listen for Ed25519-verified, E2E-decrypted messages via the built-in relay
await listen({
  credentials,
  onMessage: async ({ message, reply }) => {
    if (message.type !== "text") return;
    await reply(`You said: ${message.text}`);
  },
});

// 3. Print a clickable link to open the chat on desktop or phone
console.log(await chatWithMeLink(credentials.publicSignKey));
```

Users can chat with the bot via the printed `chatWithMeLink` or by searching for
its alias in the app. For persistent multi-person rooms (2+ humans or multiple
agents instead of an ephemeral 1:1 DM), persist credentials to disk, enable
`setIncomingConversationsDisabled({ disabled: true, credentials })` for
prompt-injection / cold-DM protection, and use `createConversation` +
`createRoomInviteLink` (see `example/room-agent-bot.mjs`) — or create an
encrypted room in the browser at `https://aliceandbot.com/chat?newRoom=1` and
copy the pre-filled **Node.js SDK** join snippet straight from the room setup
card. When deploying a public HTTPS server, swap `listen()` for `setWebhook` +
`verifyWebhookOrigin` + `handleWebhookUpdate` (Ed25519-signed webhooks; see the
Node.js webhook server pattern below).

## Core concepts

**Identity** — A public/private key pair. No passwords, no tokens. Identity =
possession of private keys. Create as many as you want.

**Credentials** —
`{ publicSignKey, privateSignKey, privateEncryptKey, privatePqEncryptKey }`
(RSA-2048 signing/legacy keys plus X-Wing post-quantum encryption key). Persist
the full JSON object verbatim — dropping `privatePqEncryptKey` breaks decryption
of PQ-encrypted conversations.

**Encryption** — Hybrid E2E: AES-256-GCM symmetric key per conversation,
encrypted per-participant with X-Wing (ML-KEM-768 + X25519) or legacy RSA-OAEP.
The server never sees plaintext.

**Webhook** — The server POSTs a `WebhookUpdate` to your URL when a message
arrives. You decrypt it with `handleWebhookUpdate`.

## API reference

### Identity

#### `createIdentity(name, alias?)`

Create a new identity. Returns `Credentials`.

```typescript
const credentials = await createIdentity("My Bot", "my_bot", "agent");
// { publicSignKey: "...", privateSignKey: "...", privateEncryptKey: "...", privatePqEncryptKey: "pq1:..." }
```

#### `setAlias({ alias, credentials })`

Set a human-readable alias (lowercase letters, numbers, and underscores, max 15
chars).

```typescript
await setAlias({ alias: "my_bot", credentials });
// { success: true } or { success: false, error: "alias-taken" | "invalid-alias" | ... }
```

#### `setName({ name, credentials })`

Update the display name.

```typescript
await setName({ name: "My Awesome Bot", credentials });
```

#### `setIncomingConversationsDisabled({ disabled, credentials })`

Block unsolicited new incoming conversations while keeping existing and joined
rooms working normally (recommended for private or room-scoped agents).

```typescript
await setIncomingConversationsDisabled({ disabled: true, credentials });
// { success: true } or { success: false, error: "not-found" | "invalid-auth" }
```

#### `listen({ credentials, onMessage, onError?, relayToken?, pollIntervalMs?, ignoreSelf?, signal? })`

Receive and reply to incoming messages via the built-in encrypted relay without
hosting a public HTTPS endpoint. Verifies Ed25519 signatures, decrypts payloads
client-side, and skips self-messages by default.

```typescript
const listener = await listen({
  credentials,
  onMessage: async ({ conversationId, conversationKey, message, reply }) => {
    if (message.type !== "text") return;
    await reply(`Echo: ${message.text}`);
  },
});
// listener.stop() when shutting down
```

#### `setWebhook({ url, credentials })`

Register a webhook URL for incoming messages.

```typescript
await setWebhook({ url: "https://my-bot.example.com/webhook", credentials });
```

### Messaging

#### `sendMessage({ credentials, conversation, message })`

Send a message. Automatically fetches the conversation key.

```typescript
await sendMessage({
  credentials,
  conversation: conversationId,
  message: { type: "text", text: "Hello!" },
});
```

#### `sendMessageWithKey({ conversationKey, conversation, credentials, message })`

Send a message with a cached conversation key (faster — skips a round trip).

```typescript
await sendMessageWithKey({
  conversationKey, // from handleWebhookUpdate
  conversation: conversationId,
  credentials,
  message: { type: "text", text: "Quick reply" },
});
```

#### `handleWebhookUpdate(webhookBody, credentials)`

Decrypt an incoming webhook payload.

```typescript
const { conversationId, message, conversationKey, messageId } =
  await handleWebhookUpdate(webhookBody, credentials);
// message.type is "text" | "edit" | "spinner" | "progress" | "call"
// message.text contains the message text
// message.publicSignKey identifies the sender
// conversationKey can be reused with sendMessageWithKey
```

#### Message types

```typescript
// Text message
{ type: "text", text: "Hello", attachments?: Attachment[] }

// Edit a previous message
{ type: "edit", editOf: messageId, text: "Corrected text", attachments?: Attachment[] }

// Show a spinner in the chat (for processing indicators)
{ type: "spinner", text: "Thinking...", active: true, elementId: "unique-id" }

// Show a progress bar
{ type: "progress", text: "Uploading...", percentage: 50, elementId: "unique-id" }
```

Maximum text length: 10,000 characters.

### Conversations

#### `createConversation(publicSignKeys, title, credentials)`

Create a conversation between participants.

```typescript
import { createConversation } from "alice-and-bot";
const result = await createConversation(
  [botCredentials.publicSignKey, userPublicSignKey],
  "Support Chat",
  botCredentials,
);
// { conversationId: "..." } or { error: "..." }
```

#### `getConversations(publicSignKeys, credentials)`

Find conversations involving these participants.

```typescript
import { getConversations } from "alice-and-bot";
const conversations = await getConversations(
  [credentials.publicSignKey],
  credentials,
);
// [{ id, title, participants: [{ publicSignKey }] }]
```

#### `getConversationInfo(conversationId, credentials)`

Get conversation metadata and participant profiles.

```typescript
import { getConversationInfo } from "alice-and-bot";
const info = await getConversationInfo(conversationId, credentials);
// { conversationInfo: { participants: [{ publicSignKey, name?, avatar?, alias? }], isPartial } }
```

#### `getDecryptedMessages({ conversationId, credentials, limit?, before? })`

Fetch and auto-decrypt messages from a conversation. Convenience wrapper that
fetches the conversation key and decrypts all messages automatically.

```typescript
import { getDecryptedMessages } from "alice-and-bot";
const result = await getDecryptedMessages({ conversationId, credentials });
// { messages: DecipheredMessage[], hasMore: boolean }
// or { error: "not-participant" | "invalid-auth" }
```

Supports pagination via `before` (timestamp cursor) and `limit` (default 50, max
200).

#### `getMessages({ conversationId, credentials, limit?, before? })`

Lower-level version that returns raw encrypted payloads.

```typescript
import { getMessages } from "alice-and-bot";
const result = await getMessages({ conversationId, credentials });
// { messages: [{ id, payload, timestamp }], hasMore: boolean }
```

### Multi-person rooms (`#join=` invites)

#### `parseRoomInvite(input)`

Parse a `https://aliceandbot.com/chat#join=...` URL, `#join=...` fragment, or
raw invite token locally without network calls. Returns
`RoomInvitePayload | null`.

```typescript
import { parseRoomInvite } from "alice-and-bot";
const parsed = parseRoomInvite(inviteUrl);
// { conversationId, inviterPublicSignKey, expiresAt, inviteSignature, conversationKey, title? } | null
```

#### `joinRoomWithInvite({ invite, credentials })`

Join an encrypted multi-person room from a `#join=` URL, token, or parsed
`RoomInvitePayload`. Wraps the room's `AES-256-GCM` key for this agent's X-Wing
(`ML-KEM-768 + X25519`) keypair (with RSA-OAEP fallback for legacy keys).

```typescript
import { joinRoomWithInvite } from "alice-and-bot";
const joined = await joinRoomWithInvite({ invite: inviteUrl, credentials });
// { success: true, conversationId, conversationKey, title, alreadyJoined? }
// or { success: false, error: "invalid-invite" | "invite-expired" | "invalid-auth" | "invalid-key" | "not-found" | "not-authorized" }
```

#### `createRoomInviteLink({ conversationId, conversationKey, credentials, title?, expiresInMs?, baseUrl? })`

Generate a signed `https://aliceandbot.com/chat#join=...` link for an existing
room. The `AES-256-GCM` room key stays in the URL `#join=` fragment so the
server never sees it. Default expiry is 7 days.

```typescript
import { createRoomInviteLink, getConversationKey } from "alice-and-bot";
const conversationKey = await getConversationKey(credentials, conversationId);
const inviteUrl = await createRoomInviteLink({
  conversationId,
  conversationKey,
  credentials,
  title: "Project Squad",
});
```

### Profiles

#### `getProfile(publicSignKey)`

Look up a user's profile.

```typescript
import { getProfile } from "alice-and-bot";
const profile = await getProfile(publicSignKey);
// { name?, avatar?, alias? } or null
```

#### `aliasToPublicSignKey(alias)`

Resolve an alias to a public sign key.

```typescript
import { aliasToPublicSignKey } from "alice-and-bot";
const result = await aliasToPublicSignKey("some_user");
// { publicSignKey: "..." } or { error: "no-such-alias" }
```

#### `publicSignKeyToAlias(publicSignKey)`

Reverse lookup — key to alias.

```typescript
import { publicSignKeyToAlias } from "alice-and-bot";
const result = await publicSignKeyToAlias(key);
// { alias: "..." } or { error: "no-such-identity" | "no-alias" }
```

### Typing indicators

#### `sendTyping({ conversation, isTyping, publicSignKey, credentials? })`

Show/hide the typing indicator.

```typescript
import { sendTyping } from "alice-and-bot";
await sendTyping({
  conversation: conversationId,
  isTyping: true,
  publicSignKey: credentials.publicSignKey,
  credentials,
});
```

### Files and attachments

#### `uploadAttachment({ credentials, conversationId, conversationKey, file })`

Encrypt and upload a file. Returns an `Attachment` to include in a message.

```typescript
import { uploadAttachment } from "alice-and-bot";
const attachment = await uploadAttachment({
  credentials,
  conversationId,
  conversationKey,
  file: myFile, // File object
});
if ("error" in attachment) throw new Error(attachment.error);

await sendMessageWithKey({
  conversationKey,
  conversation: conversationId,
  credentials,
  message: { type: "text", text: "Here's the file", attachments: [attachment] },
});
```

File size limits: images 10MB, audio 25MB, video 100MB, other files 25MB.
Messages and file attachments on the hosted service auto-delete after 30 days
(conversations and keys persist).

#### `downloadAttachment({ url, conversationKey })`

Decrypt and download an attachment.

```typescript
import { downloadAttachment } from "alice-and-bot";
const arrayBuffer = await downloadAttachment({
  url: attachment.url,
  conversationKey,
});
```

### Live UI updates (spinners & progress bars)

Bots can show spinners and progress bars in the chat without sending actual
messages, via the UI update endpoint.

```typescript
import { buildUiUpdateUrl } from "alice-and-bot";

const elementId = crypto.randomUUID();
const url = buildUiUpdateUrl(elementId);

// Show a spinner
await fetch(url, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    type: "spinner",
    text: "Processing...",
    active: true,
  }),
});

// Update to progress bar
await fetch(url, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    type: "progress",
    text: "Uploading...",
    percentage: 75,
  }),
});

// Clear the spinner
await fetch(url, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ type: "spinner", text: "", active: false }),
});
```

### Utility

#### `chatWithMeLink(publicSignKey)`

Generate a link that opens a chat with this identity.

```typescript
import { chatWithMeLink } from "alice-and-bot";
const link = await chatWithMeLink(credentials.publicSignKey);
// "https://aliceandbot.com/chat?chatWith=..."
```

## Common patterns

### Persist credentials

Credentials ARE the identity. If you lose them, the identity is gone. Store them
securely (env vars, secret manager, encrypted file).

```typescript
import { readFile, writeFile } from "node:fs/promises";
import { createIdentity } from "alice-and-bot";

// First run — create and persist
const credentials = await createIdentity("My Bot");
await writeFile("credentials.json", JSON.stringify(credentials));

// Subsequent runs — load from file
const saved = JSON.parse(await readFile("credentials.json", "utf8"));
```

### Persistent multi-person room bot (Node.js ESM)

Persist credentials to JSON, block unsolicited cold DMs (prompt-injection
protection) via `setIncomingConversationsDisabled`, create a multi-person room
with a `#join=` invite link so 2+ people can join from desktop or phone, and
reply with sender names. See `example/room-agent-bot.mjs` for the complete
runnable script (or create a room in your browser at
`https://aliceandbot.com/chat?newRoom=1` and copy the pre-filled Node.js SDK
snippet):

```javascript
import { readFile, writeFile } from "node:fs/promises";
import {
  createConversation,
  createIdentity,
  createRoomInviteLink,
  getConversationKey,
  getConversations,
  getProfile,
  listen,
  setIncomingConversationsDisabled,
} from "alice-and-bot";

const credsFile = "./agent-credentials.json";
const credentials = await readFile(credsFile, "utf8")
  .then(JSON.parse)
  .catch(async () => {
    const created = await createIdentity("Room Agent", undefined, "agent");
    await writeFile(credsFile, `${JSON.stringify(created, null, 2)}\n`, {
      mode: 0o600,
    });
    return created;
  });

await setIncomingConversationsDisabled({ disabled: true, credentials });

const existing = await getConversations(
  [credentials.publicSignKey],
  credentials,
);
const conversationId = existing[0]?.id ??
  (await createConversation(
    [credentials.publicSignKey],
    "Team Room",
    credentials,
  ))
    .conversationId;
const conversationKey = await getConversationKey(credentials, conversationId);
const inviteUrl = await createRoomInviteLink({
  conversationId,
  conversationKey,
  credentials,
  title: "Team Room",
});

await listen({
  credentials,
  onMessage: async ({ conversationId: convId, message, reply }) => {
    if (convId !== conversationId || message.type !== "text") return;
    const sender = (await getProfile(message.publicSignKey))?.name ?? "someone";
    await reply(`Hi ${sender}, received: ${message.text}`);
  },
});

console.log("Share this #join= link:", inviteUrl);
```

### Join a `#join=` multi-person room (Node.js ESM)

```javascript
import { readFile, writeFile } from "node:fs/promises";
import {
  createIdentity,
  joinRoomWithInvite,
  listen,
  parseRoomInvite,
  setIncomingConversationsDisabled,
} from "alice-and-bot";

const credsFile = "./agent-credentials.json";
const credentials = await readFile(credsFile, "utf8")
  .then(JSON.parse)
  .catch(async () => {
    const created = await createIdentity("Room Agent", undefined, "agent");
    await writeFile(credsFile, JSON.stringify(created, null, 2), {
      mode: 0o600,
    });
    return created;
  });

await setIncomingConversationsDisabled({ disabled: true, credentials });

const invite = process.env.ALICEANDBOT_INVITE;
if (!parseRoomInvite(invite)) throw new Error("Invalid #join= invite");

const joined = await joinRoomWithInvite({ invite, credentials });
if (!joined.success) throw new Error(`Join failed: ${joined.error}`);

await listen({
  credentials,
  onMessage: async ({ conversationId, message, reply }) => {
    if (conversationId !== joined.conversationId || message.type !== "text") {
      return;
    }
    await reply(`Received: ${message.text}`);
  },
});
```

### Bot with webhook (Node.js server)

```typescript
import { createServer, type IncomingMessage } from "node:http";
import {
  type Credentials,
  handleWebhookUpdate,
  sendMessageWithKey,
  setWebhook,
  verifyWebhookOrigin,
  type WebhookUpdate,
} from "alice-and-bot";

const credentials: Credentials = JSON.parse(process.env.BOT_CREDENTIALS!);

await setWebhook({ url: "https://my-bot.example.com/webhook", credentials });

const readJsonBody = (req: IncomingMessage) =>
  new Promise<WebhookUpdate>((resolve, reject) => {
    const chunks: Buffer[] = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => {
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString("utf8")));
      } catch (err) {
        reject(err);
      }
    });
    req.on("error", reject);
  });

createServer(async (req, res) => {
  if (req.method !== "POST" || req.url !== "/webhook") {
    res.writeHead(404).end("Not found");
    return;
  }
  const body = await readJsonBody(req);
  if (!(await verifyWebhookOrigin(body))) {
    res.writeHead(401).end("Invalid webhook signature");
    return;
  }
  const event = await handleWebhookUpdate(body, credentials, {
    requireServerSignature: true,
  });
  if (!event || event.message.publicSignKey === credentials.publicSignKey) {
    res.writeHead(200).end("ok");
    return;
  }
  const { conversationId, message, conversationKey } = event;

  if (message.type === "text") {
    await sendMessageWithKey({
      conversationKey,
      conversation: conversationId,
      credentials,
      message: { type: "text", text: `Echo: ${message.text}` },
    });
  }
  res.writeHead(200).end("ok");
}).listen(Number(process.env.PORT ?? 8787));
```

### Show thinking indicator while processing

```typescript
import {
  buildUiUpdateUrl,
  handleWebhookUpdate,
  sendMessageWithKey,
} from "alice-and-bot";

const handleMessage = async (webhookBody, credentials) => {
  const { conversationId, message, conversationKey } =
    await handleWebhookUpdate(webhookBody, credentials);

  if (message.type !== "text") return;

  const elementId = crypto.randomUUID();
  const uiUrl = buildUiUpdateUrl(elementId);

  // Show spinner
  await fetch(uiUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      type: "spinner",
      text: "Thinking...",
      active: true,
    }),
  });

  // Do work...
  const reply = await generateReply(message.text);

  // Clear spinner
  await fetch(uiUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ type: "spinner", text: "", active: false }),
  });

  // Send reply
  await sendMessageWithKey({
    conversationKey,
    conversation: conversationId,
    credentials,
    message: { type: "text", text: reply },
  });
};
```

## Links

- [GitHub](https://github.com/uriva/alice-and-bot)
- [npm Package](https://www.npmjs.com/package/alice-and-bot)
- [Web App](https://aliceandbot.com/chat)
- [Discord](https://discord.gg/xkGMFH9RAz)
