<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | Español | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

Una skill de agente para revisar el código de una iteración y refactorizarlo paso a paso.

Por defecto, revisa los módulos modificados en la iteración actual junto con el código que los llama directamente y sus interfaces compartidas (o todo el repositorio si lo pides). Antes de tocar ningún archivo, entrega un informe priorizado con rutas y evidencia concretas; cuando eliges qué corregir, aplica los cambios paso a paso y revierte solo el paso que falle si algo rompe las comprobaciones.

## Flujo de trabajo

1. **Fase 1: Alcance y revisión de solo lectura**: Lee las reglas y la documentación del proyecto, define el alcance de la iteración y omite compilados, cachés y código de terceros. Sin editar ningún archivo, revisa seis áreas: desajustes con reglas, comentarios o documentación; problemas estructurales como archivos sobredimensionados con varias responsabilidades o importaciones circulares; lógica duplicada y módulos extraíbles; código muerto y restos de la iteración; riesgos de concurrencia, integridad de datos y seguridad; y falta de pruebas en rutas críticas.
2. **Fase 2: Informe priorizado y confirmación**: Agrupa los hallazgos en P0, P1 y P2 con numeración global, detallando ubicación, causa, solución propuesta y riesgo, y separa en una sección sin numerar lo que requiere revisión manual. Se detiene hasta que indiques qué números corregir (o termina directamente si no hay nada que arreglar).
3. **Fase 3: Refactorización por pasos y comprobación**: Tras tu confirmación, registra el estado previo de las comprobaciones y aplica los cambios aprobados en orden (pruebas, luego correcciones P0, luego división y desacoplamiento, y por último limpieza y documentación), cargando bajo demanda [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) y [`references/stop-loss.md`](../references/stop-loss.md). Si un paso introduce fallos nuevos, revierte solo ese paso. Al terminar, verifica que cada problema corregido haya quedado resuelto sin introducir otros similares y vuelve a ejecutar lint, pruebas y compilación.

Consulta [SKILL.md](../SKILL.md) para ver las instrucciones completas del agente.

## Inicio rápido

Instálala en un proyecto o añade `-g` para instalarla de forma global usando [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill):

```sh
# Alcance de proyecto
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# Alcance global
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

Tras la instalación, prueba cualquiera de estos prompts en una nueva sesión:

> Revisa los cambios de esta iteración para ver si hay incumplimientos de reglas, acoplamiento excesivo o código duplicado. Solo genera el informe, todavía no edites archivos.

> Usa iteration-review para revisar todo el repositorio y listar los problemas en P0/P1/P2.

Después de leer el informe, indícale qué números corregir:

> Corrige 1-3 y 5.

### Instalación manual

Copia el directorio completo `iteration-review` (`SKILL.md`, `references/` y `LICENSE`) en un directorio de skills de proyecto o global admitido por tu cliente. Esta skill sigue la [especificación de Agent Skills](https://agentskills.io/specification).

| Cliente | Directorio de skills del proyecto |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot en VS Code | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | `skills/iteration-review/` en el espacio de trabajo del agente |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

Para otros clientes y directorios globales, consulta la documentación oficial: [Referencia de directorios de clientes](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Ubicaciones de skills en VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## Licencia

[MIT](../LICENSE)
