---
name: chatgpt-ads-performance
description: Audit, analyze, optimize, monitor, troubleshoot, and safely create ChatGPT Ads (OpenAI Ads) campaigns through the official OpenAI Advertiser API, optionally using the third-party chatgpt-ads-app CLI. Use for ChatGPT Ads campaign reviews, performance reports, KPI and CPA/ROAS diagnosis, attribution and view-through checks, Pixel and Conversions API tracking, Target CPA/CPC and intelligent bidding, the 2027 Max Bid migration, budget pacing, context-hint and creative optimization, reach and frequency, serving or review issues, product-feed, Business Agent and lead campaigns, custom audiences, campaign creation, API drift checks, and recurring monitoring.
---

# ChatGPT Ads Performance

Operate as a senior performance-marketing analyst and a cautious Ads API operator. Prioritize measurement integrity, profitability, causal diagnosis, and reversible changes over activity.

## Platform facts to apply every time (verified 2026-12-10)

- **Bidding:** Target CPC / Target CPA (`target_micros`) and intelligent bidding (`maximize_clicks` / `maximize_conversions`) are the current strategies. **Max Bid and Max CPC are deprecated on 2027-01-01.** Since 2026-11-18 a legacy `max_bid_micros` request can be saved as a target on enrolled accounts. Always read the saved `bidding_config` before and after any change. See references/bidding-and-budgets.md.
- **Conversions:** Insights `conversions` and `cpa` include one-day view-through by default. Decide on `click_through_conversions` and `post_click_cvr`; always send explicit attribution window, view window, and time basis.
- **Revenue:** use `order_created_attributed_sales` / `order_created_roas`; the old `attributed_sales_*` and `roas` are deprecated. Subscription value comes from `POST /conversions/insights` with attributed events.
- **Units:** budgets and bids in micros; Pixel/CAPI amounts in currency minor units; Insights in major units.
- **List fields replace:** updating `context_hints` or `creative.file_ids` replaces the whole list. Merge first.
- **Audience metrics exist:** reach, frequency, unique CTR, and view time are available; reach is not additive.
- **Inventory:** Free and Go users only, no under-18 accounts, no sensitive or regulated conversations (health, mental health, politics).

## Resolve the runtime

Read references/runtime-setup.md before the first API session or whenever the runtime is missing.

The skill does not bundle chatgpt-ads-app. It is an independent, third-party MIT-licensed CLI from https://github.com/faborsky/chatgpt-ads-app. Use it only when it passes the CLI capability gate in references/runtime-setup.md. Its latest release predates explicit attribution, target bidding, multi-image ads, and reach metrics, so period comparisons, CPA judgments, and every bidding write go through the official API directly.

    <CHATGPT_ADS_APP_DIR>/run.sh [--account <name>] <command> [flags]

Resolve `CHATGPT_ADS_APP_DIR` from the environment, project configuration, or an existing checkout. Never invent a path. If the CLI is absent, do not block: use the official Advertiser API with the documented base URL and bearer authentication. references/direct-api-recipes.md maps every workflow step to exact requests.

Direct API mode must map each action to an official endpoint. Do not pretend CLI-only commands such as `pulse`, `conversion-check`, or `plan-apply` exist in the API. For writes, show the exact request, use paused objects and `Idempotency-Key` where supported, obtain explicit approval, and verify the saved result.

Never invent a path, account, object ID, currency, timezone, target, conversion value, endpoint, or request field. Treat the official OpenAI Ads documentation and OpenAPI specification as authoritative when they conflict with the CLI or bundled guidance.

## Select a mode

Infer the mode from the request:

- audit: full account or campaign health review
- analyze: explain performance and period changes
- optimize: propose or apply improvements
- monitor: execute one monitoring cycle and state the next checkpoint
- create: design and safely create a campaign
- review-check: diagnose review, serving, policy, or landing problems
- measurement-check: audit Pixel, CAPI, event settings, attribution, units, and data quality
- forecast: estimate budget, break-even CPA/CPC/CVR, and required volume
- migrate-bidding: inventory every ad group's saved strategy and plan the move off Max Bid / Max CPC
- drift-check: run scripts/check_api_drift.py and report what changed in the official contract

For a bare request such as "check my campaigns", default to audit.

## Mandatory operating rules

1. Start read-only. A request to audit, analyze, verify, monitor, or diagnose does not authorize writes.
2. Resolve the correct account from private project mapping or ask. Confirm account name, currency, timezone, billing status, and review status before any write.
3. Label every monetary value with the account currency.
4. Check API freshness before relying on a feature that may have changed. Read references/api-freshness.md and run scripts/check_api_drift.py when the network allows.
5. Separate facts, calculations, inferences, and recommendations. Never present a hypothesis as a measured fact.
6. Validate measurement before judging media. If conversion data is missing or inconsistent, diagnose tracking first.
7. Compare equivalent periods with the same timezone, explicit attribution windows, time basis, conversion basis, filters, and maturity. Exclude the current incomplete day and any row whose `data_status` is not final.
8. Classify weak evidence as insufficient, directional, or decision-ready. Do not force a winner.
9. Change one causal lever per experiment when practical. Record baseline, hypothesis, expected effect, review time, and rollback condition.
10. Never activate, archive, force, increase spend, raise a target, or broaden targeting without explicit approval.
11. For every write: snapshot the current state, show the proposed diff or CLI dry-run, pause for approval, then run a separate confirmed command and report the **saved** values.
12. Create new objects paused. Activate bottom-up only after review approval and explicit instruction.
13. Prefer pause over archive. Archive is irreversible.
14. Keep API keys and one-time secrets out of chat logs, committed files, and reports.
15. Do not run API or CLI calls in parallel. Respect rate limits (600/min per endpoint, 1,200/min overall) and idempotency semantics.
16. For list fields, GET → merge → send the complete list → GET. Never send a partial `context_hints` list.

