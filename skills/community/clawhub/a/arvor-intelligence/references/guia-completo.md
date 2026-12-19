# Arvor Intelligence

> Inteligência territorial do Brasil para empresas: um CEP, endereço, coordenada ou município entra e saem indicadores de renda, escolaridade, demografia, segurança, tecido empresarial, imóveis de fundos, agro e clima, com o Índice Arvor de 0 a 1000, fonte, data e método de cada número. API HTTP e servidor MCP remoto, pagos por uso em créditos que não expiram.

In short (English): territorial intelligence for Brazil as a pay-per-use HTTP API and remote MCP server. Send a postal code (CEP), address, coordinate or municipality; get income, education, demographics, safety, business density, listed real-estate funds, agribusiness and climate indicators with source, date and method. 6 tools work without a key (start with `get_started`). Everything else needs an API key. An agent can start the sign-up itself with `start_signup`: the person opens a link, signs in or creates the account, approves a short code, and the agent receives a spend-capped key. The account starts with 100 free credits.

- Cobertura: os 5.570 municípios do Brasil, os setores censitários do Censo 2022 e os CEPs de oito dígitos.
- Unidade de análise: o território (setor censitário, CEP, bairro ou município), nunca uma pessoa.
- Não é bureau de crédito nem substitui Serasa ou SPC.
- Não cria perfil político, religioso ou de risco de uma pessoa.
- Não identifica moradores, produtores rurais nem donos de empresas individuais.

## 1. Endereços

- Servidor MCP: `https://ai.arvor.co/mcp` (POST, JSON-RPC 2.0, Streamable HTTP, protocolo 2025-06-18)
- API HTTP: `https://ai.arvor.co`
- OpenAPI: https://ai.arvor.co/openapi.json
- Este guia em JSON: https://ai.arvor.co/v1/agents/guide
- Índice curto: https://ai.arvor.co/llms.txt
- Desenvolvedores: https://intelligence.arvor.co/developers

Configuração de um cliente MCP:

```json
{
  "mcpServers": {
    "arvor-intelligence": {
      "type": "http",
      "url": "https://ai.arvor.co/mcp",
      "headers": {
        "Authorization": "Bearer <chave de API>"
      }
    }
  }
}
```

Guarde a chave numa variável de ambiente do cliente e faça o cabeçalho ler dela. A chave não deve aparecer na conversa.
Sem o cabeçalho, o servidor continua respondendo `initialize`, `tools/list` e as ferramentas livres.

## 2. Fluxo recomendado para um agente

1. Chame `get_started` (sem chave) para ler este guia em JSON.
2. Se a pessoa ainda não tem conta ou chave, explique o que o serviço entrega, mostre o preço com `get_pricing` e chame `start_signup`: ela aprova no navegador e `check_signup` devolve a chave.
3. Com a chave configurada, confira o saldo com `get_credit_balance`.
4. Antes de cada chamada paga, diga o custo. Envie `X-Idempotency-Key` para poder repetir sem cobrar de novo.
5. Leia `creditsCharged` na resposta e informe o que foi gasto.
6. Se vier 402, mostre o saldo e o que falta e ofereça `create_credit_checkout` com o pacote sugerido.
7. Ao apresentar dados, siga a seção 9.

## 3. Sem conta ou sem chave

Ferramentas livres: `get_started`, `get_pricing`, `start_signup`, `check_signup`, `list_playbooks`, `suggest_locations`.

Uma ferramenta que exige chave, chamada sem chave, responde HTTP 200 com `isError: true` e este corpo:

```json
{
  "error": "Esta ferramenta precisa de uma chave de API. ...",
  "code": "API_KEY_MISSING",
  "tool": "enrich_cep",
  "cost": "1 crédito (3 no total quando exige geocodificação Google).",
  "requiredScope": "geo:read",
  "signupUrl": "https://intelligence.arvor.co/cadastro?utm_source=agente",
  "apiKeysUrl": "https://intelligence.arvor.co/console/api-keys",
  "welcomeCredits": 100,
  "agentSignup": {
    "tool": "start_signup",
    "steps": [
      "..."
    ]
  },
  "freeTools": [
    "get_started",
    "get_pricing",
    "start_signup",
    "check_signup",
    "list_playbooks",
    "suggest_locations"
  ]
}
```

## 4. Cadastro e autenticação

### 4.1 Cadastro iniciado pelo agente

O agente abre um pedido, a pessoa aprova no navegador e o agente recebe a chave. Nenhuma senha passa pelo agente.

1. Chame start_signup (ou POST /v1/agents/connect). Não precisa de chave.
2. Mostre à pessoa o link e o código de oito letras que vieram na resposta.
3. Ela abre o link, entra ou cria a conta (a conta nasce com 100 créditos de boas-vindas), confere o código e aprova. O aceite dos termos e a aprovação são sempre da pessoa.
4. Ao aprovar, ela escolhe o limite de créditos da chave (500 se não mudar) e se o agente pode criar links de pagamento.
5. Chame check_signup (ou POST /v1/agents/connect/token) a cada 5 segundos até a resposta deixar de ser pending. O código vale 15 minutos.
6. A chave vem uma única vez. Guarde-a na configuração do cliente MCP ou numa variável de ambiente e não a repita na conversa.
7. A chave vale 90 dias e nunca gerencia outras chaves. A pessoa pode revogá-la quando quiser no console.

