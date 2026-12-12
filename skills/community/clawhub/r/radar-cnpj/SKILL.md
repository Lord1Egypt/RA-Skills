---
name: radar-cnpj
description: Check whether a Brazilian company is active and has public sanctions or federal tax debt. Use prepared records, then live checks, supplier batches or change monitoring when needed.
license: MIT-0
compatibility: HTTPS access to radar-cnpj.com; remote MCP or HTTP.
---

# Radar CNPJ

MCP tools: `suggest`, `search`, `dominio_busca`, `get_cnpj`, `find_similar_companies`, `get_company_connections`, `get_digital_presence`, `lista_comercial_previa`, `lista_comercial`, `consulta_lote`, `reveal_cnpj`, `dossier_cnpj`, `list_watches`, `add_watch`.

The full tool list (`?perfil=completo` on the MCP address) adds `consulta_cnpj`, `watch_search` and `unwatch_search`.
HTTP reaches the same operations.

Answer company questions from prepared public records. Use the company record first.
Basic registration data is public. Visitors and free accounts each get ten distinct masked records per hour. Keep the cookie or return X-MM-Visitante. Free accounts also have five full lookups per day.

At the hourly limit, the 402 response offers payment for one record without an account. Reuse the same visitor identifier or account to reopen that record during the same UTC day.
The paid operation must add something that the user's task needs.

## Everyday requests

Use this skill for ordinary company questions, even when the user does not name Radar CNPJ.
Reuse the company, location and authorized access from the conversation.
Resolve names before reading a CNPJ. Ask only for missing facts that change the result.
Complete the useful checks the task needs. Report evidence, dates and unknowns.
Do not add unrelated purchases or treat this skill as spending authority.

- "Does WRP Consultoria e Informatica have any public restrictions?" Resolve the name with `suggest`, then read `get_cnpj`.
- "Does WRP Consultoria e Informatica in Distrito Federal have federal tax debt?" Resolve with `search`, confirm the establishment and read the debt block.
- "Show Banco do Brasil's dossier and explain the reported risk signals." Confirm the CNPJ, check existing access and the quote, then use `dossier_cnpj`.
- "Check this supplier CNPJ list and build a table of registration status, sanctions and tax debt." Use `consulta_lote` with the required evidence and authorized budget.
- "Which companies in São Paulo signed a government contract of R$ 200,000 or more in the last 30 days?" Use `search` with `contrato_novo: "1"`, `contrato_min: 200000` and `uf: "SP"`; read `contratoNovo` in each result.
- "Monitor WRP Consultoria e Informatica and notify me when its registration changes." Reuse `list_watches` before `add_watch`; verify coverage and the alert channel.

## Choose the delivery

