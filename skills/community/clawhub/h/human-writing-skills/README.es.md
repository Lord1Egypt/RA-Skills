<div align="center">

<img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/logo.png" width="300" alt="Human Writing: escritura con pluma y código de terminal sobre fondo blanco cálido">

# Advanced Human Writing & AI Humanizer

*Escritura con IA más natural: edición multilingüe, diagnóstico de anclaje narrativo, colaboración por bloques y revisión de coherencia con Skills, CLI/MCP sin dependencias y el panel **Human Writing Studio**.*

[![Test](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml)
[![Test DSH Plugin](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](pyproject.toml)

[中文说明](README.zh-CN.md) · [English](README.md) · **Español** · [Português (Brasil)](README.pt-BR.md) · [Français](README.fr.md)

</div>

---

**Búsquedas:** humanizar texto IA, quitar tono de IA, eliminar estilo robótico, revisión de novela, coherencia narrativa, auditoría de capítulos, consistencia de personajes, revisión de diálogos, estilo natural en español, traducción natural, evitar calcos de traducción, redacción de noticias, revisión de artículos académicos.

Este repositorio combina 3 Agent Skills modulares con una caja de herramientas Python sin dependencias y **Human Writing Studio** (**Glacial Ink & Frosted Mineral Glass**). No promete identificar autoría ni eludir detectores: ayuda a editar textos para que sean específicos, verificables, coherentes y apropiados para su género.

## Human Writing Studio · Vista previa de interfaz Frosted Glass

Diseñado con el sistema visual **Glacial Ink & Frosted Mineral Glass** (modos automáticos Light Frost y Dark Obsidian, selector en **8 idiomas (`ES / EN / 中文 / FR / PT / JA / KO / TR`)**, **8 tarjetas interactivas por género** con Ficción literaria destacada, ejemplos nativos y pegado libre de texto, y paquete único compatible con CSP sin enlaces externos):

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/es/studio-lint-anchors-light.png" width="920" alt="Human Writing Studio Light Frost Glass: Lint y Mapa de Anclaje por Párrafo">
</p>

<table>
  <tr>
    <td width="64%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/es/studio-board-dark.png" alt="DSH Web Dark Obsidian Glass: Tablero de colaboración por bloques"><br>
      <sub><b>DSH 0.3 Web Dark Obsidian</b>: progreso del grafo DAG, temporizadores de reserva y compuertas de aprobación</sub>
    </td>
    <td width="36%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/es/studio-antigravity-pane.png" alt="Antigravity MCP App: Panel lateral estrecho con vidrio esmerilado"><br>
      <sub><b>Antigravity MCP App</b>: barra lateral adaptativa con tarjetas esmeriladas y resaltado en línea</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/es/studio-ledger-ab.png" width="920" alt="Visor del libro de continuidad y evaluación a ciegas A/B">
</p>

## Diagnóstico de anclaje narrativo y anti-montaje

Una edición agresiva contra el tono de IA puede recortar sujetos gramaticales y convertir el arranque de una novela en fichas sueltas sin conexión causal. Tanto [opening-anchoring.md](skills/fiction-craft/references/opening-anchoring.md), el linter como la herramienta MCP `check_narrative_anchors` detectan ahora:

- `ANCHOR001` (lugar sin dueño ni sujeto): marca párrafos que abren directamente con un lugar (`La oficina estaba en…`) tras haber enfocado a otro personaje sin aclarar a quién pertenece ese espacio.
- `ANCHOR002` (ficha de personaje al inicio): marca aperturas que apilan más de 4 rasgos biográficos/físicos mientras retrasan la relación real del personaje con el narrador.
- `ANCHOR003` (salto abrupto a un evento): marca saltos del tipo «aquel día de la cena de empresa…» sin situar cuándo ocurrió ni por qué están presentes los acompañantes clave.
- `FLOW001` (apertura tipo montaje desconectado): advierte cuando los primeros párrafos acumulan varios saltos sin anclar y pierden la línea causal de la escena.

## Cómo elegir: Skills vs Plugin vs CLI

> [!IMPORTANT]
> **Reglas de instalación para Agentes de IA**:
> - Cuando el usuario pida **instalar Skills**: ejecute **únicamente** `npx skills add whh110112/human-writing-skills` (o copie `skills/{human-writing,fiction-craft,longform-studio}` al directorio de skills). **No** clone todo el repositorio como una meta-skill, no instale paquetes Python, no ejecute `dsh plugin add` ni inicie servidores MCP. No existe un `SKILL.md` raíz, por lo que `skills add` descubre exactamente 3 skills limpias.
> - Cuando el usuario pida **instalar un Plugin**: los plugins son **100 % autónomos** y **no** requieren instalar las Skills por separado (Antigravity y DSH incluyen las 3 skills/reglas de forma nativa, y los clientes MCP genéricos usan la herramienta integrada `get_writing_guide`).

| Modalidad | Ideal para | Dependencias | Qué incluye |
| :--- | :--- | :--- | :--- |
| **A. Solo Skills (recomendado para la mayoría)** | Escritura natural, limpieza de tono IA, narrativa | **Cero (no requiere Python)** | 3 skills estándar en `skills/` (`human-writing`, `fiction-craft`, `longform-studio`) con `references/` progresivas |
| **B. Plugin nativo / MCP** | Lint determinista, verificación de fidelidad, colas largas y **Studio UI** | Python 3.10+ (sin deps externas) | Reglas completas (`ctx.skills` o `get_writing_guide` de respaldo) + MCP `--profile agent` + interfaz del host |
| **C. CLI de Python** | CI / pre-commit / lotes por script | Python 3.10+ | Comandos `human-writing-skills` y servidor `human-writing-mcp` |

### Matriz de hosts de plugins y soporte UI

| Cliente host | Punto de instalación | ¿Funciona sin Skills aparte? | Soporte de UI en ejecución |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python scripts/install_antigravity_plugin.py` ([guía](plugins/antigravity/README.md)) | **Sí** (empaqueta `skills/`, `rules/` y MCP) | **Panel lateral nativo**: renderiza **Human Writing Studio** vía MCP App (`ui://human-writing/studio.html`) |
| **DeepSeek Harness (DSH 0.3+)** | `dsh plugin --profile web add ...` ([guía](plugins/deepseek-harness/README.md)) | **Sí** (registra `ctx.skills` + `get_writing_guide` para DSH 0.2.x) | **Ruta Web DSH**: sirve el panel en `/plugins/human-writing` con `ctx.webServer` (CLI/Desktop admite `--http --open`) |
| **OpenCode** | [`plugins/opencode/opencode.json`](plugins/opencode/README.md) | **Sí** (`get_writing_guide` + `--profile agent`) | **Sin iframe en TUI**: llama herramientas MCP directo; ejecute `--http --open` para abrir Studio en el navegador |
| **Claude Code** | [`plugins/claude-code`](plugins/claude-code/README.md) | **Sí** (skills del plugin + `get_writing_guide`) | **Sin iframe en CLI**: ejecute `--http --open` para abrir `http://127.0.0.1:8765/studio` en el navegador |

### A. Instalar solo como Skills (cero dependencias)

```powershell
npx skills add whh110112/human-writing-skills
```

Descubre exactamente las 3 skills (`human-writing`, `fiction-craft`, `longform-studio`). También puede copiar esas 3 carpetas en `~/.gemini/config/skills/` (Antigravity), `.agents/skills/` o `.claude/skills/`.

### B. Instalar como Plugin nativo (autónomo)

- **Antigravity Plugin (`Human Writing Studio` MCP App)**:
  ```powershell
  python scripts/install_antigravity_plugin.py
  ```
- **DeepSeek Harness Plugin (DSH `0.4.0-rc.1` / Cordis `4.3.0`)**:
  ```powershell
  dsh plugin --profile web add https://github.com/whh110112/human-writing-skills/releases/download/dsh-v0.6.2/dsh-advanced-human-writing.tgz
  ```
  En escritorio cambie `web` por `desktop`.
- **OpenCode / Claude Code / MCP genérico**:
  Use [`plugins/opencode`](plugins/opencode/README.md) o [`plugins/claude-code`](plugins/claude-code/README.md), o lance el servidor MCP y la interfaz **Frosted Glass Studio** en su navegador con un solo comando:
  ```powershell
  uvx --from human-writing-skills human-writing-mcp --http --open --root .
  ```

### C. Instalar como CLI de Python

```powershell
uv tool install human-writing-skills   # o pip install -e .
```

## Qué resuelve

- Narrativa y novelas: personajes, relaciones, espacio, objetos, vestuario, cronología, anclaje de escenas (`ANCHOR001`–`ANCHOR003`, `FLOW001`), deudas de diálogo, voz y desarrollo entre capítulos.
- Noticias, informes, documentos formales y artículos académicos: atribución, alcance de las afirmaciones, terminología, cifras, citas y fuentes protegidas.
- Texto multilingüe: español, portugués, francés, inglés, chino, japonés, árabe, latín y otros idiomas admitidos por el modelo elegido.
- Traducción y localización: evita el orden literal, conectores heredados, falsos amigos y una voz neutra de traducción, sin borrar términos ni referencias culturales.
- Textos largos: divide novelas, series de artículos e informes en bloques auditables, mantiene una línea base y reconcilia cambios entre bloques.

Para novelas de al menos tres capítulos, `chunk-audit --book-level` añade una sola revisión de decisiones, consecuencias y evolución del conflicto después de los bloques. No se activa en informes ni en la revisión normal de un capítulo.

`verify` comprueba cifras y citas literalmente; `verify-fidelity --source original.md --candidate revisado.md` señala cambios de afirmación y exige revisar el sentido. La detección automática de documentos serios necesita varias pistas; indique `--document-type` si son escasas. Los ejemplos multilingües incluidos son pruebas preliminares, no una validación por hablantes nativos.

## Inicio rápido CLI

```powershell
python -m humanwriting.cli humanize `
  --draft borrador.md `
  --style fiction `
  --mode deep `
  --task "Revisa el ritmo y conserva la voz de los personajes."

python -m humanwriting.cli audit `
  --draft capitulo.md `
  --context biblia-de-la-novela.md `
  --profile voice
```

Use `--reference muestra-aprobada.md` o `--reference-style` solamente si se entregó una referencia explícita. La referencia aporta rasgos de estilo, nunca hechos, nombres o frases para copiar.

## Auditoría larga por bloques y agentes

Una sola conversación suele pasar por alto partes de un manuscrito largo. `chunk-audit` crea un paquete de tareas independientes: cada bloque tiene un cuerpo único, una pequeña entrada anterior de solo lectura y una línea base aprobada. Así se evita revisar dos veces el mismo texto y se conserva el contexto útil.

```powershell
python -m humanwriting.cli chunk-audit `
  --draft novela-completa.md `
  --style fiction `
  --outline biblia-de-la-novela.md `
  --reference capitulos-aprobados.md `
  --agent-mode deep `
  --output-dir auditoria-novela
```

Primero ejecute `00-baseline-prompt.md`. Después distribuya las tareas dependientes solo de `baseline` en conversaciones nuevas o solicitudes API separadas. Guarde cada resultado bajo `reports/` usando la ruta indicada en `agent-plan.json`.

```powershell
python -m humanwriting.cli verify-chunk-audit `
  --package-dir auditoria-novela
```

La verificación exige un **Coverage Receipt** por tarea: identifica el bloque, las unidades revisadas, los hallazgos y cualquier parte no revisada. Solo entonces se ejecuta `9999-reconcile-prompt.md`. El modo `standard` genera una revisión completa por bloque; `deep` añade revisión párrafo por párrafo, diálogo solo donde existe y, para textos serios con fuentes, verificación de evidencia.

## Traducción natural y localización

Active `translationese-audit` solo con un original, una dirección de traducción o una petición clara de localización. Para auditorías largas:

```powershell
python -m humanwriting.cli chunk-audit `
  --draft informe-es.md `
  --style news-report `
  --context plan-editorial.md `
  --source fuentes.md `
  --translationese `
  --agent-mode deep `
  --output-dir auditoria-informe
```

El módulo conserva cifras, nombres, citas, terminología, grado de certeza y atribución. No inventa jerga, acentos, palabras extranjeras ni una personalidad nacional.

## Carga según necesidad

El proyecto no carga todos los módulos a la vez:

- `voice`, `register`, espacio físico, relaciones, `opening-anchoring` y continuidad serial se activan solo cuando el encargo o el contexto los justifican.
- Las reglas de protección factual se cargan automáticamente solo para noticias, documentos formales y textos académicos, jurídicos o técnicos claramente identificados.
- `--agent-mode deep` es explícito, porque prioriza cobertura sobre ahorro de tokens.

## Estructura del proyecto

```text
skills/                 3 Agent Skills estándar (human-writing, fiction-craft, longform-studio) y references/
humanwriting/           Paquete Python, CLI, servidor MCP, plantillas prompts/ y studio_app.html
ui/studio/              Fuente Frontend de Human Writing Studio (Frosted Glass UI)
plugins/                Adaptadores nativos para Antigravity, DeepSeek Harness (DSH), OpenCode y Claude Code
assets/screenshots/     Capturas verificadas de Studio (zh raíz + subcarpetas en/, es/, fr/, pt/)
examples/               Libros de continuidad, fichas de escena y guías de muestra
tests/                  Pruebas unitarias con biblioteca estándar
```

## Documentación principal

- [README en inglés](README.md)
- [README 中文](README.zh-CN.md)
- [README em português](README.pt-BR.md)
- [README en français](README.fr.md)
- [Guía de consistencia para textos largos](docs/long-form-consistency.md)
- [Guía de auditoría por etapas](docs/audit-pipeline.md)

## Licencia

MIT. Consulte [LICENSE](LICENSE.md).