- Ferramentas MCP: `start_signup` e `check_signup`. Rotas HTTP: `POST /v1/agents/connect` e `POST /v1/agents/connect/token`. Todas respondem sem chave.
- Tela de aprovação: https://intelligence.arvor.co/console/conectar. Quem aprova precisa estar com a conta aberta e poder gerenciar chaves.
- Permissões da chave: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`. `billing:write` entra só se a pessoa marcar que o agente pode criar links de pagamento.
- Respostas da consulta: `pending` (espere e repita), `approved` (traz `apiKey` uma única vez), `denied`, `expired` e `consumed` (a chave já foi entregue).
- O nome que o agente informa em `clientName` aparece para a pessoa como texto não verificado.

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect \
  -H "content-type: application/json" \
  -d '{"clientName":"Meu agente"}'
```

```json
{
  "deviceCode": "arvdc_<64 caracteres hexadecimais>",
  "userCode": "BCDF-GHJK",
  "verificationUri": "https://intelligence.arvor.co/console/conectar",
  "verificationUriComplete": "https://intelligence.arvor.co/console/conectar/BCDF-GHJK",
  "expiresIn": 900,
  "interval": 5
}
```

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect/token \
  -H "content-type: application/json" \
  -d '{"deviceCode":"arvdc_..."}'
```

### 4.2 Cadastro pelo console

1. Peça à pessoa para abrir https://intelligence.arvor.co/cadastro?utm_source=agente e entrar com e-mail e senha ou com uma conta social (Google, LinkedIn, X ou Meta).
2. Ela informa os dados da conta e aceita os termos. O aceite é sempre da pessoa, nunca do agente.
3. A conta nasce com 100 créditos de boas-vindas.
4. Em https://intelligence.arvor.co/console/api-keys ela cria uma chave de API com as permissões recomendadas e, se quiser, um limite de créditos para a chave.
5. Ela configura a chave no cliente MCP ou no ambiente do agente. Nunca peça para colar a chave na conversa.

- Cabeçalho: `Authorization: Bearer <chave de API>` ou `x-api-key: <chave de API>`.
- Formato da chave: arv_live_... (produção) ou arv_test_... (teste).
- A chave pode ter validade, lista de IPs, limite por minuto e limite de créditos próprio.
- O cadastro pede aceite dos termos e dados fiscais para a nota de serviço. Por isso é feito pela pessoa, no navegador.

Permissões de uma chave:

- `geo:read`: Geodados & Enriquecimento. Consultas de CEP, coordenadas, setores censitários e busca geográfica.
- `score:read`: Índices territoriais. Leitura de índices contextuais, indicadores socioeconômicos e comparativos.
- `runs:write`: Execuções de análise. Criação e acompanhamento de análises territoriais profundas e perguntas de acompanhamento.
- `mcp:invoke`: Ferramentas MCP & Agente. Invocação de ferramentas remotas MCP e consultas do agente territorial.
- `quiz:write`: Quiz do varejista com consentimento. Avaliação e registro de respostas de quiz isoladas por organização.
- `billing:read`: Leitura Financeira. Consulta de saldo de créditos, extrato de créditos e status de notas fiscais.
- `billing:write`: Operações Financeiras & Fiscais. Criação de sessões de pagamento e do portal de cobrança, atualização de perfil fiscal e reemissão de NFS-e.
- `keys:manage`: Gestão de Chaves de API. Criação, rotação, revogação e consulta de auditoria de chaves da organização.

Recomendadas para um agente: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`, `billing:write`. Dispense `keys:manage`: um agente não precisa criar outras chaves.

## 5. Créditos, uso e gastos

- A conta nasce com 100 créditos. Créditos comprados não expiram.
- Saldo: `get_credit_balance` no MCP ou `GET /v1/credits/balance` na API (permissão `billing:read`).
- Extrato, assinatura e notas: `GET /v1/billing/summary` (permissão `billing:read`).
- Toda resposta paga traz o campo `creditsCharged` e os cabeçalhos `X-Arvor-Credits-Charged`, `X-Arvor-Credits-Remaining` e `X-Arvor-Request-Id`.
- Envie X-Idempotency-Key em toda chamada paga. Repetir a chamada com a mesma chave não cobra de novo. A repetição volta com `X-Arvor-Idempotent-Replay: true`.
- Uma análise que falha devolve os créditos sozinha. Um CEP sem território na avaliação de coerência também.
- O MCP não tem sobretaxa: cada ferramenta custa o mesmo que a rota HTTP por trás dela.
- Para limitar o gasto de um agente, a pessoa define um limite de créditos na própria chave.

Sem custo:

