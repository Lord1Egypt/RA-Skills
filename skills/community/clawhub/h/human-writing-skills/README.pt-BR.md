<div align="center">

<img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/logo.png" width="300" alt="Human Writing: escrita com caneta-tinteiro e código de terminal sobre fundo branco quente">

# Advanced Human Writing & AI Humanizer

*Escrita com IA mais natural: revisão multilíngue, diagnóstico de ancoragem narrativa, colaboração por trechos e o painel visual **Human Writing Studio**, com Skills independentes, CLI/MCP Python sem dependências e plugins nativos.*

[![Test](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test.yml)
[![Test DSH Plugin](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml/badge.svg)](https://github.com/whh110112/human-writing-skills/actions/workflows/test-dsh.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen.svg)](pyproject.toml)

[中文说明](README.zh-CN.md) · [English](README.md) · [Español](README.es.md) · **Português (Brasil)** · [Français](README.fr.md)

</div>

---

**Termos de busca:** humanizar texto de IA, remover tom de IA, tirar escrita robótica, revisão de romance, coerência narrativa, auditoria de capítulos, consistência de personagens, diálogos naturais, texto em português natural, evitar tradução literal, redação de notícias, revisão acadêmica.

Este repositório reúne 3 Agent Skills modulares, uma caixa de ferramentas Python sem dependências externas e o painel **Human Writing Studio** (**Glacial Ink & Frosted Mineral Glass**). Ele não promete detectar autoria nem burlar detectores: o objetivo é melhorar clareza, especificidade, ancoragem de cena, continuidade e responsabilidade editorial.

## Human Writing Studio · Prévia da interface Frosted Glass

Construído com o sistema visual **Glacial Ink & Frosted Mineral Glass** (modos automáticos Light Frost e Dark Obsidian, seletor em **8 idiomas (`PT / EN / 中文 / ES / FR / JA / KO / TR`)**, **8 cartões interativos por gênero** com destaque para Ficção literária, exemplos nativos e colagem livre de texto, e pacote único compatível com CSP sem dependências externas):

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/pt/studio-lint-anchors-light.png" width="920" alt="Human Writing Studio Light Frost Glass: Lint e Mapa de Ancoragem por Parágrafo">
</p>

<table>
  <tr>
    <td width="64%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/pt/studio-board-dark.png" alt="DSH Web Dark Obsidian Glass: Quadro de colaboração em blocos"><br>
      <sub><b>DSH 0.3 Web Dark Obsidian</b>: progresso do grafo DAG, prazos de reserva e portões de aprovação</sub>
    </td>
    <td width="36%" align="center" valign="top">
      <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/pt/studio-antigravity-pane.png" alt="Antigravity MCP App: Painel lateral estreito com vidro fosco"><br>
      <sub><b>Antigravity MCP App</b>: barra lateral responsiva em vidro fosco com destaques no texto</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="https://raw.githubusercontent.com/whh110112/human-writing-skills/main/assets/screenshots/pt/studio-ledger-ab.png" width="920" alt="Visualizador do registro de continuidade e avaliação cega A/B">
</p>

## Diagnóstico de ancoragem narrativa e antimontagem

Uma edição agressiva contra o tom de IA pode cortar sujeitos gramaticais e transformar a abertura de um capítulo em fichas soltas. Tanto [opening-anchoring.md](skills/fiction-craft/references/opening-anchoring.md), o linter quanto a ferramenta MCP `check_narrative_anchors` agora verificam:

- `ANCHOR001` (cenário sem dono ou sujeito): sinaliza parágrafos que abrem direto com um local (`O escritório ficava no…`) logo após focar outro personagem, sem deixar claro de quem é aquele lugar.
- `ANCHOR002` (ficha de personagem na abertura): sinaliza aberturas que empilham mais de 4 atributos biográficos ou físicos enquanto atrasam a relação real do personagem com o narrador.
- `ANCHOR003` (salto abrupto para evento): sinaliza saltos do tipo «naquele dia da festa da empresa…» sem situar quando aconteceu nem por que os acompanhantes estão ali.
- `FLOW001` (abertura fragmentada): alerta quando os primeiros parágrafos acumulam múltiplas quebras sem ancoragem e perdem a causalidade da cena.

## Como escolher: Skills vs Plugin vs CLI

> [!IMPORTANT]
> **Regras de instalação para Agentes de IA**:
> - Quando o usuário pedir para **instalar Skills**: execute **apenas** `npx skills add whh110112/human-writing-skills` (ou copie `skills/{human-writing,fiction-craft,longform-studio}` para o diretório de skills). **Não** clone o repositório inteiro como uma meta-skill, não instale pacotes Python, não rode `dsh plugin add` nem inicie servidores MCP. Não existe `SKILL.md` na raiz, então `skills add` descobre exatamente as 3 skills enxutas.
> - Quando o usuário pedir para **instalar um Plugin**: os plugins são **100% independentes** e **não** exigem instalar as Skills separadamente (Antigravity e DSH já empacotam as 3 skills/regras nativamente, e clientes MCP genéricos usam a ferramenta integrada `get_writing_guide`).

| Modo | Indicado para | Dependências | O que inclui |
| :--- | :--- | :--- | :--- |
| **A. Apenas Skills (recomendado)** | Escrita natural, remoção de tom de IA, ficção | **Zero (sem Python)** | 3 skills padrão em `skills/` (`human-writing`, `fiction-craft`, `longform-studio`) com `references/` progressivas |
| **B. Plugin nativo / MCP** | Lint determinístico, fidelidade, filas longas e **Studio UI** | Python 3.10+ (zero deps extras) | Regras completas (`ctx.skills` ou fallback `get_writing_guide`) + MCP `--profile agent` + interface do host |
| **C. CLI em Python** | CI / pre-commit / auditorias em lote | Python 3.10+ | Comandos `human-writing-skills` e servidor `human-writing-mcp` |

### Matriz de hosts de plugins e suporte UI

| Cliente host | Instalação | Funciona sem Skills à parte? | Suporte de UI em execução |
| :--- | :--- | :--- | :--- |
| **Antigravity** | `python scripts/install_antigravity_plugin.py` ([guia](plugins/antigravity/README.md)) | **Sim** (empacota `skills/`, `rules/` e MCP) | **Painel lateral nativo**: renderiza **Human Writing Studio** via MCP App (`ui://human-writing/studio.html`) |
| **DeepSeek Harness (DSH 0.3+)** | `dsh plugin --profile web add ...` ([guia](plugins/deepseek-harness/README.md)) | **Sim** (registra `ctx.skills` + `get_writing_guide` no DSH 0.2.x) | **Rota Web DSH**: serve o painel ao vivo em `/plugins/human-writing` via `ctx.webServer` (CLI/Desktop aceita `--http --open`) |
| **OpenCode** | [`plugins/opencode/opencode.json`](plugins/opencode/README.md) | **Sim** (`get_writing_guide` + `--profile agent`) | **Sem iframe no TUI**: chama ferramentas MCP direto; rode `--http --open` para abrir o Studio no navegador |
| **Claude Code** | [`plugins/claude-code`](plugins/claude-code/README.md) | **Sim** (skills do plugin + `get_writing_guide`) | **Sem iframe no CLI**: rode `--http --open` para abrir `http://127.0.0.1:8765/studio` no navegador |

### A. Instalar apenas como Skills (zero dependências)

```powershell
npx skills add whh110112/human-writing-skills
```

Descobre exatamente as 3 skills (`human-writing`, `fiction-craft`, `longform-studio`). Ou copie essas 3 pastas para `~/.gemini/config/skills/` (Antigravity), `.agents/skills/` ou `.claude/skills/`.

### B. Instalar como Plugin nativo (autônomo)

- **Plugin Antigravity (`Human Writing Studio` MCP App)**:
  ```powershell
  python scripts/install_antigravity_plugin.py
  ```
- **Plugin DeepSeek Harness (DSH `0.4.0-rc.1` / Cordis `4.3.0`)**:
  ```powershell
  dsh plugin --profile web add https://github.com/whh110112/human-writing-skills/releases/download/dsh-v0.6.2/dsh-advanced-human-writing.tgz
  ```
  Para desktop, troque `web` por `desktop`.
- **OpenCode / Claude Code / MCP genérico**:
  Use [`plugins/opencode`](plugins/opencode/README.md) ou [`plugins/claude-code`](plugins/claude-code/README.md), ou inicie o servidor MCP com a interface **Frosted Glass Studio** direto no navegador:
  ```powershell
  uvx --from human-writing-skills human-writing-mcp --http --open --root .
  ```

### C. Instalar como CLI em Python

```powershell
uv tool install human-writing-skills   # ou pip install -e .
```

## Capacidades

- Ficção e webnovels: continuidade de personagem, relação, ancoragem de abertura (`ANCHOR001`–`ANCHOR003`, `FLOW001`), espaço, objetos, roupa, cronologia, voz e resposta de diálogo.
- Notícias, relatórios, documentos formais e textos acadêmicos: fontes, atribuição, terminologia, números, citações e limites das conclusões.
- Escrita multilíngue: português, espanhol, francês, inglês, chinês, japonês, árabe, latim e outros idiomas suportados pelo modelo.
- Tradução e localização: reduz calques, conectores herdados, falsos cognatos e voz neutra de tradução, sem apagar significado ou contexto cultural.
- Obras longas: divide o material em blocos auditáveis e reconcilia mudanças de estilo, voz e fatos entre capítulos ou seções.

Para romances com pelo menos três capítulos, `chunk-audit --book-level` acrescenta uma única revisão da arquitetura da obra após os blocos: decisões, consequências, evolução do conflito e saltos temporais. Não é ativada em relatórios ou capítulos isolados.

`verify` confere literalmente números e citações; `verify-fidelity --source original.md --candidate revisado.md` localiza afirmações alteradas e exige revisão do sentido. A identificação automática de documentos sérios usa múltiplos indícios por idioma; informe `--document-type` quando o texto for curto. Os exemplos incluídos são testes preliminares, não validação independente por falantes nativos.

## Uso rápido CLI

```powershell
python -m humanwriting.cli humanize `
  --draft rascunho.md `
  --style fiction `
  --mode deep `
  --task "Revise o ritmo sem apagar a voz estabelecida dos personagens."

python -m humanwriting.cli audit `
  --draft capitulo.md `
  --context biblia-do-romance.md `
  --profile voice
```

Use `--reference exemplo-aprovado.md` ou `--reference-style` apenas quando houver material de referência explícito. Referências definem características de estilo, não fatos, enredo ou frases a copiar.

## Auditoria longa com tarefas independentes

Modelos frequentemente deixam partes de um texto longo sem revisão. `chunk-audit` cria um pacote verificável: cada bloco tem corpo exclusivo, uma curta entrada anterior apenas para continuidade e uma linha de base compartilhada.

```powershell
python -m humanwriting.cli chunk-audit `
  --draft romance-completo.md `
  --style fiction `
  --outline biblia-do-romance.md `
  --reference capitulos-aprovados.md `
  --agent-mode deep `
  --output-dir auditoria-romance
```

Execute `00-baseline-prompt.md` primeiro. Em seguida, as tarefas que dependem apenas de `baseline` podem rodar em paralelo, cada uma numa conversa nova ou chamada de API independente. Salve cada resposta na rota prevista em `reports/`, indicada por `agent-plan.json`.

```powershell
python -m humanwriting.cli verify-chunk-audit `
  --package-dir auditoria-romance
```

Cada resposta deve trazer um **Coverage Receipt** com o bloco, as unidades efetivamente revisadas, achados e lacunas. A reconciliação final só começa quando todas as tarefas exigidas estiverem completas. `standard` gera uma revisão completa por bloco; `deep` acrescenta auditoria de prosa por parágrafo, auditoria de diálogo quando aplicável e, em texto sério com fontes, auditoria de evidências.

## Tradução natural

Use `--translationese` apenas para tradução ou localização explicitamente solicitada:

```powershell
python -m humanwriting.cli chunk-audit `
  --draft relatorio-pt.md `
  --style formal-document `
  --context plano-editorial.md `
  --source fontes.md `
  --translationese `
  --agent-mode deep `
  --output-dir auditoria-relatorio
```

O módulo preserva nomes, números, citações, terminologia, atribuição e grau de incerteza. Não inventa sotaques, gírias, palavras estrangeiras ou estereótipos nacionais.

## Economia de tokens

Os módulos são carregados por necessidade. Voz, registro, relações, `opening-anchoring`, continuidade serial e espaço físico exigem evidência no pedido ou no contexto. Proteção de conteúdo factual só é automática para notícia, documento formal e texto acadêmico, jurídico ou técnico. O modo profundo é sempre explícito.

## Estrutura do projeto

```text
skills/                 3 Agent Skills padrão (human-writing, fiction-craft, longform-studio) e references/
humanwriting/           Pacote Python, CLI, servidor MCP, modelos prompts/ e studio_app.html
ui/studio/              Código-fonte frontend do Human Writing Studio (Frosted Glass UI)
plugins/                Adaptadores nativos para Antigravity, DeepSeek Harness (DSH), OpenCode e Claude Code
assets/screenshots/     Capturas verificadas do Studio (zh raiz + subpastas en/, es/, fr/, pt/)
examples/               Registros de continuidade e guias de exemplo
tests/                  Testes unitários com biblioteca padrão
```

## Mais documentação

- [README in English](README.md)
- [README 中文](README.zh-CN.md)
- [README en español](README.es.md)
- [README en français](README.fr.md)
- [Guia de consistência de textos longos](docs/long-form-consistency.md)
- [Guia do pipeline de auditoria](docs/audit-pipeline.md)

## Licença

MIT. Veja [LICENSE](LICENSE.md).
