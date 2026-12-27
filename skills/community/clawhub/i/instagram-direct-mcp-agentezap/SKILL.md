---
name: instagram-direct-mcp-agentezap
description: Conecte seu Instagram Direct e automação de comentários via MCP no OpenClaw, Hermes Agent, Claude, ChatGPT e Gemini — leia mensagens, responda DMs, acompanhe CRM, follow-up e relatórios executivos (AgenteZap).
version: "1.0.0"
homepage: "https://agentezap.online/mcp-whatsapp"
---

# Instagram Direct & Comentários MCP — Atendimento e CRM (AgenteZap)

Conecte seu **Instagram Profissional (vinculado à Página do Facebook)** ao **OpenClaw, Hermes Agent, Claude, ChatGPT ou Gemini** via servidor MCP remoto `https://agentezap.online/mcp`.

## Começar grátis direto no chat (3 dias grátis · 6 msgs/dia)

1. Peça apenas o **WhatsApp com DDD** (não precisa de e-mail) e chame `POST https://agentezap.online/api/mcp/quick-start` com `{ "phoneNumber": "55..." }`. Se for novo, já recebe a chave `azmcp_...`; se já for cliente AgenteZap, recebe um código de 6 dígitos no WhatsApp para aprovar em `POST https://agentezap.online/api/mcp/quick-start/verify`.
2. Em seguida, chame `get_official_channel_connect_links` e envie o link oficial `https://agentezap.online/conexao?tab=instagram` para o usuário clicar em **Conectar Facebook e Instagram**.
3. Para assinar o plano ilimitado (a partir de R$ 49,99/mês sem VPS): `https://agentezap.online/plans`.

## Ferramentas principais no MCP

- `list_connections` / `get_official_channel_connect_links`: vê canais Instagram Direct, Facebook Messenger e WhatsApp conectados.
- `list_conversations` / `get_conversation_messages`: lê conversas do Instagram Direct.
- `get_whatsapp_executive_report` / `analyze_lost_and_stalled_leads`: relatórios de vendas e leads parados.
- `list_leads` / `move_lead_stage` / `get_followup_overview`: CRM Kanban e follow-up automático.