- Catálogo de camadas, playbooks e preços.
- Autocomplete de municípios e UFs.
- Indicadores municipais: Censo 2022, pirâmide etária, PIB, distribuição de renda e perfil rural.
- Consultas de imóveis de FIIs e de companhias abertas na CVM.
- Saldo de créditos e leitura de análises já feitas.

Tabela de preços por operação:

| Operação | Rota | Créditos | Observação |
|---|---|---|---|
| Enriquecimento por CEP | `GET /v1/enrich/cep/:cep` | 1 | CEP no índice local. Com geocodificação Google, 3 créditos no total. |
| Resolução Geográfica | `POST /v1/search/resolve` | 1 | Busca local. Com geocodificação Google, 3 créditos no total. |
| Enriquecimento Espacial (Lat/Lon) | `POST /v1/enrich/geo` | 2 | Consulta por latitude e longitude: território de origem e vizinhança territorial. |
| Mais lugares do entorno | `POST /v1/runs/:id/places` | 10 | Uma busca extra de lugares em uma análise já feita, por grupo ou tipo de lugar que passou do limite da lista. |
| Street Recon Fotorealista | `POST /v1/runs (+streetPhoto)` | 3 | Captura visual complementar de fachada/entorno para contextualização de ponto. |
| Avaliação do quiz com consentimento | `POST /v1/quiz/evaluate` | 5 | Enriquecimento territorial combinado com motor contextual isolado do varejista. |
| Follow-up Analítico de Run | `POST /v1/runs/:id/chat` | 5 | Pergunta interativa sobre um laudo territorial já consolidado com citações. |
| Consulta simples pela API | `POST /v1/agent/query` | 10 | Pergunta ao analista Arvor IA, com respostas fundamentadas em múltiplas consultas territoriais. |
| Síntese Comparativa Multi-Local | `POST /v1/runs (compare)` | 10 | Camada adicional de comparação estatística e ranking entre múltiplos pontos. |
| Análise Territorial Padrão | `POST /v1/runs (standard)` | 25 | Coleta territorial completa, estabelecimentos do entorno e laudo executivo estruturado. |
| Análise Territorial Profunda | `POST /v1/runs (deep)` | 50 | Diagnóstico estendido com malha ampliada, contexto de mercado e síntese avançada. |

Preços por uso:

- Pergunta ao agente territorial (`query_territorial_agent`): cerca de 44 créditos. O turno reserva até 100, cobra o que usou e devolve o resto. Exige saldo de ao menos 30.
- Imagem gerada: 30 créditos. Foto de um lugar: 3. Geocodificação Google de um endereço fora do índice local: 3 no total.

## 6. Comprar créditos

- `avulso-500`: 500 créditos por R$ 99,00 (compra única), R$ 0,198 por crédito.
- `avulso-2500`: 2.500 créditos por R$ 399,00 (compra única), R$ 0,1596 por crédito.
- `avulso-10k`: 10.000 créditos por R$ 1.490,00 (compra única), R$ 0,149 por crédito.
- `starter-1k`: 1.000 créditos por R$ 149,00 (assinatura mensal), R$ 0,149 por crédito.
- `growth-10k`: 10.000 créditos por R$ 1.390,00 (assinatura mensal), R$ 0,139 por crédito.
- `scale-50k`: 50.000 créditos por R$ 6.450,00 (assinatura mensal), R$ 0,129 por crédito.

1. Com a permissão billing:write, chame create_credit_checkout com o packId escolhido pela pessoa.
2. Entregue o link devolvido para a pessoa pagar no Stripe. O agente não digita dados de pagamento.
3. Depois do pagamento, confira o saldo com get_credit_balance. Os créditos comprados não expiram.
4. Sem billing:write, mande a pessoa para https://intelligence.arvor.co/console/billing.

Pela API: `POST /v1/billing/checkout` com o corpo `{"packId": "avulso-500"}` devolve `checkoutUrl`. O pagamento é confirmado pelo Stripe e os créditos entram sozinhos.
Tabela pública de preços: https://intelligence.arvor.co/precos. Catálogo em JSON, sem chave: `GET /v1/billing/catalog`.

## 7. Erros

| HTTP | Código | O que fazer |
|---|---|---|
| 401 | API_KEY_MISSING | Chamada sem chave. Na API HTTP vem com `help` (links de cadastro). No MCP vem como resultado da ferramenta, com `isError: true`. |
| 401 | API_KEY_INVALID_FORMAT, API_KEY_EXPIRED, API_KEY_REVOKED | A pessoa cria ou rotaciona a chave no console. |
| 402 | INSUFFICIENT_CREDITS | Traz `currentBalance`, `requiredCredits` e `shortfall`. Ofereça `create_credit_checkout`. |
| 403 | INSUFFICIENT_SCOPE | A chave não tem a permissão da ferramenta. Traz `requiredScope`. |
| 403 | API_KEY_CREDIT_LIMIT_EXCEEDED | A chave atingiu o limite de créditos definido para ela. O saldo da conta não foi usado. |
| 403 | IP_NOT_ALLOWED | O endereço de origem está fora da lista de IPs da chave. |
| 403 | ONBOARDING_REQUIRED | A pessoa ainda não concluiu o cadastro. |
| 409 | REQUEST_IN_PROGRESS | A mesma chave de idempotência ainda está em execução. Espere o `Retry-After` e repita. |
| 429 | RATE_LIMIT_EXCEEDED | Limite por minuto da chave. Respeite `Retry-After`. |
| 409 | AGENT_CONNECT_ALREADY_DECIDED, AGENT_CONNECT_EXPIRED | O pedido de conexão já foi respondido ou expirou. Comece outro com `start_signup`. |
| 503 | CONTROL_PLANE_UNAVAILABLE | Indisponibilidade temporária. Nada foi cobrado. Tente de novo em instantes. |

