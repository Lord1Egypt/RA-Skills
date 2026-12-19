# Cuenta, clave y créditos de Arvor Intelligence (Español)

Compañero en español de `SKILL.md`, que sigue siendo la fuente en portugués de la skill. Los nombres de herramientas, de campos y los códigos de estado nunca se traducen. Pasa `lang=es` en la URL del endpoint MCP (o envía `x-arvor-locale: es`) para recibir las respuestas de estas herramientas en español.

El agente orienta y prepara. La persona acepta los términos, aprueba la conexión y paga. El agente nunca escribe contraseñas ni datos de pago y nunca pide que la persona pegue la clave en la conversación.

## La persona todavía no tiene cuenta ni clave: registro a través del agente

Es el camino más corto. El agente pide, la persona aprueba en el navegador y el agente recibe la clave.

1. Explica en una frase qué entrega el servicio y muestra el precio con `get_pricing` (sin clave).
2. Llama a `start_signup` (sin clave), con `clientName` igual al nombre de tu aplicación. La respuesta trae `verificationUriComplete`, `userCode` y `deviceCode`.
3. Muestra a la persona el enlace y el código de ocho letras. Ella abre el enlace, inicia sesión o crea la cuenta (100 créditos de bienvenida, que no vencen), revisa el código y aprueba. No abras el enlace ni apruebes por ella.
4. Al aprobar, elige el límite de créditos de la clave (500 si no lo cambia) y si el agente puede crear enlaces de pago.
5. Llama a `check_signup` con el `deviceCode` cada 5 segundos mientras devuelva `pending`. El código vale 15 minutos.
6. Con `approved`, la respuesta trae `apiKey` una sola vez. Guárdala en la configuración del cliente MCP o en una variable de entorno, como encabezado `Authorization: Bearer <clave de API>`. No la repitas en la conversación.
7. Confirma con `get_credit_balance`.

La clave vale 90 días, tiene los permisos `geo:read`, `score:read`, `runs:write`, `mcp:invoke` y `billing:read`, y nunca administra otras claves. `billing:write` se agrega solo si la persona lo marca. Con `denied`, detente: solo inicia otra solicitud si ella lo pide. Con `expired`, empieza de nuevo.

## Registro a través de la consola

Úsalo cuando el cliente no puede guardar la clave por sí solo o cuando la persona lo prefiera.

1. Envía el enlace de registro: `https://intelligence.arvor.co/es/cadastro?utm_source=agente`. Ella inicia sesión con correo y contraseña o con Google, LinkedIn, X o Meta, completa los datos de la cuenta y acepta los términos.
2. La cuenta empieza con 100 créditos de bienvenida, que no vencen.
3. En `https://intelligence.arvor.co/es/console/api-keys` crea una clave con los permisos `geo:read`, `score:read`, `runs:write`, `mcp:invoke`, `billing:read` y `billing:write`. Sugiere un límite de créditos para la clave: es el tope de gasto del agente.
4. Configura la clave en el cliente MCP, como encabezado `Authorization: Bearer <clave de API>`, leída de una variable de entorno.
5. Confirma con `get_credit_balance`.

## Antes de gastar

- `get_pricing` lista el costo y el permiso de cada herramienta y los paquetes.
- `get_credit_balance` devuelve el saldo. Compáralo con el costo del trabajo completo, no solo de la próxima llamada.
- Di el total previsto y espera la aceptación de la persona.

## Se acabaron los créditos (error 402, `INSUFFICIENT_CREDITS`)

1. El error trae `currentBalance`, `requiredCredits`, `shortfall` y `purchase.suggestedPackId`. Muestra esos números.
2. Presenta los paquetes de `purchase.packs` con el precio en reales (R$) y deja que la persona elija.
3. Llama a `create_credit_checkout` con el `packId` elegido. Exige el permiso `billing:write`.
4. Entrega `checkoutUrl` para que la persona pague en Stripe.
5. Después del pago, revisa con `get_credit_balance` y repite la llamada con la misma clave de idempotencia.

Sin `billing:write`, envía a la persona a `https://intelligence.arvor.co/es/console/billing`.

## Otros errores de acceso

| Código | Qué pasó | Qué hacer |
|---|---|---|
| `API_KEY_MISSING` | La llamada fue sin clave | Iniciar el registro con `start_signup` o configurar la clave en el cliente |
| `API_KEY_INVALID_FORMAT`, `API_KEY_EXPIRED`, `API_KEY_REVOKED` | La clave ya no vale | La persona crea o rota la clave en la consola |
| `INSUFFICIENT_SCOPE` | Falta el permiso de `requiredScope` | La persona crea una clave con ese permiso |
| `API_KEY_CREDIT_LIMIT_EXCEEDED` | La clave alcanzó su propio límite de créditos | La persona aumenta el límite de la clave. No se usó el saldo de la cuenta |
| `ONBOARDING_REQUIRED` | El registro no se completó | La persona termina el registro en el sitio |
| `RATE_LIMIT_EXCEEDED` | Límite por minuto | Esperar el tiempo de `Retry-After` |

## Qué no hacer

- No aceptar términos ni declarar consentimiento en nombre de la persona.
- No elegir el paquete por tu cuenta ni abrir un checkout sin que ella lo pida.
- No aprobar la solicitud de conexión en lugar de la persona.
- No repetir la clave de API en la conversación ni guardarla en un archivo versionado.
