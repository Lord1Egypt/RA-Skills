# Arvor Intelligence — Skill para agentes de IA (Español)

Compañero en español de `SKILL.md`, que sigue siendo la fuente en portugués de la skill (el formato de skill tiene un `SKILL.md` por carpeta). Los nombres de herramientas, de campos y los códigos de estado nunca se traducen. Pasa `lang=es` en la URL del endpoint MCP (o envía el encabezado `x-arvor-locale: es`) para recibir las descripciones de las herramientas y los mensajes en español.

Datos territoriales de Brasil para decisiones de negocio. La unidad es siempre el territorio (sector censal, CEP, barrio o municipio), nunca una persona.

## Conexión

- Servidor MCP: `https://ai.arvor.co/mcp?lang=es` (HTTP, JSON-RPC).
- API HTTP: `https://ai.arvor.co` (rutas en `/openapi.json?lang=es`).
- Autenticación: encabezado `Authorization: Bearer <clave de API>` o `x-api-key`.

## Primer paso

1. Llama a `get_started`. Funciona sin clave y devuelve la guía en JSON: registro, precios, paquetes y reglas.
2. Sin clave también funcionan `get_pricing`, `start_signup`, `check_signup`, `list_playbooks` y `suggest_locations`.
3. Si una herramienta responde `code: "API_KEY_MISSING"`, la persona todavía no configuró la clave. Llama a `start_signup` y sigue la skill `arvor-intelligence-conta`: ella aprueba en el navegador y `check_signup` devuelve la clave. La cuenta empieza con 100 créditos.

## Qué herramienta usar

| Necesidad | Herramienta | Costo |
|---|---|---|
| Encontrar el código IBGE de una ciudad | `suggest_locations` | sin costo, sin clave |
| Indicadores e Índice Arvor de un CEP | `enrich_cep` | 1 crédito |
| Lo mismo a partir de latitud y longitud | `enrich_coordinates` | 2 créditos |
| Texto libre (dirección, ciudad, CEP) a territorio | `resolve_search` | 1 crédito |
| Informe completo de un punto o comparación de 2 a 5 lugares | `run_territorial_analysis` | 25 (estándar) o 50 (profundo) |
| Pregunta sobre un informe ya realizado | `followup_analysis_run` | 5 créditos |
| Pregunta abierta a los especialistas territoriales | `query_territorial_agent` | por uso, cerca de 44 créditos |
| Coherencia entre lo que declaró un cliente y el territorio | `evaluate_retail_quiz` | 5 créditos, exige consentimiento |
| Censo 2022, pirámide de edad, PIB, ingreso, perfil rural del municipio | `get_municipal_census`, `get_age_pyramid`, `get_municipal_gdp`, `get_income_distribution`, `get_rural_profile` | sin costo |
| Inmuebles de FII y empresas que cotizan en bolsa | `search_fii_properties`, `lookup_public_companies` | sin costo |
| Catálogo de capas y de playbooks | `list_territorial_layers`, `list_playbooks` | sin costo |
| Informes anteriores | `list_analysis_runs`, `get_analysis_run` | sin costo |
| Saldo y compra de créditos | `get_credit_balance`, `create_credit_checkout` | sin costo |

Empieza por lo que no cuesta: los indicadores municipales responden buena parte de las preguntas sobre una ciudad. Usa las herramientas de pago cuando la pregunta sea sobre un CEP, una dirección o un radio.

Entrada, permiso y costo de cada herramienta: `references/guia-completo.es.md`.

## Gasto

- Di el costo antes de una llamada de pago y pide confirmación para informes y para el agente territorial.
- Revisa el saldo con `get_credit_balance` antes de una secuencia de llamadas.
- Envía `X-Idempotency-Key` (o el argumento `idempotencyKey`) en llamadas de pago. Repetir con la misma clave no vuelve a cobrar.
- Lee `creditsCharged` en la respuesta e informa lo que se gastó.
- Error 402: muestra el saldo y lo que falta (`currentBalance`, `shortfall`) y ofrece `create_credit_checkout` con el paquete sugerido.

## Cómo presentar los datos

- El territorio no es un individuo. Nunca atribuyas a una persona el indicador del sector, del CEP o del municipio.
- Repite el `method` de cada número: `measured` es medido, `estimated` es estimado. El ingreso y el nivel educativo por CEP son estimaciones.
- `null` es un dato ausente o protegido por confidencialidad. Nunca lo trates como cero.
- Cita la fuente, la fecha de referencia y las salvedades (`caveats`) que vienen en la respuesta.
- Un indicador municipal vale para el municipio. No lo presentes como dato de un barrio o de un radio.
- El Índice Arvor es contexto territorial. No sustituye a un buró de crédito y no decide el crédito por sí solo.
- Los grupos de religión, color o raza y etnia sirven para describir el territorio. No derives de ellos un perfil individual, riesgo ni segmentación.
- En inmuebles de FII, cuenta declaraciones de fondos. No extrapoles la vacancia al mercado.
