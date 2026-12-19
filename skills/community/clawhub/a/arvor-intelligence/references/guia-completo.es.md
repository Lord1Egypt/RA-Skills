# Arvor Intelligence

> Inteligencia territorial de Brasil para empresas: envías un CEP (código postal brasileño), dirección, coordenada o municipio y recibes indicadores de ingreso, nivel educativo, demografía, seguridad, tejido empresarial, inmuebles de fondos, agro y clima, con el Índice Arvor de 0 a 1000 y la fuente, fecha y método de cada número. API HTTP y servidor MCP remoto, de pago por uso en créditos que no vencen.

- Cobertura: los 5,570 municipios de Brasil, los sectores censales del Censo 2022 y los CEP de ocho dígitos.
- Unidad de análisis: el territorio (sector censal, CEP, barrio o municipio), nunca una persona.
- No es un buró de crédito ni sustituye a Serasa o SPC.
- No crea perfiles políticos, religiosos ni de riesgo de una persona.
- No identifica a residentes, productores rurales ni dueños de empresas unipersonales.

## 1. Direcciones

- Servidor MCP: `https://ai.arvor.co/mcp?lang=es` (POST, JSON-RPC 2.0, Streamable HTTP, protocolo 2025-06-18)
- API HTTP: `https://ai.arvor.co`
- OpenAPI: https://ai.arvor.co/openapi.json?lang=es
- Esta guía en JSON: https://ai.arvor.co/v1/agents/guide?lang=es
- Índice corto: https://ai.arvor.co/llms.txt?lang=es
- Desarrolladores: https://intelligence.arvor.co/es/developers

Configuración de un cliente MCP:

```json
{
  "mcpServers": {
    "arvor-intelligence": {
      "type": "http",
      "url": "https://ai.arvor.co/mcp?lang=es",
      "headers": {
        "Authorization": "Bearer <clave de API>"
      }
    }
  }
}
```

Guarda la clave en una variable de entorno del cliente y haz que el encabezado la lea de ahí. La clave no debe aparecer en la conversación.
Sin el encabezado, el servidor sigue respondiendo `initialize`, `tools/list` y las herramientas libres.

## 2. Flujo recomendado para un agente

1. Llama a `get_started` (sin clave) para leer esta guía en JSON.
2. Si la persona todavía no tiene cuenta o clave, explica qué entrega el servicio, muestra el precio con `get_pricing` y llama a `start_signup`: ella aprueba en el navegador y `check_signup` devuelve la clave.
3. Con la clave configurada, revisa el saldo con `get_credit_balance`.
4. Antes de cada llamada de pago, di el costo. Envía `X-Idempotency-Key` para poder repetir sin volver a cobrar.
5. Lee `creditsCharged` en la respuesta e informa lo que se gastó.
6. Si llega un 402, muestra el saldo y lo que falta y ofrece `create_credit_checkout` con el paquete sugerido.
7. Al presentar datos, sigue la sección 9.

## 3. Sin cuenta o sin clave

Herramientas libres: `get_started`, `get_pricing`, `start_signup`, `check_signup`, `list_playbooks`, `suggest_locations`.

Una herramienta que exige clave, llamada sin clave, responde HTTP 200 con `isError: true` y este cuerpo:

```json
{
  "error": "Esta herramienta necesita una clave de API. ...",
  "code": "API_KEY_MISSING",
  "tool": "enrich_cep",
  "cost": "1 crédito (3 en total cuando requiere geocodificación de Google).",
  "requiredScope": "geo:read",
  "signupUrl": "https://intelligence.arvor.co/es/cadastro?utm_source=agente",
  "apiKeysUrl": "https://intelligence.arvor.co/es/console/api-keys",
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

## 4. Registro y autenticación

### 4.1 Registro iniciado por el agente

El agente abre una solicitud, la persona aprueba en el navegador y el agente recibe la clave. Ninguna contraseña pasa por el agente.

1. Llama a start_signup (o POST /v1/agents/connect). No necesita clave.
2. Muestra a la persona el enlace y el código de ocho letras que vinieron en la respuesta.
3. Ella abre el enlace, inicia sesión o crea la cuenta (la cuenta empieza con 100 créditos de bienvenida), revisa el código y aprueba. Aceptar los términos y aprobar siempre le corresponde a la persona.
4. Al aprobar, elige el límite de créditos de la clave (500 si no lo cambia) y si el agente puede crear enlaces de pago.
5. Llama a check_signup (o POST /v1/agents/connect/token) cada 5 segundos hasta que la respuesta deje de ser pending. El código vale 15 minutos.
6. La clave llega una sola vez. Guárdala en la configuración del cliente MCP o en una variable de entorno y no la repitas en la conversación.
7. La clave vale 90 días y nunca administra otras claves. La persona puede revocarla cuando quiera en la consola.

- Herramientas MCP: `start_signup` y `check_signup`. Rutas HTTP: `POST /v1/agents/connect` y `POST /v1/agents/connect/token`. Todas responden sin clave.
- Pantalla de aprobación: https://intelligence.arvor.co/es/console/conectar. Quien aprueba debe tener la sesión iniciada y poder administrar claves.
- Permisos de la clave: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`. `billing:write` se agrega solo si la persona marca que el agente puede crear enlaces de pago.
- Respuestas de la consulta: `pending` (espera y repite), `approved` (trae `apiKey` una sola vez), `denied`, `expired` y `consumed` (la clave ya fue entregada).
- El nombre que el agente indica en `clientName` se muestra a la persona como texto no verificado.

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect \
  -H "content-type: application/json" \
  -d '{"clientName":"Mi agente"}'
