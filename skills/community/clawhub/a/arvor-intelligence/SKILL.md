---
name: arvor-intelligence
description: Inteligência territorial do Brasil por CEP, endereço, coordenada ou município, com renda, escolaridade, demografia, segurança, tecido empresarial (CNPJ), imóveis de fundos, agro, clima e o Índice Arvor, cada número com fonte, data e método. Use sempre que a tarefa pedir para avaliar um endereço, bairro ou cidade do Brasil, escolher ponto comercial, planejar expansão de varejo, enriquecer uma lista de CEPs, comparar municípios, dar contexto a crédito, seguro, logística ou imóveis, ou consultar dados do IBGE e do Censo por território, mesmo que a pessoa não cite a Arvor. Brazilian location intelligence (CEP, census tract, municipality) through the Arvor Intelligence MCP server or HTTP API.
---

# Arvor Intelligence

Dados territoriais do Brasil para decisões de negócio. A unidade é sempre o território (setor censitário, CEP, bairro ou município), nunca uma pessoa.

## Conexão

- Servidor MCP: `https://ai.arvor.co/mcp` (HTTP, JSON-RPC).
- API HTTP: `https://ai.arvor.co` (rotas em `/openapi.json`).
- Autenticação: cabeçalho `Authorization: Bearer <chave de API>` ou `x-api-key`.

## Primeiro passo

1. Chame `get_started`. Funciona sem chave e devolve o guia em JSON: cadastro, preços, pacotes e regras.
2. Sem chave também funcionam `get_pricing`, `start_signup`, `check_signup`, `list_playbooks` e `suggest_locations`.
3. Se uma ferramenta responder `code: "API_KEY_MISSING"`, a pessoa ainda não configurou a chave. Chame `start_signup` e siga a skill `arvor-intelligence-conta`: ela aprova no navegador e `check_signup` devolve a chave. A conta nasce com 100 créditos.

## Qual ferramenta usar

| Necessidade | Ferramenta | Custo |
|---|---|---|
| Achar o código IBGE de uma cidade | `suggest_locations` | sem custo, sem chave |
| Indicadores e Índice Arvor de um CEP | `enrich_cep` | 1 crédito |
| O mesmo a partir de latitude e longitude | `enrich_coordinates` | 2 créditos |
| Texto livre (endereço, cidade, CEP) para território | `resolve_search` | 1 crédito |
| Laudo completo de um ponto ou comparação de 2 a 5 locais | `run_territorial_analysis` | 25 (padrão) ou 50 (profunda) |
| Pergunta sobre um laudo já feito | `followup_analysis_run` | 5 créditos |
| Pergunta aberta aos especialistas territoriais | `query_territorial_agent` | por uso, cerca de 44 créditos |
| Coerência entre o que um cliente declarou e o território | `evaluate_retail_quiz` | 5 créditos, exige consentimento |
| Censo 2022, pirâmide etária, PIB, renda, perfil rural do município | `get_municipal_census`, `get_age_pyramid`, `get_municipal_gdp`, `get_income_distribution`, `get_rural_profile` | sem custo |
| Imóveis de FIIs e companhias abertas | `search_fii_properties`, `lookup_public_companies` | sem custo |
| Catálogo de camadas e de playbooks | `list_territorial_layers`, `list_playbooks` | sem custo |
| Laudos anteriores | `list_analysis_runs`, `get_analysis_run` | sem custo |
| Saldo e compra de créditos | `get_credit_balance`, `create_credit_checkout` | sem custo |

Comece pelo que não custa: os indicadores municipais respondem boa parte das perguntas sobre uma cidade. Use as ferramentas pagas quando a pergunta for sobre um CEP, um endereço ou um raio.

Entrada, permissão e custo de cada ferramenta: `references/guia-completo.md`.

## Gasto

- Diga o custo antes de uma chamada paga e peça confirmação para laudos e para o agente territorial.
- Confira o saldo com `get_credit_balance` antes de uma sequência de chamadas.
- Envie `X-Idempotency-Key` (ou o argumento `idempotencyKey`) em chamadas pagas. Repetir com a mesma chave não cobra de novo.
- Leia `creditsCharged` na resposta e informe o que foi gasto.
- Erro 402: mostre saldo e falta (`currentBalance`, `shortfall`) e ofereça `create_credit_checkout` com o pacote sugerido.

## Como apresentar os dados

- Território não é indivíduo. Nunca atribua a uma pessoa o indicador do setor, do CEP ou do município.
- Repita o `method` de cada número: `measured` é medido, `estimated` é estimado. Renda e escolaridade por CEP são estimativas.
- `null` é dado ausente ou protegido por sigilo. Nunca trate como zero.
- Cite a fonte, a data de referência e as ressalvas (`caveats`) que vêm na resposta.
- Indicador municipal vale para o município. Não o apresente como dado de um bairro ou de um raio.
- O Índice Arvor é contexto territorial. Não substitui bureau de crédito e não decide crédito sozinho.
- Grupos de religião, cor ou raça e etnia servem para descrever o território. Não derive deles perfil individual, risco ou segmentação.
- Em imóveis de FIIs, conte declarações de fundos. Não extrapole vacância para o mercado.