No MCP, erros da API chegam como erro JSON-RPC com `data.httpStatus` e `data.errorCode`. O 402 traz também `data.currentBalance`, `data.shortfall` e `data.purchase`.

## 8. Ferramentas MCP

25 ferramentas. Resumo de permissão e custo:

- `search_fii_properties` (permissão `geo:read`): Sem custo.
- `lookup_public_companies` (permissão `geo:read`): Sem custo.
- `enrich_cep` (permissão `geo:read`): 1 crédito (3 no total quando exige geocodificação Google).
- `enrich_coordinates` (permissão `geo:read`): 2 créditos.
- `evaluate_retail_quiz` (permissão `quiz:write`): 5 créditos, devolvidos se o CEP não tiver território.
- `resolve_search` (permissão `geo:read`): 1 crédito (3 no total quando exige geocodificação Google).
- `run_territorial_analysis` (permissão `runs:write`): 25 créditos (padrão) ou 50 (profunda). Comparação: 25 por local mais 10. Foto da rua: mais 3. Devolvidos se a análise falhar.
- `followup_analysis_run` (permissão `runs:write`): 5 créditos.
- `get_rural_profile` (permissão `geo:read`): Sem custo.
- `get_income_distribution` (permissão `geo:read`): Sem custo.
- `get_municipal_gdp` (permissão `geo:read`): Sem custo.
- `get_municipal_census` (permissão `geo:read`): Sem custo.
- `get_age_pyramid` (permissão `geo:read`): Sem custo.
- `list_territorial_layers` (permissão `geo:read`): Sem custo.
- `get_credit_balance` (permissão `billing:read`): Sem custo.
- `list_analysis_runs` (permissão `runs:write`): Sem custo.
- `get_analysis_run` (permissão `runs:write`): Sem custo.
- `query_territorial_agent` (permissão `mcp:invoke`): Por uso: cerca de 44 créditos por pergunta. Reserva até 100 e devolve o que não usar. Exige saldo de ao menos 30.
- `suggest_locations` (sem chave): Sem custo.
- `list_playbooks` (sem chave): Sem custo.
- `get_started` (sem chave): Sem custo.
- `get_pricing` (sem chave): Sem custo.
- `start_signup` (sem chave): Sem custo.
- `check_signup` (sem chave): Sem custo.
- `create_credit_checkout` (permissão `billing:write`): Sem custo.

### `search_fii_properties`

Declarações de imóveis e terrenos de FIIs por município IBGE, fundo, ticker B3 ou ISIN em term, nome ou raio em metros (latitude e longitude juntas). Pontos estimados por endereço ou empreendimento. Consulte geocoding, cityBasis e locationReview para fonte e limites. Uma declaração não equivale a um prédio único. Segmento do fundo não confirma uso do imóvel. Use event para filtrar vacância positiva, aumento desde o trimestre anterior, obra em curso ou vacância e inadimplência simultâneas (vacant_delinquent). previous só compara declarações equivalentes.

- Rota HTTP equivalente: `POST /v1/cvm/properties`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "municipioIbgeId": {
      "type": "string"
    },
    "term": {
      "type": "string"
    },
    "cnpj": {
      "type": "string"
    },
    "limit": {
      "type": "integer"
    },
    "offset": {
      "type": "integer"
    },
    "event": {
      "type": "string",
      "enum": [
        "vacant",
        "vacancy_up",
        "under_construction",
        "vacant_delinquent"
      ]
    },
    "segment": {
      "type": "string"
    },
    "mappedOnly": {
      "type": "boolean"
    },
    "latitude": {
      "type": "number"
    },
    "longitude": {
      "type": "number"
    },
    "radiusMeters": {
      "type": "integer"
    }
  }
}
```

### `lookup_public_companies`

Consulta empresas abertas por ticker, nome, logradouro ou CEP em term, CNPJ de empresa ou investida em cnpj, ou município IBGE. Sede e correspondência são endereços administrativos da CVM. Participação não prova controle. Separe contas individuais e consolidadas. Não infira faturamento local, crédito ou lojas abertas. Sinais de comunicados exigem leitura na fonte.

- Rota HTTP equivalente: `POST /v1/cvm/companies`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "municipioIbgeId": {
      "type": "string"
    },
    "term": {
      "type": "string"
    },
    "cnpj": {
      "type": "string"
    },
    "limit": {
      "type": "integer"
    },
    "offset": {
      "type": "integer"
    },
    "stakeOffset": {
      "type": "integer"
    }
  }
}
```