```

```json
{
  "deviceCode": "arvdc_<64 caracteres hexadecimales>",
  "userCode": "BCDF-GHJK",
  "verificationUri": "https://intelligence.arvor.co/es/console/conectar",
  "verificationUriComplete": "https://intelligence.arvor.co/es/console/conectar/BCDF-GHJK",
  "expiresIn": 900,
  "interval": 5
}
```

```bash
curl -sS -X POST https://ai.arvor.co/v1/agents/connect/token \
  -H "content-type: application/json" \
  -d '{"deviceCode":"arvdc_..."}'
```

### 4.2 Registro a través de la consola

1. Pide a la persona que abra https://intelligence.arvor.co/es/cadastro?utm_source=agente e inicie sesión con correo y contraseña o con una cuenta social (Google, LinkedIn, X o Meta).
2. Ella completa los datos de la cuenta y acepta los términos. La aceptación es siempre de la persona, nunca del agente.
3. La cuenta empieza con 100 créditos de bienvenida.
4. En https://intelligence.arvor.co/es/console/api-keys crea una clave de API con los permisos recomendados y, si quiere, un límite de créditos para la clave.
5. Configura la clave en el cliente MCP o en el entorno del agente. Nunca le pidas que pegue la clave en la conversación.

- Encabezado: `Authorization: Bearer <clave de API>` o `x-api-key: <clave de API>`.
- Formato de la clave: arv_live_... (producción) o arv_test_... (prueba).
- La clave puede tener vigencia, lista de IP, límite por minuto y límite de créditos propio.
- El registro pide aceptar los términos y datos fiscales para la factura de servicio (NFS-e). Por eso lo hace la persona, en el navegador.

Permisos de una clave:

- `geo:read`: Geodatos y enriquecimiento. Consultas de CEP, coordenadas y sectores censales, y búsqueda geográfica.
- `score:read`: Índices territoriales. Lectura de índices contextuales, indicadores socioeconómicos y comparativos.
- `runs:write`: Ejecuciones de análisis. Creación y seguimiento de análisis territoriales profundos y preguntas de seguimiento.
- `mcp:invoke`: Herramientas MCP y agente. Invocación de herramientas MCP remotas y consultas del Agente Territorial.
- `quiz:write`: Quiz del comercio con consentimiento. Evaluación y registro de respuestas de quiz aisladas por organización.
- `billing:read`: Lectura financiera. Consulta del saldo de créditos, el extracto de créditos y el estado de las facturas.
- `billing:write`: Operaciones financieras y fiscales. Creación de sesiones de pago y del portal de cobro, actualización del perfil fiscal y reemisión de facturas NFS-e.
- `keys:manage`: Gestión de claves de API. Creación, rotación, revocación y consulta de auditoría de las claves de la organización.

Recomendados para un agente: `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read`, `billing:write`. Prescinde de `keys:manage`: un agente no necesita crear otras claves.

## 5. Créditos, uso y gastos

- La cuenta empieza con 100 créditos. Los créditos comprados no vencen.
- Saldo: `get_credit_balance` en el MCP o `GET /v1/credits/balance` en la API (permiso `billing:read`).
- Extracto, suscripción y facturas: `GET /v1/billing/summary` (permiso `billing:read`).
- Toda respuesta de pago trae el campo `creditsCharged` y los encabezados `X-Arvor-Credits-Charged`, `X-Arvor-Credits-Remaining` y `X-Arvor-Request-Id`.
- Envía X-Idempotency-Key en toda llamada de pago. Repetir la llamada con la misma clave no vuelve a cobrar. La repetición vuelve con `X-Arvor-Idempotent-Replay: true`.
- Un análisis que falla devuelve los créditos por sí solo. Un CEP sin territorio en el análisis de coherencia también.
- El MCP no tiene recargo: cada herramienta cuesta lo mismo que la ruta HTTP que la respalda.
- Para limitar el gasto de un agente, la persona define un límite de créditos en la propia clave.

Sin costo:

- Catálogo de capas, playbooks y precios.
- Autocompletado de municipios y estados.
- Indicadores municipales: Censo 2022, pirámide de edad, PIB, distribución del ingreso y perfil rural.
- Consultas de inmuebles de FII y de empresas que cotizan en bolsa en la CVM (regulador de valores de Brasil).
- Saldo de créditos y lectura de análisis ya realizados.

Tabla de precios por operación:

| Operación | Ruta | Créditos | Observación |
|---|---|---|---|
| Enriquecimiento por CEP | `GET /v1/enrich/cep/:cep` | 1 | CEP en el índice local. Con geocodificación de Google, 3 créditos en total. |
| Resolución geográfica | `POST /v1/search/resolve` | 1 | Búsqueda local. Con geocodificación de Google, 3 créditos en total. |
| Enriquecimiento espacial (lat/lon) | `POST /v1/enrich/geo` | 2 | Consulta por latitud y longitud: el territorio de origen y su vecindad. |
| Más lugares del entorno | `POST /v1/runs/:id/places` | 10 | Una búsqueda extra de lugares en un análisis ya hecho, por grupo o tipo de lugar que superó el límite de la lista. |
| Street recon fotorrealista | `POST /v1/runs (+streetPhoto)` | 3 | Captura visual complementaria de fachada y entorno para dar contexto a un punto. |
| Evaluación del quiz con consentimiento | `POST /v1/quiz/evaluate` | 5 | Enriquecimiento territorial combinado con el motor contextual aislado del comercio. |
| Seguimiento analítico de un análisis | `POST /v1/runs/:id/chat` | 5 | Pregunta interactiva sobre un informe territorial ya consolidado, con citas. |
| Consulta simple por la API | `POST /v1/agent/query` | 10 | Pregunta al analista Arvor IA, con respuestas fundamentadas en múltiples consultas territoriales. |
| Síntesis comparativa multiubicación | `POST /v1/runs (compare)` | 10 | Capa adicional de comparación estadística y ranking entre varios puntos. |
| Análisis territorial estándar | `POST /v1/runs (standard)` | 25 | Recolección territorial completa, establecimientos del entorno e informe ejecutivo estructurado. |
| Análisis territorial profundo | `POST /v1/runs (deep)` | 50 | Diagnóstico extendido con malla ampliada, contexto de mercado y síntesis avanzada. |

Precios por uso:

- Pregunta al agente territorial (`query_territorial_agent`): cerca de 44 créditos. El turno reserva hasta 100, cobra lo que usó y devuelve el resto. Exige un saldo de al menos 30.
- Imagen generada: 30 créditos. Foto de un lugar: 3. Geocodificación de Google de una dirección fuera del índice local: 3 en total.

## 6. Comprar créditos

- `avulso-500`: 500 créditos por R$ 99.00 (compra única), R$ 0.198 por crédito.
- `avulso-2500`: 2,500 créditos por R$ 399.00 (compra única), R$ 0.1596 por crédito.
- `avulso-10k`: 10,000 créditos por R$ 1,490.00 (compra única), R$ 0.149 por crédito.
- `starter-1k`: 1,000 créditos por R$ 149.00 (suscripción mensual), R$ 0.149 por crédito.
- `growth-10k`: 10,000 créditos por R$ 1,390.00 (suscripción mensual), R$ 0.139 por crédito.
- `scale-50k`: 50,000 créditos por R$ 6,450.00 (suscripción mensual), R$ 0.129 por crédito.

1. Con el permiso billing:write, llama a create_credit_checkout con el packId que eligió la persona.
2. Entrega el enlace devuelto para que la persona pague en Stripe. El agente no escribe datos de pago.
3. Después del pago, revisa el saldo con get_credit_balance. Los créditos comprados no vencen.
4. Sin billing:write, envía a la persona a https://intelligence.arvor.co/es/console/billing.

Por la API: `POST /v1/billing/checkout` con el cuerpo `{"packId": "avulso-500"}` devuelve `checkoutUrl`. Stripe confirma el pago y los créditos se acreditan solos.
Tabla pública de precios: https://intelligence.arvor.co/es/precos. Catálogo en JSON, sin clave: `GET /v1/billing/catalog`.

## 7. Errores

| HTTP | Código | Qué hacer |
|---|---|---|
| 401 | API_KEY_MISSING | Llamada sin clave. En la API HTTP viene con `help` (enlaces de registro). En el MCP viene como resultado de la herramienta, con `isError: true`. |
| 401 | API_KEY_INVALID_FORMAT, API_KEY_EXPIRED, API_KEY_REVOKED | La persona crea o rota la clave en la consola. |
| 402 | INSUFFICIENT_CREDITS | Trae `currentBalance`, `requiredCredits` y `shortfall`. Ofrece `create_credit_checkout`. |
| 403 | INSUFFICIENT_SCOPE | La clave no tiene el permiso de la herramienta. Trae `requiredScope`. |
| 403 | API_KEY_CREDIT_LIMIT_EXCEEDED | La clave alcanzó el límite de créditos definido para ella. No se usó el saldo de la cuenta. |
| 403 | IP_NOT_ALLOWED | La dirección de origen está fuera de la lista de IP de la clave. |
| 403 | ONBOARDING_REQUIRED | La persona todavía no completó el registro. |
| 409 | REQUEST_IN_PROGRESS | La misma clave de idempotencia todavía está en ejecución. Espera el `Retry-After` y repite. |
| 429 | RATE_LIMIT_EXCEEDED | Límite por minuto de la clave. Respeta `Retry-After`. |
| 409 | AGENT_CONNECT_ALREADY_DECIDED, AGENT_CONNECT_EXPIRED | La solicitud de conexión ya fue respondida o venció. Inicia otra con `start_signup`. |
| 503 | CONTROL_PLANE_UNAVAILABLE | Indisponibilidad temporal. No se cobró nada. Inténtalo de nuevo en unos instantes. |

En el MCP, los errores de la API llegan como error JSON-RPC con `data.httpStatus` y `data.errorCode`. El 402 trae también `data.currentBalance`, `data.shortfall` y `data.purchase`.

## 8. Herramientas MCP

25 herramientas. Resumen de permiso y costo:

- `search_fii_properties` (permiso `geo:read`): Sin costo.
- `lookup_public_companies` (permiso `geo:read`): Sin costo.
- `enrich_cep` (permiso `geo:read`): 1 crédito (3 en total cuando requiere geocodificación de Google).
- `enrich_coordinates` (permiso `geo:read`): 2 créditos.
- `evaluate_retail_quiz` (permiso `quiz:write`): 5 créditos, devueltos si el CEP no tiene territorio.
- `resolve_search` (permiso `geo:read`): 1 crédito (3 en total cuando requiere geocodificación de Google).
- `run_territorial_analysis` (permiso `runs:write`): 25 créditos (estándar) o 50 (profundo). Comparación: 25 por lugar más 10. Foto de la calle: 3 más. Devueltos si el análisis falla.
- `followup_analysis_run` (permiso `runs:write`): 5 créditos.
- `get_rural_profile` (permiso `geo:read`): Sin costo.
- `get_income_distribution` (permiso `geo:read`): Sin costo.
- `get_municipal_gdp` (permiso `geo:read`): Sin costo.
- `get_municipal_census` (permiso `geo:read`): Sin costo.
- `get_age_pyramid` (permiso `geo:read`): Sin costo.
- `list_territorial_layers` (permiso `geo:read`): Sin costo.
- `get_credit_balance` (permiso `billing:read`): Sin costo.
- `list_analysis_runs` (permiso `runs:write`): Sin costo.
- `get_analysis_run` (permiso `runs:write`): Sin costo.
- `query_territorial_agent` (permiso `mcp:invoke`): Por uso: cerca de 44 créditos por pregunta. Reserva hasta 100 y devuelve lo que no usa. Exige un saldo de al menos 30.
- `suggest_locations` (sin clave): Sin costo.
- `list_playbooks` (sin clave): Sin costo.
- `get_started` (sin clave): Sin costo.
- `get_pricing` (sin clave): Sin costo.
- `start_signup` (sin clave): Sin costo.
- `check_signup` (sin clave): Sin costo.
- `create_credit_checkout` (permiso `billing:write`): Sin costo.

### `search_fii_properties`

Declaraciones de inmuebles y terrenos de FII (fondos inmobiliarios brasileños), por municipio del IBGE, fondo, ticker de B3 o ISIN en term, nombre o radio en metros (latitud y longitud juntas). Los puntos son estimados a partir de la dirección o del emprendimiento. Consulta geocoding, cityBasis y locationReview para conocer la fuente y los límites. Una declaración no equivale a un único edificio. El segmento del fondo no confirma el uso del inmueble. Usa event para filtrar vacancia positiva, aumento desde el trimestre anterior, obra en curso o vacancia e impago simultáneos (vacant_delinquent). previous solo compara declaraciones equivalentes.

- Ruta HTTP equivalente: `POST /v1/cvm/properties`
- Permiso: `geo:read`
- Costo: Sin costo.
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

Consulta empresas que cotizan en bolsa por ticker, nombre, calle o CEP (código postal brasileño) en term, por el CNPJ (identificador de empresa brasileño) de una empresa o participada en cnpj, o por municipio del IBGE. La sede y la correspondencia son direcciones administrativas de la CVM. Una participación no prueba control. Separa las cuentas individuales de las consolidadas. No infieras facturación local, crédito ni tiendas abiertas. Las señales de comunicados exigen leer la fuente.

- Ruta HTTP equivalente: `POST /v1/cvm/companies`
- Permiso: `geo:read`
- Costo: Sin costo.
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

Enriquece un CEP brasileño (código postal) hasta la granularidad de sector censal/zona/local, devolviendo el Índice Arvor, métricas auditables (medidas vs. estimadas), incertidumbre, salvedades y `dataBasis` (ingreso en valores del mes de referencia y nivel educativo de la PNAD, estimados con el Censo 2022 y la PNAD Continua del IBGE). Al citar ingreso, nivel educativo o el índice, informa la referencia y que son estimaciones. Cuando la capa de tejido empresarial está cargada, la respuesta trae también el bloque `businessFabric` (agregados del registro de CNPJ de la Receita Federal, con el mes de referencia): nota de 0 a 1000 y rango, nivel de los datos (el propio CEP, la región del CEP o el municipio), conteos de empresas activas, aperturas y bajas, componentes y tasas de la región del CEP o del municipio, segmentos y actividades destacados con la comparación con Brasil y las señales área emergente, dirección de registro concentrada, potencial empresarial por encima de lo esperado para el ingreso estimado y municipio con registros atraídos por incentivo fiscal (`flags.attractedRegistrations`: muchas empresas registradas allí funcionan en otros lugares, práctica permitida por la ley; los números de empresas no reflejan solo la actividad local y la nota viene nula porque no es comparable). Un valor nulo es un dato no divulgado para preservar el secreto, nunca cero. No trae CNPJ, nombres ni direcciones de empresas. Cuando hay nota de tejido empresarial, entra en el Índice Arvor con un peso del 15% (`score.modelVersion` termina en v1.3) y el campo `scoreWithoutFabric` trae, solo para comparación, el índice del mismo lugar sin el tejido empresarial. Sin esa nota, el Índice Arvor se calcula sin el tejido empresarial (`score.modelVersion` termina en v1.2).

- Ruta HTTP equivalente: `GET /v1/enrich/cep/:cep`
- Permiso: `geo:read`
- Costo: 1 crédito (3 en total cuando requiere geocodificación de Google).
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
      "description": "CEP brasileño (código postal de 8 dígitos, con o sin guion)."
    }
  }
}
```

