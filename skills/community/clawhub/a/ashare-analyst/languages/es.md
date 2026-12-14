# Asistente de análisis de acciones A de China

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

Analiza las acciones A de China continental con EchoPai. Si preguntas en español, recibirás la respuesta en español salvo que pidas otro idioma.

## Instalación

Ejecuta el comando en tu proyecto. Autoriza por separado el acceso a las cotizaciones en tiempo real. El glosario funciona sin conexión.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## Seis consultas prácticas

### Antes de la apertura

`$ashare-analyst ¿Qué comunicados desde el último cierre cambiaron las expectativas? Cita los originales y la hora de Pekín.`

### Selección con IA

`$ashare-analyst Repite el filtro básico de retrocesos en tendencia del 11 de diciembre de 2026. Separa coincidencias, exclusiones y datos insuficientes.`

### Seguimiento intradía

`$ashare-analyst Compara el importe negociado de mi lista con el sector e indica la hora y el estado de la sesión.`

### Liderazgo sectorial

`$ashare-analyst ¿Se movió primero el valor con más cierres consecutivos en el límite superior o el de mayor importe negociado? Incluye evidencia en contra.`

### Sentimiento del mercado

`$ashare-analyst ¿Se debilita el mercado? Examina la variación de los valores que ayer cerraron en el límite superior, su número y la amplitud del mercado.`

### Revisión del cierre

`$ashare-analyst Usa la muestra incluida para calcular qué porcentaje repitió el cierre en el límite superior al segundo día. Explica el denominador.`

## Glosario

| 中文 | Español |
|---|---|
| 涨停 | Límite superior diario |
| 连板 | Cierres consecutivos en el límite superior |
| 一进二 | Paso del primer cierre al segundo |
| 炸板 | Caída desde el límite superior |
| 龙头 | Líder sectorial |
| 市场广度 | Amplitud del mercado |

## Ejemplo histórico

El 11 de diciembre de 2026, 11 de los 48 valores que habían iniciado la racha la sesión anterior repitieron el cierre en el límite superior (22,92 %). Los 42 que iniciaron la suya ese día forman otro grupo.

## Fuentes y límites

Las consultas son puntuales. No hay órdenes ni alertas continuas. La tasa histórica no mide la rentabilidad. Puedes pedir que se traduzcan las fuentes chinas conservando los identificadores.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