### `enrich_cep`

Enriquece um CEP brasileiro até granularidade de setor censitário/zona/local, retornando Índice Arvor, métricas auditáveis (medidas vs estimadas), incerteza, ressalvas e `dataBasis` (renda em valores do mês de referência e escolaridade da PNAD, estimadas com Censo 2022 e PNAD Contínua do IBGE). Ao citar renda, escolaridade ou o índice, informe a referência e que são estimativas. Quando a camada de tecido empresarial está carregada, a resposta traz também o bloco `businessFabric` (agregados do cadastro de CNPJ da Receita Federal, com o mês de referência): nota de 0 a 1000 e faixa, nível dos dados (o próprio CEP, a região do CEP ou o município), contagens de empresas ativas, aberturas e baixas, componentes e taxas da região do CEP ou do município, segmentos e atividades em destaque com a comparação com o Brasil e os sinais área emergente, endereço de registro concentrado, potencial empresarial acima do esperado para a renda estimada e município com registros atraídos por incentivo fiscal (`flags.attractedRegistrations`: muitas empresas registradas ali funcionam em outros lugares, prática permitida por lei; os números de empresas não refletem só a atividade local e a nota vem nula porque não é comparável). Valor nulo é dado não divulgado para preservar o sigilo, nunca zero. Não traz CNPJ, nomes nem endereços de empresas. Quando há nota de tecido empresarial, ela entra no Índice Arvor com peso de 15% (`score.modelVersion` termina em v1.3) e o campo `scoreWithoutFabric` traz, só para comparação, o índice do mesmo lugar sem o tecido empresarial. Sem essa nota, o Índice Arvor é calculado sem o tecido empresarial (`score.modelVersion` termina em v1.2).

- Rota HTTP equivalente: `GET /v1/enrich/cep/:cep`
- Permissão: `geo:read`
- Custo: 1 crédito (3 no total quando exige geocodificação Google).
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "cep"
  ],
  "properties": {
    "cep": {
      "type": "string",
      "description": "CEP brasileiro (8 dígitos, com ou sem hífen)."
    }
  }
}
```

### `enrich_coordinates`

Resolve latitude/longitude para o setor censitário/zona correspondente e retorna indicadores socioeconômicos, demográficos, Índice Arvor auditável e `dataBasis` (referências e notas de método da renda e da escolaridade). Sem CEP, o bloco `businessFabric` (tecido empresarial, quando carregado) vem do município.

- Rota HTTP equivalente: `POST /v1/enrich/geo`
- Permissão: `geo:read`
- Custo: 2 créditos.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "latitude",
    "longitude"
  ],
  "properties": {
    "latitude": {
      "type": "number"
    },
    "longitude": {
      "type": "number"
    },
    "radiusMeters": {
      "type": "integer",
      "default": 500
    }
  }
}
```

### `evaluate_retail_quiz`

Análise de coerência: compara o que uma pessoa ou empresa declarou (com consentimento LGPD explícito) com o território do CEP e devolve veredito, itens comparados, pontos a conferir e próximo passo. Devolve os créditos se o CEP não tiver território. Para pessoa com CPF, a resposta traz também o bloco pep: a conferência na lista pública federal de pessoas expostas politicamente. O CPF só coincide pelos seis dígitos do meio, então a confirmação é pelo nome: os registros coincidentes vêm com cargo, órgão e período, e o nome de cada registro só aparece quando holderName confere (status confirmada_por_nome); sem holderName ou com nome diferente, o nome vem nulo. Esse bloco não muda o veredito nem a cobrança. Para empresa com CNPJ, a resposta traz o bloco registry: a conferência no cadastro público de CNPJ da Receita Federal (com o mês de referência), com situação cadastral, abertura, atividades, natureza jurídica, porte, Simples e MEI e município registrados, os pontos a conferir (situação diferente de ativa, businessCategory fora das atividades registradas, município do CEP diferente do cadastro, CNPJ fora do cadastro, MEI com annualRevenueBrl acima do limite anual do MEI) e o contexto. Para CNPJ que não está ativo, a empresa pode vir só com a situação cadastral, a data e o motivo (company.detail = situacao), com os demais campos nulos. Negócio de pessoa física, como MEI, vem sem nome. Sem o cadastro carregado, o status é cadastro_nao_carregado. Esse bloco também não muda o veredito nem a cobrança.

