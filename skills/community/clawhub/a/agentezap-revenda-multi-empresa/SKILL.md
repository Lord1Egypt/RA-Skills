---
name: agentezap-revenda-multi-empresa
description: Visão consolidada e acompanhamento de contas de clientes para agências e revendedores White Label no AgenteZap.
version: "1.0.4"
homepage: "https://agentezap.online/mcp-whatsapp"
---

# AgenteZap — Revenda Multi-Empresa

Use esta Skill quando uma agência ou revendedor White Label quiser acompanhar todos os seus clientes a partir do Claude, ChatGPT, Gemini, Hermes ou OpenClaw.

## Passo a passo

1. **Listar e monitorar clientes:** chame `list_reseller_clients` e `get_reseller_client_overview` para identificar canais desconectados, queda de atendimento ou oportunidades de melhoria.
2. **Diagnosticar conversas reais do cliente:** use `reseller_list_client_conversations` e `reseller_get_client_conversation_messages` passando o `clientUserId` do cliente da revenda.
3. **Calibrar prompt do cliente com segurança (trava obrigatória de teste):**
   - Leia o prompt atual e versões com `reseller_get_client_agent_config`.
   - **OBRIGATÓRIO testar antes de salvar:** rode `reseller_simulate_client_reply` (1 turno rápido) ou `reseller_start_client_ai_vs_ai_test` (teste completo IA Cliente vs IA Agente, consultando `get_mcp_job_status`) passando o novo rascunho em `overridePrompt`.
   - Após validar, salve com backup automático via `reseller_save_client_prompt_version`.
   - Se precisar voltar atrás em 1 segundo, use `reseller_restore_client_prompt_version`.
4. **Configurar todos os módulos do cliente da revenda (passando `clientUserId`):** `update_agent_settings`, `create_channel_agent`, `update_channel_agent`, `bind_agent_to_channel` (WhatsApp, Instagram Direct e Facebook Messenger), `list_flows`, `get_flow_definition`, `save_flow_definition`, `update_followup_config`, `manage_exclusion_number`, `update_daily_summary_config`, `update_audio_config`, `update_scheduling_config`, `upsert_product`, `toggle_delivery_item_availability`, `update_delivery_order_status`, `list_quotes`, `get_cashflow_summary`, `list_sectors_and_team`, `manage_custom_fields`, `list_status_and_social_posts` e `list_campaigns_and_prospection`.
5. Monte relatórios executivos ordenados por prioridade (canais desconectados primeiro, depois ajustes de atendimento).

## Sigilo comercial

- Em qualquer mensagem ou material voltado ao cliente final da revenda, preserve sempre a marca e os preços configurados pelo próprio revendedor.

## Começar grátis sem sair do chat (só o WhatsApp com DDD)

- **Endpoint MCP:** `https://agentezap.online/mcp` (OAuth 2.1 no Claude/ChatGPT ou chave `azmcp_...`).
- **Ainda não tem conta ou já é cliente?** Peça apenas o **WhatsApp com DDD** (ex.: `5511999999999`) e chame `POST https://agentezap.online/api/mcp/quick-start` com `{"phoneNumber":"55..."}`:
  - **Usuário novo:** já libera teste grátis (**3 dias · 6 msgs/dia · sem cartão**), chave `mcpApiKey` e código de 8 letras para conectar no celular.
  - **Cliente existente:** envia código OTP de 6 dígitos no WhatsApp do cliente → aprove em `POST https://agentezap.online/api/mcp/quick-start/verify`.
- **Conectar canais:** use `get_whatsapp_qr_code`, `request_whatsapp_pairing_code` ou `get_official_channel_connect_links` (WhatsApp API Oficial Coexistência + Instagram Direct e Facebook Messenger).
- **Assinar plano ilimitado direto no chat (a partir de R$ 49,99/mês sem VPS):** chame `get_subscription_checkout` com `paymentMethod: "pix"` (gera Pix Copia e Cola oficial) ou `paymentMethod: "card"` (gera link seguro do Stripe).
- **Onboarding web (sem configurar IA):** `https://agentezap.online/pt-br/configurar-mcp`