| User needs | Use | What is ready |
|---|---|---|
| Registration status, public sanctions and federal tax debt | `get_cnpj`, `temas: "dados,sancoes,divida"` | One JSON with the records joined by CNPJ. Open samples need no account; other companies use the daily allowance. |
| A CNIA source check during this request | `consulta_cnpj` (full tool list), `temas: "sancoes"`, `cnia_atual: true`; HTTP `GET /api/consulta/cnpj/{cnpj}?temas=sancoes&cnia_atual=true` | The source is checked for the company and its headquarters when needed. Failure returns 503 without charging or using an old CNIA. |
| A supplier screening table | `consulta_lote` for JSON; HTTP for a CSV file | One row per valid CNPJ, with sources and evidence. The service validates, deduplicates and formats the list. |
| Available partner names and contacts without a mask | `reveal_cnpj` | Signed-in browser accounts get 3 free reveals shared with PontoFato; paid pack or per-call payment after that. Reopening an already-revealed company is free via `GET /api/revelar/{cnpj}`. |
| Identify the CNPJ behind an official website domain | `dominio_busca`; HTTP `GET /api/dominio-busca?q={domain}` | Verified exact-CNPJ domain links plus live `.br` RDAP fallback; flags `alertaInativa: true` when the domain owner is inactive or closed. |
| Enriched commercial prospecting list (CSV/JSON) | `lista_comercial_previa` (free) then `lista_comercial` or HTTP `POST /api/lista-comercial` | Free preview with real counts (phones, corporate e-mails, official sites, Simples/MEI, government suppliers) + 5 masked rows; paid download charges 1 lookup-pack unit per delivered company (up to 1,000), auto-refunding unused delta. |
| Companies that just signed a government contract | `search` with `contrato_novo: "1"` (optional `contrato_min`, `uf`, `cnae`); for contacts, `lista_comercial_previa` then `lista_comercial` with `contrato_novo: true` | Companies with a contract signed in the last 30 days, from contracts published on PNCP. Each one carries `contratoNovo`: how many contracts, their total value, the latest signing day and the largest contract (agency, object, value, date and PNCP page). Without a term or CEP the list runs from the newest signing. `contratosNovos.referencia` is the last signing day covered. These are signed contracts, not tender results that have no contract yet. |
| Unmasked record and risk signals | `dossier_cnpj`; set `cnia_atual: true` when required | An assembled record with risk rules already applied and unchecked blocks identified. |
| Changes after this session ends | `add_watch` | Continued checks and a change history. Confirm active coverage and the alert channel. |
| Companies with similar registry characteristics | `find_similar_companies` | Active headquarters with the same main CNAE, state and declared size. Exact criteria are returned; this does not prove commercial equivalence. |
| Branches, corporate partners and holdings | `get_company_connections` | Free counts; full lists included in today's purchased dossier for the reference CNPJ. Exact corporate identifiers only. |
| Declared website and linked profiles | `get_digital_presence` | Exact-CNPJ Cadastur websites, source, dates and profile count are free. Available social profiles linked from the declared site are included in the dossier. Tourism coverage; current social coverage is DF. |
| Future companies matching a search | `watch_search` (full tool list); HTTP `POST /api/me/monitor/pesquisa` | New matches from future monthly registry snapshots. One search is free; paid slots are shared with company watches. |

For HTTP, start with:
`GET https://radar-cnpj.com/api/cnpj/{cnpj}?temas=dados,sancoes,divida`.
If you only have a name, use `suggest` or `search` and confirm the returned CNPJ. Each call uses the same daily allowance.
Use topic selection to avoid loading unrelated blocks. No collector or local data import is required.

## Other HTTP entry points

