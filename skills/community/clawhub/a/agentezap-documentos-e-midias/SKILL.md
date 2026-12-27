---
name: agentezap-documentos-e-midias
description: Lista e baixa documentos, PDFs, imagens e comprovantes enviados por clientes no WhatsApp via AgenteZap MCP.
version: "1.0.0"
homepage: "https://agentezap.online/mcp-whatsapp"
---

# AgenteZap — Documentos e Mídias por Cliente

Ideal para escritórios de advocacia, contabilidade, clínicas, seguradoras e assistências técnicas que precisam reunir documentos enviados pelos clientes no WhatsApp em pastas organizadas.

## Fluxo recomendado

1. Localize o cliente com `list_conversations` (usando `search` com nome ou telefone).
2. Liste todos os arquivos recebidos na conversa com `list_conversation_media`.
   - Filtre por `direction: "inbound"` quando quiser apenas o que o cliente enviou.
   - Filtre por `mediaType` (`document`, `image`, `audio`, `video`) se o usuário especificou um tipo.
3. Para cada arquivo desejado, chame `get_conversation_media_download`.
   - O retorno traz nome sugerido seguro, mimeType, tamanho e URL de download/referência.
4. Quando o cliente local suportar arquivos no computador (ex.: Claude Desktop, Claude Code, Hermes Agent, OpenClaw), salve em uma estrutura padronizada:
   - `Clientes/<Nome-Normalizado>/<YYYY-MM-DD>_<tipo>_<arquivo>`
5. Monte um checklist final para o usuário indicando:
   - Arquivos encontrados e salvos.
   - Documentos que ainda parecem faltar na conversa (baseado no histórico).

## Segurança

- Sanitize nomes de arquivos antes de gravar no disco (nunca permita `..` ou barras extras).
- Nunca execute arquivos baixados; apenas armazene ou leia como documento.

## Começar grátis sem sair do chat (só o WhatsApp com DDD)

- **Endpoint MCP:** `https://agentezap.online/mcp` (OAuth 2.1 no Claude/ChatGPT ou chave `azmcp_...`).
- **Ainda não tem conta ou já é cliente?** Peça apenas o **WhatsApp com DDD** (ex.: `5511999999999`) e chame `POST https://agentezap.online/api/mcp/quick-start` com `{"phoneNumber":"55..."}`:
  - **Usuário novo:** já libera teste grátis (**3 dias · 6 msgs/dia · sem cartão**), chave `mcpApiKey` e código de 8 letras para conectar no celular.
  - **Cliente existente:** envia código OTP de 6 dígitos no WhatsApp do cliente → aprove em `POST https://agentezap.online/api/mcp/quick-start/verify`.
- **Conectar canais:** use `get_whatsapp_qr_code`, `request_whatsapp_pairing_code` ou `get_official_channel_connect_links` (WhatsApp API Oficial Coexistência + Instagram Direct e Facebook Messenger).
- **Assinar plano ilimitado direto no chat (a partir de R$ 49,99/mês sem VPS):** chame `get_subscription_checkout` com `paymentMethod: "pix"` (gera Pix Copia e Cola oficial) ou `paymentMethod: "card"` (gera link seguro do Stripe).
- **Onboarding web (sem configurar IA):** `https://agentezap.online/pt-br/configurar-mcp`