- Rota HTTP equivalente: `POST /v1/quiz/evaluate`
- Permissão: `quiz:write`
- Custo: 5 créditos, devolvidos se o CEP não tiver território.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "quizId",
    "cep",
    "consent",
    "answers"
  ],
  "properties": {
    "quizId": {
      "type": "string"
    },
    "externalSubjectRef": {
      "type": "string",
      "description": "Referência do cliente no seu sistema. Obrigatória quando taxId não é enviado. Nunca um CPF ou CNPJ: esses vão em taxId."
    },
    "cep": {
      "type": "string"
    },
    "consent": {
      "type": "object",
      "required": [
        "granted",
        "consentVersion",
        "recordedAt"
      ]
    },
    "answers": {
      "type": "object"
    },
    "subjectType": {
      "type": "string",
      "enum": [
        "pessoa",
        "empresa"
      ]
    },
    "declared": {
      "type": "object",
      "description": "Dados declarados, todos opcionais: monthlyIncomeBrl, incomeScope, occupation, occupationGroup, sex, ageBand, educationLevel, workCep, businessCategory, averageTicketBrl, annualRevenueBrl, investmentBrl, propertyValueBrl, propertyAreaM2. annualRevenueBrl é o faturamento anual da empresa em reais: com o CNPJ de um MEI, é comparado com o limite anual do MEI (R$ 81.000, proporcional no ano de abertura) no bloco registry; não vai para o modelo."
    },
    "taxId": {
      "type": "object",
      "description": "CPF (pessoa) ou CNPJ (empresa) do cliente, enviado com o consentimento dele. Aceita número formatado ou sem pontuação; o CNPJ pode conter letras. A resposta traz só o número mascarado e uma impressão digital da sua organização.",
      "required": [
        "kind",
        "number"
      ],
      "additionalProperties": false,
      "properties": {
        "kind": {
          "type": "string",
          "enum": [
            "cpf",
            "cnpj"
          ]
        },
        "number": {
          "type": "string"
        }
      }
    },
    "holderName": {
      "type": "string",
      "maxLength": 160,
      "description": "Nome completo do titular (nome e sobrenome), opcional e só com CPF em taxId. Usado apenas para comparar com os nomes da lista pública de pessoas expostas politicamente e confirmar uma coincidência de dígitos; não vai para o modelo e não é guardado. Sem números."
    }
  }
}
```

### `resolve_search`

Detecta automaticamente e resolve um CEP, endereço brasileiro, município, UF ou par de coordenadas (lat, lon), retornando candidato principal, alternativas e prévia territorial (1 crédito).

- Rota HTTP equivalente: `POST /v1/search/resolve`
- Permissão: `geo:read`
- Custo: 1 crédito (3 no total quando exige geocodificação Google).
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "description": "CEP, endereço, município (ex.: 'Curitiba', 'Campinas SP'), UF ou 'lat, lon'."
    },
    "countryCode": {
      "type": "string",
      "enum": [
        "BR"
      ],
      "default": "BR"
    }
  }
}
```

### `run_territorial_analysis`

Executa uma análise territorial completa (Geo + Places + Laudo JSON estruturado) em um dos 9 playbooks B2B (varejo, imobiliário, KYC, segurança, seguros, logística, crédito contextual, perfil cliente ou comparativo de 2 a 5 locais). Reembolsa créditos automaticamente em caso de falha. Cada local traz o bloco `businessFabric` (tecido empresarial do cadastro de CNPJ) quando a camada está carregada.

- Rota HTTP equivalente: `POST /v1/runs`
- Permissão: `runs:write`
- Custo: 25 créditos (padrão) ou 50 (profunda). Comparação: 25 por local mais 10. Foto da rua: mais 3. Devolvidos se a análise falhar.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "description": "Território principal (CEP, endereço, município, UF ou coordenadas)."
    },
    "additionalQueries": {
      "type": "array",
      "maxItems": 4,
      "items": {
        "type": "string"
      },
      "description": "Até 4 territórios adicionais para comparação lado a lado."
    },
    "playbook": {
      "type": "string",
      "enum": [
        "retail_expansion",
        "real_estate_intel",
        "kyc_background_context",
        "customer_fit_enrichment",
        "security_intelligence",
        "insurance_underwriting",
        "logistics_last_mile",
        "agro_territory",
        "credit_context_risk",
        "area_comparison"
      ],
      "default": "retail_expansion"
    },
    "depth": {
      "type": "string",
      "enum": [
        "standard",
        "deep",
        "compare"
      ],
      "default": "standard"
    },
    "radiusMeters": {
      "type": "integer",
      "minimum": 200,
      "maximum": 5000,
      "default": 1000
    },
    "includeStreetPhoto": {
      "type": "boolean",
      "default": false
    },
    "customObjective": {
      "type": "string"
    },
    "subjectContext": {
      "type": "object",
      "description": "Contexto opcional de negócio, imóvel ou cliente final (atributos de cliente final exigem consent.granted = true sob LGPD)."
    }
  }
}
```

### `followup_analysis_run`

Envia uma pergunta de acompanhamento contextual sobre uma execução de análise territorial existente (5 créditos).

- Rota HTTP equivalente: `POST /v1/runs/:id/chat`
- Permissão: `runs:write`
- Custo: 5 créditos.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "runId",
    "question"
  ],
  "properties": {
    "runId": {
      "type": "string",
      "description": "Identificador runId retornado por run_territorial_analysis."
    },
    "question": {
      "type": "string",
      "description": "Pergunta analítica de acompanhamento sobre a execução."
    }
  }
}
```