### `enrich_coordinates`

Resuelve latitud/longitud al sector censal/zona correspondiente y devuelve indicadores socioeconómicos, demográficos, el Índice Arvor auditable y `dataBasis` (referencias y notas de método del ingreso y del nivel educativo). Sin CEP, el bloque `businessFabric` (tejido empresarial, cuando está cargado) viene del municipio.

- Ruta HTTP equivalente: `POST /v1/enrich/geo`
- Permiso: `geo:read`
- Costo: 2 créditos.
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

Análisis de coherencia: compara lo que una persona o empresa declaró (con consentimiento LGPD explícito) con el territorio del CEP y devuelve veredicto, ítems comparados, puntos por verificar y próximo paso. Devuelve los créditos si el CEP no tiene territorio. Para una persona con CPF, la respuesta trae también el bloque pep: la verificación en la lista pública federal de personas expuestas políticamente. El CPF solo coincide por los seis dígitos del medio, así que la confirmación es por nombre: los registros coincidentes vienen con cargo, órgano y período, y el nombre de cada registro solo aparece cuando holderName coincide (status confirmada_por_nome); sin holderName o con un nombre diferente, el nombre viene nulo. Este bloque no cambia el veredicto ni el cobro. Para una empresa con CNPJ, la respuesta trae el bloque registry: la verificación en el registro público de CNPJ de la Receita Federal (con el mes de referencia), con situación registral, apertura, actividades, naturaleza jurídica, tamaño, Simples y MEI y municipio registrados, los puntos por verificar (situación distinta de activa, businessCategory fuera de las actividades registradas, municipio del CEP distinto del registro, CNPJ fuera del registro, MEI con annualRevenueBrl por encima del límite anual del MEI) y el contexto. Para un CNPJ que no está activo, la empresa puede venir solo con la situación registral, la fecha y el motivo (company.detail = situacao), con los demás campos nulos. Un negocio de persona física, como un MEI, viene sin nombre. Sin el registro cargado, el status es cadastro_nao_carregado. Este bloque tampoco cambia el veredicto ni el cobro.