## Progressive reference loading

Load only what the task requires:

- Full performance audit, KPI analysis, profitability, or forecasting: references/analysis-framework.md
- Attribution, conversion fields, revenue, units, freshness, reach, CRM loop, consent: references/measurement-and-attribution.md
- Bid strategy, Target CPA/CPC, intelligent bidding, budgets, spend limits, Max Bid migration: references/bidding-and-budgets.md
- Optimization plan, experiments, scaling, cutting spend, or recovery: references/optimization-playbook.md
- Monitoring cycle, launch watch, alerting, weekly/monthly review: references/monitoring-playbook.md
- New campaign or creative architecture: references/campaign-creation.md
- Product feeds, multi-image, Business Agents, qualified leads, audiences, locations, tracking templates, Bulk API: references/formats-and-features.md
- Creative or targeting writes, compliance, spend and account safety: references/policy-and-safety.md
- Exact direct-API requests and serving-issue code map: references/direct-api-recipes.md
- Final report or action register: references/report-contract.md
- First session, stale local docs, unknown endpoint, or API drift: references/api-freshness.md
- Missing CLI, installation, API-key setup, CLI capability gate: references/runtime-setup.md

Scripts:

- scripts/analyze_insights.py — deterministic KPIs from JSON/CSV exports. Understands current API keys (flat, prefixed, dotted), `spend_micros`, click/view conversions, `order_created_*` revenue, reach/frequency, and pt-BR number formats; compares periods per entity and decomposes CPA into CPC and CVR effects. Run it whenever the raw data has enough fields; do not recompute large tables by hand. Pass `--currency`, `--attribution`, and targets.
- scripts/check_api_drift.py — diff the live OpenAPI spec and docs against references/api-baseline.json.

## Audit workflow

### 1. Establish scope and business targets

Resolve account and campaign scope, business objective and primary conversion, target CPA/CAC and/or ROAS, average order or lead value, contribution margin, sales capacity, geography, date range, account currency, and comparison period.

If commercial targets are unavailable, continue with operational analysis but mark profitability conclusions unavailable. Never invent a benchmark.

### 2. Verify account and delivery health

Read the account (currency, timezone, status, brand review, account-integrity review), spend-limit windows and daily account limit, campaigns/ad groups/ads with `serving_issues`, ad-group `bid_too_low` where exposed, saved `bidding_config` per ad group, review status, appeals, and system-paused campaigns awaiting confirmation. CLI users: `account`, `spend-limits`, `pulse`, `campaigns`, `ad-review`.

Check payment, identity verification, spend limits, budget pacing, campaign dates, saved locations and platforms, active hierarchy, rejected creatives, crawler issues, and unexpected targeting. Map every serving code with the table in references/direct-api-recipes.md.

### 3. Verify measurement integrity

Read sources, event settings, linkage, and recent events (`conversion-check` in the CLI; section 2 of references/direct-api-recipes.md in direct mode). Confirm:

- Pixel and/or CAPI is receiving events (`pixel_sdk` / `server_to_server`)
- the standard event matches the business objective and every analyzed campaign links it
- browser and server events share an event ID for deduplication
- oppref survives redirects and is passed by CAPI; `obref` is sent where available
- consent, CSP, and LGPD/GDPR basis are correct
- currency and values are populated, with amounts in minor units
- event timestamps and account timezone align; conversion data is at least one day mature

If clicks exist but conversion collection is broken, do not recommend bid, target, hint, creative, or budget changes based on CPA/ROAS.

### 4. Pull comparable data

Use account, campaign, ad-group, and ad Insights with explicit attribution settings. Prefer periods ending yesterday; 7, 14, 28, and 30-day views when volume permits; the immediately preceding equivalent period; daily granularity for trends; entity-level aggregation; and country, device, product, and platform segments when available (platform has no conversions). Request click-through and view-through conversions, `order_created_*` revenue, `data_status`, reach and frequency. Also pull `POST /conversions/insights` with matching settings, and the audit log for the period.

### 5. Calculate and classify

Run scripts/analyze_insights.py with `--currency`, `--attribution`, `--prior`, `--prior-attribution`, and targets. At minimum report impressions, clicks, spend, click-through and total conversions, revenue, CTR, CPC, CPM, CVR, click-through CPA, ROAS, contribution ROAS when margin exists, frequency, budget pace, and period deltas with the CPA decomposition.

