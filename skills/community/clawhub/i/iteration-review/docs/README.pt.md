<img src="../assets/logo.svg" alt="iteration-review logo" width="72" height="72">

# iteration-review

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | Português | [Русский](README.ru.md)

Uma skill de agente para revisar o código de uma iteração e refatorá-lo passo a passo.

Por padrão, ela verifica os módulos alterados na iteração atual junto com quem os chama diretamente e suas interfaces compartilhadas (ou o repositório inteiro, se você pedir). Antes de mexer em qualquer arquivo, entrega um relatório priorizado com caminhos e evidências concretas; depois que você escolhe o que corrigir, aplica um passo de cada vez e desfaz apenas o passo que falhar caso alguma checagem quebre.

## Fluxo de trabalho

1. **Fase 1: Escopo e revisão somente leitura**: Lê as regras e a documentação do projeto, define o escopo da iteração e ignora builds, caches e código de terceiros. Sem editar arquivos, analisa seis pontos: desalinhamento com regras, comentários ou docs; problemas de estrutura como arquivos grandes demais com múltiplas responsabilidades ou imports circulares; lógica duplicada e módulos que valem ser extraídos; código morto e sobras; riscos de concorrência, integridade de dados e segurança; e falta de testes em caminhos críticos.
2. **Fase 2: Relatório priorizado e confirmação**: Organiza os achados em P0, P1 e P2 com numeração única, trazendo local, causa, correção sugerida e risco, enquanto deixa itens de verificação manual em uma seção separada sem números. Só começa a editar depois que você escolher os números (ou encerra direto quando não há nada para corrigir).
3. **Fase 3: Refatoração por passos e verificação**: Após sua confirmação, registra o estado inicial das checagens e aplica as correções aprovadas em ordem (testes, depois P0, depois divisão e desacoplamento, por fim limpeza e docs), carregando [`references/phase3-refactoring.md`](../references/phase3-refactoring.md) e [`references/stop-loss.md`](../references/stop-loss.md) sob demanda. Se um passo gerar novos erros, desfaz apenas esse passo. No final, verifica se cada problema corrigido foi resolvido sem criar outros parecidos e roda novamente lint, testes e build.

Veja [SKILL.md](../SKILL.md) para as instruções completas do agente.

## Início rápido

Instale em um projeto ou adicione `-g` para instalação global usando a [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill):

```sh
# Escopo de projeto
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review

# Escopo global
npx skills add https://github.com/ichenpipi/iteration-review --skill iteration-review -g
```

Após a instalação, teste um destes prompts em uma nova sessão:

> Revise as mudanças desta iteração para ver se há violações de regras, acoplamento excessivo ou código duplicado. Só gere o relatório e não edite arquivos ainda.

> Use iteration-review para revisar o repositório inteiro e listar os problemas em P0/P1/P2.

Depois de ler o relatório, diga quais números quer corrigir:

> Corrija 1-3 e 5.

### Instalação manual

Copie o diretório `iteration-review` inteiro (`SKILL.md`, `references/` e `LICENSE`) para um diretório de skills de projeto ou global compatível com o seu cliente. Esta skill segue a [especificação Agent Skills](https://agentskills.io/specification).

| Cliente | Diretório de skills do projeto |
| --- | --- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/iteration-review/` |
| Claude Code | `.claude/skills/iteration-review/` |
| GitHub Copilot no VS Code | `.github/skills/iteration-review/` |
| Cline | `.cline/skills/iteration-review/` |
| Windsurf | `.windsurf/skills/iteration-review/` |
| OpenClaw | `skills/iteration-review/` no workspace do agente |
| Qwen Code | `.qwen/skills/iteration-review/` |
| Trae | `.trae/skills/iteration-review/` |

Para outros clientes e diretórios globais, consulte a documentação do cliente: [Referência de diretórios de clientes](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [Locais de skills no VS Code](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

## Licença

[MIT](../LICENSE)