- Ruta HTTP equivalente: `POST /v1/quiz/evaluate`
- Permiso: `quiz:write`
- Costo: 5 créditos, devueltos si el CEP no tiene territorio.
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
      "description": "Referencia del cliente en tu sistema. Obligatoria cuando no se envía taxId. Nunca un CPF o CNPJ: esos van en taxId."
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
      "description": "Datos declarados, todos opcionales: monthlyIncomeBrl, incomeScope, occupation, occupationGroup, sex, ageBand, educationLevel, workCep, businessCategory, averageTicketBrl, annualRevenueBrl, investmentBrl, propertyValueBrl, propertyAreaM2. annualRevenueBrl es la facturación anual de la empresa en reales: con el CNPJ de un MEI, se compara con el límite anual del MEI (R$ 81,000, proporcional en el año de apertura) en el bloque registry; no va al modelo."
    },
    "taxId": {
      "type": "object",
      "description": "CPF (persona) o CNPJ (empresa) del cliente, enviado con su consentimiento. Acepta un número con o sin formato; el CNPJ puede contener letras. La respuesta trae solo el número enmascarado y una huella digital de tu organización.",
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
      "description": "Nombre completo del titular (nombre y apellido), opcional y solo con CPF en taxId. Se usa únicamente para compararlo con los nombres de la lista pública de personas expuestas políticamente y confirmar una coincidencia de dígitos; no va al modelo y no se guarda. Sin números."
    }
  }
}
```

### `resolve_search`

Detecta automáticamente y resuelve un CEP, dirección brasileña, municipio, estado o par de coordenadas (lat, lon), devolviendo el candidato principal, alternativas y una vista previa territorial (1 crédito).

- Ruta HTTP equivalente: `POST /v1/search/resolve`
- Permiso: `geo:read`
- Costo: 1 crédito (3 en total cuando requiere geocodificación de Google).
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
      "description": "CEP, dirección, municipio (p. ej.: 'Curitiba', 'Campinas SP'), estado o 'lat, lon'."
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

Ejecuta un análisis territorial completo (Geo + Places + informe JSON estructurado) en uno de los 9 playbooks B2B (comercio minorista, inmobiliario, KYC, seguridad, seguros, logística, crédito contextual, perfil de cliente o comparativo de 2 a 5 lugares). Reembolsa créditos automáticamente en caso de falla. Cada lugar trae el bloque `businessFabric` (tejido empresarial del registro de CNPJ) cuando la capa está cargada.

- Ruta HTTP equivalente: `POST /v1/runs`
- Permiso: `runs:write`
- Costo: 25 créditos (estándar) o 50 (profundo). Comparación: 25 por lugar más 10. Foto de la calle: 3 más. Devueltos si el análisis falla.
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
      "description": "Territorio principal (CEP, dirección, municipio, estado o coordenadas)."
    },
    "additionalQueries": {
      "type": "array",
      "maxItems": 4,
      "items": {
        "type": "string"
      },
      "description": "Hasta 4 territorios adicionales para comparación lado a lado."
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
      "description": "Contexto opcional de negocio, inmueble o cliente final (los atributos de cliente final exigen consent.granted = true bajo la LGPD)."
    }
  }
}
```