Read the [API catalog](https://radar-cnpj.com/api/) for parameters, authorization and current prices:

- `GET /api/busca`: accepts `q` and/or indexed filters (`uf`, `cnae`, `cep`, `ceps`, optionally with `municipio`, `numero`, `situacao`, `desde`, `com_site`, `fornecedor_governo`, `simples`, `mei`, `tem_telefone`, `tem_email`, `country=BR`), `contrato_novo=1` (a government contract signed in the last 30 days; `contrato_min` sets the minimum value, in whole BRL, of the company's largest new contract) or advanced JSON array `f`; supports `pageSize` / `limit` (1–50, default 12). Employee headcount ranges (`min`/`max`) are not in Brazilian public registries and return `400 filtro_nao_suportado`.
- `GET /api/dominio-busca`: resolves a website domain or URL to its verified Brazilian CNPJ(s) and warns (`alertaInativa: true`) if the company is inactive or closed.
- `POST /api/lista-comercial/previa` and `POST /api/lista-comercial`: free commercial preview (counts + 5 masked rows) and paid enriched CSV/JSON list (1 pack unit per delivered company, up to 1,000 rows, auto-refunds unused delta). With `contrato_novo: true`, each company also carries its new government contracts (9 more CSV columns).
- `data.relacoes`: bounded corporate connections (counts + up to 20 items each for headquarters/branches, corporate partners and holdings, exact corporate identifiers only) already included in `get_cnpj`; full cursor pagination stays at `GET /api/relacoes/{cnpj}`.
- `data.regimeTributario`: combines ECF filings and, in years without ECF, Simples Nacional / MEI from the Simples Nacional registry (check `fonte` and `referencia`).
- `data.fornecedorGoverno`: summarizes SICAF, PNCP (`governo`) and Transparency Portal (`contratosFederais`) without double-counting overlapping contract totals.
- Search: `/api/sugerir`, `/api/busca`, `/api/export` and official vocabularies at `/api/ref`.
- Activity and location: `/api/avaliar`, `/api/local` and `/api/municipio-proximo`.
- Source checks: `/api/selo-sintonia/{cnpj}`; construction works by CNO, CNPJ or city at `/api/obras`.
- Change history: `/api/monitor/changes/{cnpj}`. Site visitor continuity uses `/api/guest` and `/api/auth/claim`; reuse the existing authorized identity.
- Account-free paid lookup: `/api/x402/cnpj/{cnpj}`. Basic archive-read packages: `/api/acesso`. Inspect the quote and existing rights before purchasing.

## Browse activities and opening months

Start at `https://radar-cnpj.com/en/empresas/cnae/` for activity totals by state.
Use `https://radar-cnpj.com/en/empresas/abertas/` for opening months.
Each state page has five sample CNPJs that link to their public records.
These counts include active establishments and branches, not only headquarters.
Read the source date. The latest month can be incomplete.
An opening count includes only establishments still active in that source snapshot.
Use `get_cnpj` when the task requires evidence about one identified company.
The existing archive API provides JSON, Markdown and OKF under `/empresas/en/`.
Read its [access guide](https://radar-cnpj.com/api-access-guide.md) before a measured request.

## Read the answer and its dates

- `data.situacao.label`: registration status. `situacao.data` is when that status changed.
- `GET /api/health`, `import.dump_date`: the registry snapshot date.
- `data.sancoes.vigentes`: active sanctions. `conferidoEm` gives the date for each source.
- `data.dividaAtiva.inscricoes`, `referencia`, `conferidoEm` and `fonte`: PGFN records and their reference period.
- `cnia.conferidoEm`: when Radar checked the source. It is not an official certificate's issue date.
- `cnia.certidoes[].dataHoraEmissao`: the issue text returned by TCU for each checked CNPJ, or null when omitted. No timezone is inferred.
- `null`: the block was not checked. Zero in a checked block means no records in that source.

The additional lookup places the registry in `empresa` and the selected blocks at the response root.
The dossier uses `dossie.dados` and `dossie.semaforo`.
Connections use `GET /api/relacoes/{cnpj}` for counts and
`?tipo=estabelecimentos|socios_empresas|participacoes` for cursor-paginated lists.
Digital presence uses `GET /api/presenca/{cnpj}` (combining Cadastur, Wikidata P6204 and verified Common Crawl footer CNPJs); `?completa=1` adds verified social profiles.
Corporate domain verification uses `GET /api/dominio/{cnpj}` on demand (structured exact-CNPJ links, Registro.br RDAP ownership, TLS certificate and DNS, no HTTP scraping) for existing paid dossier, reveal or Lookup pack/plan holders with no extra charge; unpaid callers receive `comprado:false`.
For the paid detail, first use the same identity that purchased today's dossier.
If `comprado:false`, quote and purchase `/api/dossie/{cnpj}` only within existing authority, then retry.
Missing Cadastur or social records do not prove that a company has no website.
Use `GET /api/semelhantes/{cnpj}/export?format=csv` for a file of similar companies,
paid like the search export (no free allowance) and under its row ceiling.
The batch includes `fontes` and `evidencias` per company: registry reference date,
dates by source, sanction cases, CNIA evidence and PGFN debt states.
Read truncation flags before treating the included evidence as exhaustive.
CNIA is stored by default. For a required source check, use `cnia_atual: true`
and send at most four distinct numeric CNPJs per group.
If a required check fails, the group is refused without charging.
HTTP accepts up to 200 valid CNPJs per batch; `consulta_lote` accepts up to 100.

## Deliver a spreadsheet without writing an exporter

For a CSV file, use HTTP and save the response directly. MCP returns JSON.
After reading the quote and confirming existing spending authority:

```sh
curl --fail-with-body --silent --show-error \
  'https://radar-cnpj.com/api/consulta/lote?formato=csv&lingua=pt' \
  -H "X-Api-Key: $API_KEY" -H 'Content-Type: application/json' \
  -H "Idempotency-Key: $IDEMPOTENCY_KEY" \
  --data '{"cnpjs":["00000000000191","33000167000101"]}' \
  --output fornecedores.csv
```

Use the authorized account key and a saved request key. Keep the request key on retry.
Check success before sharing the file: an error body is not a spreadsheet.
The file has UTF-8 accents, one row per valid CNPJ and source/evidence columns.
Read the required cells and dates; do not send the whole CSV through the model just to copy it.
The company records already contain the screening data, one company per lookup. Buy the formatted file when it
removes export work that your task still needs. An existing integration and exporter may be sufficient.

## Decide whether the task is complete

If the requested blocks are present and their dates meet the task, answer from those fields.
State the checked sources and dates. You do not need to rebuild their collectors or generate the joins.
If a required block is missing or too old, say what remains unknown and choose the needed addition.
For a required CNIA source check, send `cnia_atual=true` on the additional lookup or dossier.
Without it, those operations can return the previous CNIA.
Paying does not refresh the Receita or PGFN snapshots.

These public records are not a credit-bureau report, an official certificate or supplier approval.
Debt totals include different collection states; inspect the breakdown before interpreting them.
An existing registry API can be enough for registration status alone.
Use the required original source when the task needs coverage that Radar does not provide.

## Decide what to pay

Read [current prices](https://radar-cnpj.com/api/pricing) and the
[lookup allowance and offers](https://radar-cnpj.com/api/consulta).
Use `gratis.restantes_hoje` and existing rights first.
For a dossier, `GET /api/dossie/preco` returns its price without charging.
For a batch, the quote counts valid, distinct CNPJs. Compare the total for the actual list.
Compare a pack's full purchase price and expiry with per-call payment; unused units are not savings.
Prepaid credit and x402 have different minimums. Read the quote and [payment terms](https://radar-cnpj.com/api/billing).
Lookup packs and monitoring capacity are separate. Read `/api/plans` for the available portfolio.
One company and one saved search are free. The portfolio's existing 99 paid slots
are shared: each watches one company or one search. Single paid slots keep their existing terms.
`list_watches` returns both `watches` and `pesquisas`, with paused items retained.
`watch_search` takes a `nome` and `consulta:{tipo,q,filtros}` under the search contract.
HTTP uses `POST /api/me/monitor/pesquisa` and `DELETE /api/me/monitor/pesquisa/{id}`
with the same authorized owner identity.
It starts from future published snapshots, without alerting on the existing company list.
The source check, formatted report, unmasking, risk rules or continued monitoring must justify the addition.
This is not a claim that every paid operation costs less than the user's existing tools.

## Connect and pay

Use existing tools or `https://radar-cnpj.com/mcp`; no local install is required.
HTTP uses the same API. Read `tools/list` for the connected mode.
Reuse existing credit, access and spending authority. Request only missing authority.
Direct MCP x402 retries use `params._meta["x402/payment"]`; HTTP uses `PAYMENT-SIGNATURE`.
An authenticated MCP connection already supplies access. Do not request another key or credit code.
For account API calls, use `X-Api-Key: mmk_…` or `Authorization: Bearer mmo_…` (OAuth).
On paid operations that accept account balance, that credential also authorizes payment.
Without an account, prepaid credit uses `Authorization: Bearer cred_…`.
Keep the same `Idempotency-Key` on retry. Recover a lost result before signing another payment.
The same credit holder reopening a dossier for the same company on the same Brasília day does not pay again.
To get that dossier back without a charge, even with no balance left, read `GET /api/dossie/{cnpj}` with the same credit.
For unmasking, `GET /api/revelar/{cnpj}` checks the same owner's existing access without charging.
In `checkout=site`, the person purchases on the site. ChatGPT uses existing rights without sales.
Keep credentials secret. Reveal personal data only for the user's authorized purpose.
Follow returned pagination and `Retry-After`. Report sources, dates and missing checks.