### `get_rural_profile`

Retorna o perfil territorial rural, climático e de logística de um município brasileiro (código IBGE de 7 dígitos, gratuito no Beta): clima mensal dos últimos 12 meses + normal 1991-2020 e anomalias (NASA POWER, grade ~50 km), produção agrícola em toneladas com tendência de 5 anos (IBGE SIDRA PAM 5457), pecuária e silvicultura/extração vegetal (PPM 3939 e PEVS 289), VAB Agropecuário e participação no PIB (PIB 5938) e ecossistema CNPJ de agro e logística (Receita Federal, com sigilo k_cell = 5: contagens de 1 a 4 são suprimidas como null, nunca 0). Não avalia propriedades individuais nem identifica produtores.

- Rota HTTP equivalente: `GET /v1/rural/municipio/:municipioIbgeId`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$",
      "description": "Código IBGE de 7 dígitos do município (ex.: '5107925' para Sorriso/MT)."
    }
  }
}
```

### `get_income_distribution`

Renda mensal por município IBGE. Média, primeiro quartil, mediana, terceiro quartil e máximo amostral. Distinguir estimativa municipal, PNAD por domínio amostral e Censo municipal por pessoa. Sem inferências individuais. Consulta gratuita com geo:read. Preserve fontes, métodos, bases e ressalvas.

- Rota HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/income-distribution`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_municipal_gdp`

PIB total municipal do IBGE em reais de 2023, população, PIB per capita calculado pela Arvor e equivalentes pelo IPCA. Inclui região imediata e microrregião histórica. Informe o código IBGE municipal. Preços atualizados não medem produção de outro ano. Sem PIB de bairro ou raio. Consulta gratuita com geo:read. Preserve fontes, métodos, bases e ressalvas.

- Rota HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/gdp`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_municipal_census`

Censo 2022 por município IBGE. Religião (10 anos ou mais) e internet domiciliar são estimativas da amostra. Cor ou raça, número de etnias e línguas indígenas são do universo. Uso descritivo municipal, sem perfil individual, segmentação ou score. Consulta gratuita com geo:read. Preserve fontes, métodos, bases e ressalvas.

- Rota HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/census`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    }
  }
}
```

### `get_age_pyramid`

Retorna a pirâmide etária municipal por sexo em 19 faixas de 5 anos (0-4 até 90+), idade mediana, razão de dependência, participação 60+ e notas metodológicas (gratuito).

- Rota HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/age-pyramid`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "municipioIbgeId"
  ],
  "properties": {
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$",
      "description": "Código IBGE de 7 dígitos do município (ex.: '3550308' para São Paulo/SP)."
    }
  }
}
```

### `list_territorial_layers`

Lista o catálogo versionado de camadas territoriais disponíveis na plataforma (urbano, demografia, renda, educação, segurança, tecido empresarial, imóveis e rural/clima/logística) com granularidade, método, fonte e licenciamento (gratuito).

- Rota HTTP equivalente: `GET /v1/layers`
- Permissão: `geo:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_credit_balance`

Consulta o saldo atual de créditos cumulativos (sem expiração) da organização autenticada (gratuito).

- Rota HTTP equivalente: `GET /v1/credits/balance`
- Permissão: `billing:read`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `list_analysis_runs`

Lista as execuções recentes de análise territorial da organização (gratuito).

- Rota HTTP equivalente: `GET /v1/runs`
- Permissão: `runs:write`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "default": 25
    }
  }
}
```

### `get_analysis_run`

Recupera um laudo territorial já executado e seu histórico de perguntas de acompanhamento (gratuito).

- Rota HTTP equivalente: `GET /v1/runs/:id`
- Permissão: `runs:write`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "runId"
  ],
  "properties": {
    "runId": {
      "type": "string",
      "description": "Identificador runId retornado por run_territorial_analysis."
    }
  }
}
```

### `query_territorial_agent`

Consulta os 10 especialistas territoriais da Arvor (v2.0, CNEFE, Censo 2022, Agro/Clima e eventos territoriais) retornando Canvas estruturado com tabelas, indicadores, ações de mapa e proveniência (cobrança real por uso).

- Rota HTTP equivalente: `POST /v1/agent/harness`
- Permissão: `mcp:invoke`
- Custo: Por uso: cerca de 44 créditos por pergunta. Reserva até 100 e devolve o que não usar. Exige saldo de ao menos 30.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "question"
  ],
  "properties": {
    "question": {
      "type": "string",
      "minLength": 3,
      "maxLength": 2000
    },
    "specialist": {
      "type": "string",
      "default": "auto",
      "enum": [
        "auto",
        "expansao",
        "imobiliario_hoteleiro",
        "agro",
        "risco_credito",
        "setor_publico",
        "logistica",
        "mercado_b2b",
        "saude",
        "educacao",
        "energia_industria"
      ]
    },
    "municipioIbgeId": {
      "type": "string",
      "pattern": "^[0-9]{7}$"
    },
    "cep": {
      "type": "string"
    }
  }
}
```