### `followup_analysis_run`

Envía una pregunta de seguimiento contextual sobre una ejecución de análisis territorial existente (5 créditos).

- Ruta HTTP equivalente: `POST /v1/runs/:id/chat`
- Permiso: `runs:write`
- Costo: 5 créditos.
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
      "description": "Identificador runId devuelto por run_territorial_analysis."
    },
    "question": {
      "type": "string",
      "description": "Pregunta analítica de seguimiento sobre la ejecución."
    }
  }
}
```

### `get_rural_profile`

Devuelve el perfil territorial rural, climático y de logística de un municipio brasileño (código IBGE de 7 dígitos, gratuito en la Beta): clima mensual de los últimos 12 meses + la normal 1991-2020 y anomalías (NASA POWER, grilla de ~50 km), producción agrícola en toneladas con tendencia de 5 años (IBGE SIDRA PAM 5457), ganadería y silvicultura/extracción vegetal (PPM 3939 y PEVS 289), VAB agropecuario y participación en el PIB (PIB 5938) y ecosistema de CNPJ de agro y logística (Receita Federal, con secreto k_cell = 5: los conteos de 1 a 4 se suprimen como null, nunca 0). No evalúa propiedades individuales ni identifica productores.

- Ruta HTTP equivalente: `GET /v1/rural/municipio/:municipioIbgeId`
- Permiso: `geo:read`
- Costo: Sin costo.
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
      "description": "Código IBGE de 7 dígitos del municipio (p. ej.: '5107925' para Sorriso/MT)."
    }
  }
}
```

