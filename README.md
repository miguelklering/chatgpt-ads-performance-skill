# ChatGPT Ads Performance Skill

[![CI](https://github.com/miguelklering/chatgpt-ads-performance-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/miguelklering/chatgpt-ads-performance-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![OpenAI Ads API](https://img.shields.io/badge/OpenAI%20Ads%20API-2.3.0%20verified%202026--12--10-412991)
![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Claude%20Code%20%7C%20Codex%20%7C%20ChatGPT-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)

**An open-source Agent Skill that turns Claude Code, Codex, or ChatGPT into a senior performance marketer for ChatGPT Ads (OpenAI Ads).** It audits accounts, explains CPA and ROAS changes, plans Target CPA / Target CPC bidding, checks Pixel and Conversions API tracking, monitors campaigns, and creates campaigns safely through the official OpenAI Advertiser API — read-only by default, with dry-runs and explicit approval before every write.

> 🇧🇷 [Leia em português](#skill-chatgpt-ads-performance--português-do-brasil)

## Why this skill

ChatGPT Ads changes quickly, and the details that decide profit are easy to get wrong:

| Trap | What the skill does |
|---|---|
| `conversions` and `cpa` in Insights include one-day **view-through** conversions | Decides on click-through conversions and reports the view-through share |
| **Max Bid / Max CPC are deprecated on 2027-01-01**; legacy bid requests can already be saved as Target CPC/CPA | Reads the saved `bidding_config`, plans the migration, verifies `target_strategy` and `target_micros` after every write |
| `attributed_sales_amount` and `roas` were deprecated | Uses `order_created_attributed_sales` / `order_created_roas`, and attributed events for subscription value |
| Budgets in micros, event values in minor units, reports in major units | Labels units and catches 100× / 1,000,000× errors |
| Updating `context_hints` replaces the whole list | Always merges and verifies, with a rollback list |
| The public changelog misses changes and the spec version stays `2.3.0` | Ships `check_api_drift.py`, which fingerprints the live OpenAPI contract |
| Reach, frequency, and unique CTR are new | Diagnoses creative fatigue with frequency and unique CTR instead of guessing |
| Ads never appear near health, mental-health, or political conversations | Avoids context hints and plans that target inventory that does not exist |

## Features

- **Audit** — account, billing, identity verification, spend limits, serving-issue codes, reviews, appeals, landing-page crawler evidence
- **Measurement** — Pixel, Conversions API, deduplication, `oppref` / `obref`, advanced matching, consent (LGPD, GDPR), offline and phone-call conversions
- **Analysis** — CTR, CPC, CPM, CVR, CPA, CAC, ROAS, contribution margin, break-even, reach, frequency, view time, CPA decomposition into CPC and CVR effects
- **Bidding** — Target CPA, Target CPC, intelligent bidding (Maximize Results), fixed-bid migration, budgets, daily account limits
- **Optimization** — evidence labels (insufficient, directional, decision-ready), one-lever experiments, 10–20% scaling steps, rollback triggers
- **Formats** — chat-card and multi-image ads, product feeds, Sponsored Business Agents, qualified leads with lead sync, custom audiences, location and platform targeting, Bulk API
- **Monitoring** — launch, daily, weekly, monthly, experiment, and incident cycles with audit-log change attribution
- **Freshness** — weekly GitHub Action that opens an issue when the official API contract drifts

## Repository structure

    skill/chatgpt-ads-performance/
    ├── SKILL.md
    ├── agents/openai.yaml
    ├── assets/icon.svg
    ├── references/
    │   ├── analysis-framework.md
    │   ├── api-baseline.json          # fingerprint of the official OpenAPI contract
    │   ├── api-freshness.md
    │   ├── bidding-and-budgets.md     # Target CPA/CPC, intelligent bidding, Max Bid migration
    │   ├── campaign-creation.md
    │   ├── direct-api-recipes.md      # exact requests + serving-issue code map
    │   ├── formats-and-features.md    # feeds, Business Agents, leads, audiences, Bulk API
    │   ├── measurement-and-attribution.md
    │   ├── monitoring-playbook.md
    │   ├── optimization-playbook.md
    │   ├── policy-and-safety.md
    │   ├── report-contract.md
    │   └── runtime-setup.md
    └── scripts/
        ├── analyze_insights.py        # deterministic KPI engine
        └── check_api_drift.py         # OpenAPI drift detector
    tests/                             # offline unit and structure tests
    evals/evals.json                   # behavioral scenarios

## Installation

### Claude Code

    mkdir -p ~/.claude/skills
    cp -R skill/chatgpt-ads-performance ~/.claude/skills/

Project installation: copy to `.claude/skills/` instead. Invoke with `/chatgpt-ads-performance` or just ask about your ChatGPT Ads campaigns.

### ChatGPT and Codex

Import or copy the skill folder into a supported Skills directory and invoke it as `$chatgpt-ads-performance`. `agents/openai.yaml` provides the UI metadata.

## Runtime

**Direct API (recommended).** Create a key in **OpenAI Ads Manager → Settings → API keys**, store it as `OPENAI_ADS_API_KEY`, and verify:

    curl -sS "https://api.ads.openai.com/v1/ad_account" \
      -H "Authorization: Bearer $OPENAI_ADS_API_KEY"

**Optional CLI.** [faborsky/chatgpt-ads-app](https://github.com/faborsky/chatgpt-ads-app) is an independent MIT-licensed CLI. Its latest release (v1.5.0, 2026-09-24) predates explicit attribution windows, Target CPA/CPC, multi-image ads, and reach metrics, so the skill applies a capability gate and uses the official API for period comparisons and bidding writes. See `references/runtime-setup.md`.

Official docs: [API overview](https://developers.openai.com/ads/api-overview) · [Bidding & Budgets](https://developers.openai.com/ads/bidding-and-budgets) · [Reporting](https://developers.openai.com/ads/reporting) · [OpenAPI spec](https://developers.openai.com/ads/openapi.json) · [Ad policies](https://openai.com/policies/ad-policies/)

## Example requests

    Audit my ChatGPT Ads account for the last 30 days and identify the binding constraint.
    Compare November with October using 30-day click and 1-day view attribution. Change nothing.
    Plan the migration of every ad group from Max Bid to Target CPA before January 1.
    Is campaign X ready to scale? Define the next budget step and rollback rule.
    Check whether my Pixel and Conversions API events are deduplicated and valued correctly.
    Add these context hints to ad group Y without removing the existing ones.
    Run a drift check against the official OpenAI Ads API.

## Deterministic KPI analysis

    python3 skill/chatgpt-ads-performance/scripts/analyze_insights.py current.json \
      --prior prior.json --group-by campaign_id --currency BRL \
      --attribution 30d_click/1d_view/ad_event_time --prior-attribution 30d_click/1d_view/ad_event_time \
      --target-cpa 120 --margin 0.4 --aov 900

It reads current API shapes (flat, prefixed, and dotted keys, `spend_micros`, click/view conversions, `order_created_*` revenue, reach and frequency), parses pt-BR numbers in CSV, never turns a missing field into zero, requires decision-ready evidence for "healthy" and "inefficient", and breaks CPA changes into CPC and CVR effects per entity.

## API drift check

    python3 skill/chatgpt-ads-performance/scripts/check_api_drift.py

Exit 0: no drift. Exit 1: drift listed (operations, enums, schema fields, deprecations, changelog). Exit 2: contract unreachable — work read-only.

## Tests

    python3 -m unittest discover -s tests -v

## Safety model

- Read-only by default; dry-run and explicit approval before writes
- New objects paused; activation bottom-up after review
- Measurement before media judgment; explicit attribution on every comparison
- Saved values verified after each write; list fields merged, never overwritten
- Budget scaling normally limited to 10–20% per review cycle
- Pause preferred over irreversible archive
- No secrets or personal data in the repository

## Contributing

Issues and pull requests are welcome — especially API changes with a link to the official source. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).

## Attribution

Inspired by and designed to operate with [faborsky/chatgpt-ads-app](https://github.com/faborsky/chatgpt-ads-app) by Jindřich Fáborský (MIT). The analysis, optimization, monitoring, reporting, bidding, measurement, and drift-detection components were substantially expanded here. Not affiliated with or endorsed by OpenAI.

## License

MIT. See [LICENSE](LICENSE).

---

# Skill ChatGPT Ads Performance — Português do Brasil

**Agent Skill open source que transforma o Claude Code, o Codex ou o ChatGPT em um analista sênior de performance para ChatGPT Ads (OpenAI Ads).** Audita contas, explica variações de CPA e ROAS, planeja lances Target CPA / Target CPC, verifica Pixel e Conversions API, acompanha campanhas e cria campanhas com segurança pela API oficial — somente leitura por padrão, com dry-run e aprovação explícita antes de qualquer alteração.

## O que ela resolve

| Armadilha | Como a skill trata |
|---|---|
| `conversions` e `cpa` incluem conversões por **visualização** de 1 dia | Decide com conversões por clique e mostra a participação de view-through |
| **Max Bid / Max CPC deixam de existir em 01/01/2027** | Lê o `bidding_config` salvo, planeja a migração e confere `target_strategy` e `target_micros` |
| Campos de receita antigos foram descontinuados | Usa `order_created_attributed_sales` / `order_created_roas` e eventos atribuídos para assinaturas |
| Orçamento em micros, eventos em centavos, relatórios em reais | Rotula unidades e evita erros de 100× ou 1.000.000× |
| Atualizar `context_hints` substitui a lista inteira | Sempre mescla, confere e guarda a lista para rollback |
| O changelog oficial não lista tudo | `check_api_drift.py` compara a especificação OpenAPI ao vivo |
| Alcance, frequência e CTR único chegaram | Diagnostica fadiga de criativo com dados, não com suposição |
| Não há anúncios em conversas de saúde, saúde mental ou política | Evita hints e planos para inventário que não existe |

## Instalação

Claude Code:

    mkdir -p ~/.claude/skills
    cp -R skill/chatgpt-ads-performance ~/.claude/skills/

ChatGPT e Codex: copie a pasta da skill para um diretório de Skills compatível e chame com `$chatgpt-ads-performance`.

## Ambiente de execução

**API direta (recomendado):** crie a chave em **Ads Manager → Settings → API keys**, salve como `OPENAI_ADS_API_KEY` e teste com `GET /v1/ad_account`. A CLI opcional [chatgpt-ads-app](https://github.com/faborsky/chatgpt-ads-app) é de terceiros; a skill verifica se ela suporta atribuição explícita e Target CPA/CPC antes de usá-la.

## Exemplos de pedidos

    Audite minha conta do ChatGPT Ads nos últimos 30 dias e identifique a principal limitação.
    Compare novembro com outubro usando 30 dias de clique e 1 dia de visualização, sem alterar nada.
    Planeje a migração de todos os grupos de Max Bid para Target CPA antes de 1º de janeiro.
    Verifique se o Pixel e a Conversions API estão deduplicados e com valores corretos.
    Adicione estes context hints ao grupo Y sem apagar os existentes.

## Análise determinística

    python3 skill/chatgpt-ads-performance/scripts/analyze_insights.py atual.csv \
      --prior anterior.csv --group-by campaign_id --currency BRL --target-cpa 120 \
      --attribution 30d_click/1d_view/ad_event_time --prior-attribution 30d_click/1d_view/ad_event_time

Aceita CSV com números no formato brasileiro ("1.234,56").

## Segurança

Somente leitura por padrão · dry-run e aprovação antes de alterações · objetos novos pausados · mensuração antes da mídia · atribuição explícita · valores salvos conferidos após cada escrita · escala de 10–20% por ciclo · pausa em vez de arquivamento · nenhum segredo no repositório.

Projeto independente, sem vínculo com a OpenAI. Licença MIT.
