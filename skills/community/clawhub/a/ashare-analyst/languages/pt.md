# Assistente de análise de ações A da China

[简体中文](zh.md) · [English](en.md) · [日本語](ja.md) · [한국어](ko.md) · [Español](es.md) · [Français](fr.md) · [Deutsch](de.md) · [Português](pt.md) · [Русский](ru.md) · [العربية](ar.md)

Analise ações A da China continental com o EchoPai. Pergunte em português para receber a resposta em português ou indique outro idioma.

## Instalação

Execute o comando na pasta do projeto. Cotações em tempo real exigem autorização separada. O glossário funciona sem conexão.

```bash
npx skills add echopai/ashare-analyst --skill ashare-analyst -a codex
```

[EchoPai MCP](https://www.huishengpai.com/agent.html) · [EchoPai Agent](https://app.echopai.com/agent) · `https://mcp.huishengpai.com/mcp`

## Seis perguntas práticas

### Pré-abertura

`$ashare-analyst Quais comunicados desde o último fechamento mudaram as expectativas? Cite as fontes e o horário de Pequim.`

### Seleção com IA

`$ashare-analyst Reaplique o filtro básico de recuo em tendência de alta em 11 de dezembro de 2026. Separe resultados, exclusões e dados insuficientes.`

### Acompanhamento intradiário

`$ashare-analyst Compare o volume financeiro da minha lista com o do setor e indique o horário da cotação e a fase do pregão.`

### Liderança setorial

`$ashare-analyst Quem puxou o setor, a ação com mais fechamentos seguidos no limite de alta ou a de maior volume financeiro? Inclua evidências contrárias.`

### Sentimento do mercado

`$ashare-analyst O sentimento piorou? Analise o desempenho das ações que fecharam no limite de alta ontem, o tamanho do grupo e a amplitude do mercado.`

### Resumo do pregão

`$ashare-analyst Use a amostra fornecida para calcular a proporção de ações que fecharam no limite de alta pelo segundo dia seguido. Explique o denominador.`

## Glossário

| 中文 | Português |
|---|---|
| 涨停 | Limite diário de alta |
| 连板 | Fechamentos seguidos no limite de alta |
| 一进二 | Do primeiro ao segundo fechamento no limite |
| 炸板 | Recuo após atingir o limite |
| 龙头 | Líder do setor |
| 市场广度 | Amplitude do mercado |

## Exemplo histórico

Em 11 de dezembro de 2026, 11 das 48 ações que iniciaram a sequência no pregão anterior voltaram a fechar no limite de alta (22,92%). As 42 que iniciaram a sequência naquele dia formam outro grupo.

## Fontes e limites

Os dados são atualizados sob demanda. Não há ordens automáticas nem alertas contínuos. Essa proporção não mede o sucesso das operações. Peça a tradução das fontes chinesas com os identificadores originais.

[11 / 48](../references/checks.json) · [149 · 中文](../references/comparison-evidence.md) · [README 中文](../README.md) · [English](../README.en.md)