### `get_income_distribution`

Ingreso mensual por municipio del IBGE. Media, primer cuartil, mediana, tercer cuartil y máximo muestral. Distingue la estimación municipal, la PNAD por dominio muestral y el Censo municipal por persona. Sin inferencias individuales. Consulta gratuita con geo:read. Conserva fuentes, métodos, bases y salvedades.

- Ruta HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/income-distribution`
- Permiso: `geo:read`
- Costo: Sin costo.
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

PIB total municipal del IBGE en reales de 2023, población, PIB per cápita calculado por Arvor y equivalentes ajustados por el IPCA. Incluye la región inmediata y la microrregión histórica. Informa el código municipal del IBGE. Los precios actualizados no miden la producción de otro año. Sin PIB de barrio ni de radio. Consulta gratuita con geo:read. Conserva fuentes, métodos, bases y salvedades.

- Ruta HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/gdp`
- Permiso: `geo:read`
- Costo: Sin costo.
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

Censo 2022 por municipio del IBGE. Religión (10 años o más) e internet en el hogar son estimaciones de la muestra. Color o raza, número de etnias y lenguas indígenas provienen del universo. Uso descriptivo municipal, sin perfil individual, segmentación ni score. Consulta gratuita con geo:read. Conserva fuentes, métodos, bases y salvedades.

