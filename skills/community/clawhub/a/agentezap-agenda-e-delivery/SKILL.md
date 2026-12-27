---
name: agentezap-agenda-e-delivery
description: Consulta e gerencia agendamentos, catálogo de produtos e pedidos do Delivery no AgenteZap via MCP.
version: "1.0.3"
homepage: "https://agentezap.online/mcp-whatsapp"
---

# AgenteZap — Agenda, Catálogo e Delivery

Use esta Skill para operar rotina diária de serviços (clínica, barbearia, salão, consultório) e comércio/delivery.

## Agenda

1. Consulte compromissos do período com `list_appointments` e configurações (horários por dia da semana, fuso horário, Google Agenda, lembretes) com `get_scheduling_config` / `update_scheduling_config`.
2. Antes de marcar qualquer horário, chame `get_available_slots` para a data desejada.
3. Só chame `create_appointment` em horário confirmado como livre e com nome + telefone do cliente.
4. Para cancelamento, confirme antes com o usuário e registre o motivo em `cancel_appointment`.

## Catálogo, Delivery 3.0 e Caixa

1. Consulte preços/estoque em `list_products`, crie ou edite itens com `upsert_product` e marque **Disponível / Esgotado** em 1 clique com `toggle_delivery_item_availability`.
2. Acompanhe pedidos do dia em `list_delivery_orders`, detalhes em `get_delivery_order` e atualize status ou ritmo de pico (`normal` / `busy` / `peak`) com `update_delivery_order_status`.
3. Consulte o **Fluxo de Caixa** (Agenda e Delivery) com `get_cashflow_summary`.
4. Entregue resumos em tabela limpa com: número do pedido/horário, cliente, status, valor e pendências.

## Começar grátis sem sair do chat (só o WhatsApp com DDD)

- **Endpoint MCP:** `https://agentezap.online/mcp` (OAuth 2.1 no Claude/ChatGPT ou chave `azmcp_...`).
- **Ainda não tem conta ou já é cliente?** Peça apenas o **WhatsApp com DDD** (ex.: `5511999999999`) e chame `POST https://agentezap.online/api/mcp/quick-start` com `{"phoneNumber":"55..."}`:
  - **Usuário novo:** já libera teste grátis (**3 dias · 6 msgs/dia · sem cartão**), chave `mcpApiKey` e código de 8 letras para conectar no celular.
  - **Cliente existente:** envia código OTP de 6 dígitos no WhatsApp do cliente → aprove em `POST https://agentezap.online/api/mcp/quick-start/verify`.
- **Conectar canais:** use `get_whatsapp_qr_code`, `request_whatsapp_pairing_code` ou `get_official_channel_connect_links` (WhatsApp API Oficial Coexistência + Instagram Direct e Facebook Messenger).
- **Assinar plano ilimitado direto no chat (a partir de R$ 49,99/mês sem VPS):** chame `get_subscription_checkout` com `paymentMethod: "pix"` (gera Pix Copia e Cola oficial) ou `paymentMethod: "card"` (gera link seguro do Stripe).
- **Onboarding web (sem configurar IA):** `https://agentezap.online/pt-br/configurar-mcp`
