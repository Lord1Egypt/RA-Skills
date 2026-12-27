---
name: agentezap-crm-e-vendas
description: Gerencia leads, Kanban, etiquetas, memória comercial e follow-up no AgenteZap via MCP.
version: "1.0.3"
homepage: "https://agentezap.online/mcp-whatsapp"
---

# AgenteZap — CRM, Kanban e Recuperação de Vendas

Use esta Skill para transformar as conversas do WhatsApp em gestão comercial diária.

## Passo a passo

1. Consulte as etapas disponíveis com `list_kanban_stages` e etiquetas com `list_tags`.
2. Busque oportunidades com `list_leads` (filtrando por temperatura: `Ouro`, `Quente`, `Morno`, `Frio`, `Fechado`) ou `get_followup_overview`.
3. Antes de sugerir abordagem ou mover um lead, leia o contexto real com `get_contact_memory` e `get_conversation_messages`.
4. Atualizações permitidas (com confirmação quando em lote):
   - `update_lead_stage` para mover o card no Kanban.
   - `update_lead_notes` para atualizar memória comercial e temperatura.
   - `set_conversation_tag` para aplicar ou remover etiquetas.
   - `toggle_conversation_followup` para ligar ou pausar retomada automática na conversa.
   - `get_followup_config` e `update_followup_config` para ajustar a régua global de follow-up (intervalos mínimos de 10 min, horário comercial, bloquear toques iniciais fora do horário, informações importantes).
   - `list_exclusion_numbers` e `manage_exclusion_number` para gerenciar números que a IA nunca deve responder.
   - `manage_custom_fields` para Campos Personalizados, `list_quotes` para Orçamentos em PDF e `list_campaigns_and_prospection` para acompanhar campanhas e prospecção assistida.
5. Caso o usuário peça para responder diretamente a um lead e o escopo `write` esteja ativo, **mostre primeiro o rascunho da mensagem** e aguarde confirmação antes de chamar `send_whatsapp_text`.

## Boas práticas

- Priorize leads que já pediram preço, data ou pagamento nas últimas 48 horas.
- Respeite opt-out e nunca reative follow-up em atendimento encerrado ou já pago.

## Começar grátis sem sair do chat (só o WhatsApp com DDD)

- **Endpoint MCP:** `https://agentezap.online/mcp` (OAuth 2.1 no Claude/ChatGPT ou chave `azmcp_...`).
- **Ainda não tem conta ou já é cliente?** Peça apenas o **WhatsApp com DDD** (ex.: `5511999999999`) e chame `POST https://agentezap.online/api/mcp/quick-start` com `{"phoneNumber":"55..."}`:
  - **Usuário novo:** já libera teste grátis (**3 dias · 6 msgs/dia · sem cartão**), chave `mcpApiKey` e código de 8 letras para conectar no celular.
  - **Cliente existente:** envia código OTP de 6 dígitos no WhatsApp do cliente → aprove em `POST https://agentezap.online/api/mcp/quick-start/verify`.
- **Conectar canais:** use `get_whatsapp_qr_code`, `request_whatsapp_pairing_code` ou `get_official_channel_connect_links` (WhatsApp API Oficial Coexistência + Instagram Direct e Facebook Messenger).
- **Assinar plano ilimitado direto no chat (a partir de R$ 49,99/mês sem VPS):** chame `get_subscription_checkout` com `paymentMethod: "pix"` (gera Pix Copia e Cola oficial) ou `paymentMethod: "card"` (gera link seguro do Stripe).
- **Onboarding web (sem configurar IA):** `https://agentezap.online/pt-br/configurar-mcp`