- Ruta HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/census`
- Permiso: `geo:read`
- Costo: Sin costo.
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

Devuelve la pirámide etaria municipal por sexo en 19 tramos de 5 años (0-4 hasta 90+), edad mediana, razón de dependencia, participación de 60+ y notas metodológicas (gratuito).

- Ruta HTTP equivalente: `GET /v1/municipalities/:municipioIbgeId/age-pyramid`
- Permiso: `geo:read`
- Costo: Sin costo.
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
      "description": "Código IBGE de 7 dígitos del municipio (p. ej.: '3550308' para São Paulo/SP)."
    }
  }
}
```

### `list_territorial_layers`

Lista el catálogo versionado de capas territoriales disponibles en la plataforma (urbano, demografía, ingreso, educación, seguridad, tejido empresarial, inmuebles y rural/clima/logística) con granularidad, método, fuente y licenciamiento (gratuito).

- Ruta HTTP equivalente: `GET /v1/layers`
- Permiso: `geo:read`
- Costo: Sin costo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_credit_balance`

Consulta el saldo actual de créditos acumulativos (sin vencimiento) de la organización autenticada (gratuito).

- Ruta HTTP equivalente: `GET /v1/credits/balance`
- Permiso: `billing:read`
- Costo: Sin costo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `list_analysis_runs`

Lista las ejecuciones recientes de análisis territorial de la organización (gratuito).

- Ruta HTTP equivalente: `GET /v1/runs`
- Permiso: `runs:write`
- Costo: Sin costo.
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

Recupera un informe territorial ya ejecutado y su historial de preguntas de seguimiento (gratuito).

- Ruta HTTP equivalente: `GET /v1/runs/:id`
- Permiso: `runs:write`
- Costo: Sin costo.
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
      "description": "Identificador runId devuelto por run_territorial_analysis."
    }
  }
}
```

### `query_territorial_agent`

Consulta a los 10 especialistas territoriales de Arvor (v2.0, CNEFE, Censo 2022, Agro/Clima y eventos territoriales) devolviendo un Canvas estructurado con tablas, indicadores, acciones de mapa y procedencia (cobro real por uso).

- Ruta HTTP equivalente: `POST /v1/agent/harness`
- Permiso: `mcp:invoke`
- Costo: Por uso: cerca de 44 créditos por pregunta. Reserva hasta 100 y devuelve lo que no usa. Exige un saldo de al menos 30.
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