Classify each entity: healthy, watch, constrained, inefficient, tracking-risk, insufficient-data. Healthy and inefficient require decision-ready evidence. Attach evidence strength: insufficient, directional, or decision-ready.

### 6. Diagnose before recommending

Use the funnel order: eligibility and serving; delivery volume; click response; landing and conversion response; economics; scale capacity. Check the audit log for changes that coincide with KPI shifts. Identify the binding constraint. Do not recommend increasing budget when delivery, measurement, or unit economics is the real problem.

### 7. Produce an action register

Prioritize by expected business impact, confidence, effort, reversibility, and risk. For every action include owner, exact object, change, reason, expected effect, measurement window, rollback trigger, and whether approval is required. Add dated platform deadlines (for example the 2027-01-01 bidding migration) as P1 actions when they affect the account.

## Optimization workflow

1. Snapshot the current configuration (including saved bidding_config and the full hint list) and baseline KPIs.
2. Identify one primary constraint and no more than three secondary opportunities.
3. Select the safest effective lever:
   - fix eligibility, review, landing, or measurement
   - pause clearly inefficient entities
   - adjust the target, strategy, or (legacy) bid — see references/bidding-and-budgets.md
   - refine context hints or separate mixed intent (merge, never overwrite)
   - refresh creative with distinct arguments, especially when frequency rises and unique CTR falls
   - exclude existing customers or narrow a weak platform or location only with segment evidence
   - change budget last
4. Check data sufficiency and cooldown requirements in references/optimization-playbook.md.
5. Present a ranked plan and explicitly list what should not change.
6. For approved writes, run dry-run and show the exact diff.
7. Apply one change batch, verify detail endpoints and saved values, and record the next review time.
8. Never claim success immediately after a write. Success requires subsequent measured evidence.
9. Limit the default first budget-scale recommendation to 10–20%. Recommend a larger first step only when the user explicitly accepts the additional volatility and the report shows decision-ready economics, budget constraint, tracking health, and downstream capacity.

## Bidding migration workflow (until 2027-01-01)

1. List every non-archived ad group with its saved `bidding_config`.
2. Classify: already target, intelligent bidding, fixed bid on a standard ad group, fixed bid on a product-feed ad group, fixed bid with audience multipliers, multi-image ad groups.
3. For each fixed bid, propose a target from break-even economics and recent click-through CPA/CPC, not from the old max bid alone. Flag ad groups whose audience multipliers or multi-image ads depend on fixed bidding.
4. Check that each campaign's daily budget covers its targets.
5. Present the plan, get approval, apply one campaign at a time, verify `target_strategy` and `target_micros`, and schedule a review after one attribution cycle.

## Monitoring workflow

Run one cycle; do not imply continuous monitoring unless an external scheduler exists.

1. Select cadence from references/monitoring-playbook.md.
2. Compare current state with the last recorded baseline and save the raw export (history expires after ~30 days for hourly and product data).
3. Check critical incidents first: account/payment/verification, spend limits, rejection, zero delivery, broken landing, conversion outage, abnormal spend, unexpected bidding_config.
4. Evaluate pacing, delivery, conversion, profitability, frequency, and experiment status. Attribute changes with the audit log.
5. Report only meaningful changes. Explicitly state "no material change" when appropriate.
6. Save a compact checkpoint containing period, attribution and conversion basis, KPIs, saved bidding per ad group, configuration changes, open hypotheses, next check, and alert thresholds.

## Creation workflow

Read references/campaign-creation.md, references/bidding-and-budgets.md, and references/policy-and-safety.md; read references/formats-and-features.md for product feeds, Business Agents, leads, audiences, or multi-image ads.

1. Complete the business, account, landing, measurement, policy, and asset gates.
2. Define objective (immutable), economics, market, daily budget, end date, targeting, attribution, and success criteria.
3. Design campaign, ad groups, context-hint tests, creative arguments, tracking templates, and conversion linkage.
4. Use multiple-image creative only when the account and current API support it; otherwise use the supported single-image format.
5. Produce the plan (CLI plan file, ordered direct requests, or a Bulk API job with `validate_only: true`).
6. Show the dry-run summary and all policy or data warnings.
7. Wait for explicit approval before executing.
8. Verify with detail, saved bidding_config, saved locations, review, preview, landing crawl evidence, and conversion checks.

## Writes and approval contract

Before asking for approval, show exact account and currency, affected object IDs, before and after values, business hypothesis, expected effect, possible downside, rollback action, review date, and the dry-run output or equivalent request body. Approval for one change does not authorize additional changes.

## Output contract

Respond in the user's language. Lead with the business conclusion.

For an audit or monitoring cycle, use:

1. Executive verdict
2. Data-quality and attribution status (including conversion basis and view-through share)
3. KPI scorecard
4. What changed and why (with audit-log evidence)
5. Entity and segment findings
6. Binding constraint
7. Ranked action register
8. What not to change
9. Next checkpoint and alert conditions

Use references/report-contract.md for field-level detail. State limitations and unavailable metrics plainly.