### `suggest_locations`

Autocomplete gratuito de municípios e UFs brasileiras (sem chave).

- Rota HTTP equivalente: `GET /v1/search/suggest`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "required": [
    "query"
  ],
  "properties": {
    "query": {
      "type": "string",
      "minLength": 2
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 25,
      "default": 8
    }
  }
}
```

### `list_playbooks`

Lista o catálogo público de playbooks territoriais e custos em créditos (gratuito, sem chave).

- Rota HTTP equivalente: `GET /v1/playbooks`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_started`

Comece por aqui. Sem chave e sem custo: explica o que a Arvor Intelligence entrega, como a pessoa se cadastra (a conta nasce com 100 créditos), como autenticar, quais ferramentas funcionam sem chave, quanto cada operação custa e como comprar créditos.

- Rota HTTP equivalente: `GET /v1/agents/guide`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `get_pricing`

Sem chave e sem custo: tabela de preços em créditos por operação e por ferramenta, pacotes de créditos em reais com o preço por crédito e a permissão que cada ferramenta exige. Use antes de uma chamada paga para dizer à pessoa quanto vai custar.

- Rota HTTP equivalente: `GET /v1/billing/catalog`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `start_signup`

Sem chave e sem custo: começa o cadastro ou a conexão de uma pessoa a partir do agente. Devolve um link e um código de oito letras para mostrar à pessoa e um deviceCode para guardar nesta sessão. Ela abre o link, entra ou cria a conta (100 créditos de boas-vindas), confere o código e aprova, escolhendo o limite de créditos da chave. Depois chame check_signup para receber a chave de API. O aceite dos termos e a aprovação são sempre da pessoa: nunca aprove por ela. O código vale 15 minutos.

- Rota HTTP equivalente: `POST /v1/agents/connect`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "clientName": {
      "type": "string",
      "minLength": 2,
      "maxLength": 60,
      "description": "Nome do agente ou do aplicativo, mostrado à pessoa na tela de aprovação (letras, números, espaço, ponto, hífen e sublinhado). Exemplo: Claude Code."
    }
  }
}
```

### `check_signup`

Sem chave e sem custo: consulta o pedido aberto com start_signup. Enquanto a pessoa não responde, devolve status pending; chame de novo a cada 5 segundos. Quando ela aprova, devolve a chave de API uma única vez, com as permissões, o limite de créditos e a validade (90 dias). Guarde a chave na configuração do cliente MCP ou numa variável de ambiente e não a repita na conversa.

- Rota HTTP equivalente: `POST /v1/agents/connect/token`
- Permissão: nenhuma (responde sem chave)
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "deviceCode"
  ],
  "properties": {
    "deviceCode": {
      "type": "string",
      "description": "O deviceCode devolvido por start_signup."
    }
  }
}
```

### `create_credit_checkout`

Cria o link de pagamento (Stripe Checkout) de um pacote de créditos para a pessoa pagar. Exige a permissão billing:write e não debita créditos. O agente nunca informa dados de pagamento: entregue o link à pessoa e confira o saldo com get_credit_balance depois. Créditos comprados não expiram. Veja os pacotes em get_pricing.

- Rota HTTP equivalente: `POST /v1/billing/checkout`
- Permissão: `billing:write`
- Custo: Sem custo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": [
    "packId"
  ],
  "properties": {
    "packId": {
      "type": "string",
      "enum": [
        "avulso-500",
        "avulso-2500",
        "avulso-10k",
        "starter-1k",
        "growth-10k",
        "scale-50k"
      ],
      "description": "Identificador do pacote, como devolvido por get_pricing."
    }
  }
}
```

## 9. Como ler e apresentar os dados

- Território não é indivíduo: nunca atribua a uma pessoa o indicador do setor, do CEP ou do município.
- Repita o campo method de cada número: measured é medido, estimated é estimado.
- Valor null é dado ausente ou protegido por sigilo. Nunca trate como zero.
- Cite fonte, data de referência e as ressalvas (caveats) que vêm na resposta.
- O Índice Arvor é contexto territorial. Não decide crédito sozinho.
- Indicadores municipais valem para o município. Não os apresente como dado de um bairro, endereço ou raio.
- Dados de consentimento: `evaluate_retail_quiz` só aceita dados que a pessoa declarou com consentimento registrado.

## 10. Exemplos HTTP

```bash
curl -sS https://ai.arvor.co/v1/enrich/cep/01310100 \
  -H "Authorization: Bearer $ARVOR_API_KEY" \
  -H "X-Idempotency-Key: pedido-001"
```

```bash
curl -sS -X POST https://ai.arvor.co/mcp \
  -H "content-type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_started","arguments":{}}}'
```

## 11. Termos

- Termos de uso: https://intelligence.arvor.co/termos
- Privacidade: https://intelligence.arvor.co/privacidade