Autocompletado gratuito de municipios y estados brasileños (sin clave).

- Ruta HTTP equivalente: `GET /v1/search/suggest`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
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

Lista el catálogo público de playbooks territoriales y sus costos en créditos (gratuito, sin clave).

- Ruta HTTP equivalente: `GET /v1/playbooks`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "properties": {}
}
```

### `get_started`

Empieza aquí. Sin clave y sin costo: explica qué entrega Arvor Intelligence, cómo se registra la persona (la cuenta empieza con 100 créditos), cómo autenticarse, qué herramientas funcionan sin clave, cuánto cuesta cada operación y cómo comprar créditos.

- Ruta HTTP equivalente: `GET /v1/agents/guide`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `get_pricing`

Sin clave y sin costo: tabla de precios en créditos por operación y por herramienta, paquetes de créditos en reales (R$) con el precio por crédito y el permiso que exige cada herramienta. Úsala antes de una llamada de pago para decirle a la persona cuánto costará.

- Ruta HTTP equivalente: `GET /v1/billing/catalog`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
- Entrada (JSON Schema):

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {}
}
```

### `start_signup`

Sin clave y sin costo: inicia el registro o la conexión de una persona desde el agente. Devuelve un enlace y un código de ocho letras para mostrar a la persona y un deviceCode para guardar en esta sesión. Ella abre el enlace, inicia sesión o crea la cuenta (100 créditos de bienvenida), revisa el código y aprueba, eligiendo el límite de créditos de la clave. Después llama a check_signup para recibir la clave de API. Aceptar los términos y aprobar siempre le corresponde a la persona: nunca apruebes por ella. El código vale 15 minutos.

- Ruta HTTP equivalente: `POST /v1/agents/connect`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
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
      "description": "Nombre del agente o de la aplicación, mostrado a la persona en la pantalla de aprobación (letras, números, espacios, puntos, guiones y guiones bajos). Ejemplo: Claude Code."
    }
  }
}
```

### `check_signup`

Sin clave y sin costo: consulta la solicitud abierta con start_signup. Mientras la persona no responde, devuelve status pending; llama de nuevo cada 5 segundos. Cuando ella aprueba, devuelve la clave de API una sola vez, con los permisos, el límite de créditos y la vigencia (90 días). Guarda la clave en la configuración del cliente MCP o en una variable de entorno y no la repitas en la conversación.

- Ruta HTTP equivalente: `POST /v1/agents/connect/token`
- Permiso: ninguno (responde sin clave)
- Costo: Sin costo.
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
      "description": "El deviceCode devuelto por start_signup."
    }
  }
}
```

### `create_credit_checkout`

Crea el enlace de pago (Stripe Checkout) de un paquete de créditos para que la persona pague. Exige el permiso billing:write y no descuenta créditos. El agente nunca ingresa datos de pago: entrega el enlace a la persona y revisa el saldo con get_credit_balance después. Los créditos comprados no vencen. Consulta los paquetes en get_pricing.

- Ruta HTTP equivalente: `POST /v1/billing/checkout`
- Permiso: `billing:write`
- Costo: Sin costo.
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
      "description": "Identificador del paquete, tal como lo devuelve get_pricing."
    }
  }
}
```

## 9. Cómo leer y presentar los datos

- El territorio no es un individuo: nunca atribuyas a una persona el indicador del sector, del CEP o del municipio.
- Repite el campo method de cada número: measured es medido, estimated es estimado.
- Un valor null es un dato ausente o protegido por confidencialidad. Nunca lo trates como cero.
- Cita la fuente, la fecha de referencia y las salvedades (caveats) que vienen en la respuesta.
- El Índice Arvor es contexto territorial. No decide el crédito por sí solo.
- Los indicadores municipales valen para el municipio. No los presentes como dato de un barrio, una dirección o un radio.
- Datos de consentimiento: `evaluate_retail_quiz` solo acepta datos que la persona declaró con consentimiento registrado.

## 10. Ejemplos HTTP

```bash
curl -sS https://ai.arvor.co/v1/enrich/cep/01310100 \
  -H "Authorization: Bearer $ARVOR_API_KEY" \
  -H "X-Idempotency-Key: pedido-001"
```

```bash
curl -sS -X POST "https://ai.arvor.co/mcp?lang=es" \
  -H "content-type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_started","arguments":{}}}'
```

## 11. Términos

- Términos de uso: https://intelligence.arvor.co/es/termos
- Privacidad: https://intelligence.arvor.co/es/privacidade
