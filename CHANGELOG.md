# Changelog

All notable changes to this skill. Dates use YYYY-MM-DD.

## [2.0.0] — 2026-12-10

Re-verified against the official OpenAI Ads documentation and OpenAPI 2.3.0.

### Added
- `references/bidding-and-budgets.md`: Target CPA / Target CPC, intelligent bidding, the 2026-11-18 legacy-bid behavior, the 2027-01-01 Max Bid / Max CPC deprecation, budget and account spend-limit rules, market calibration.
- `references/measurement-and-attribution.md`: explicit attribution, click-through vs total conversions, `order_created_*` revenue, the three money units, `data_status`, retention, segment limits, reach/frequency/view time, CRM and phone-call conversion loop, LGPD.
- `references/formats-and-features.md`: inventory rules, chat-card and multi-image specs, product feeds, Sponsored Business Agents, qualified leads and lead sync, custom audiences, location/platform targeting, tracking-template precedence, Bulk API, Hotel feeds.
- `references/direct-api-recipes.md`: exact requests for every workflow step without the CLI, plus a serving-issue code → action map.
- `scripts/check_api_drift.py` and `references/api-baseline.json`: fingerprint of the official contract (operations, enums, fields, deprecations).
- New modes: `migrate-bidding` and `drift-check`.
- Offline tests (`tests/`), behavioral scenarios (`evals/evals.json`), CI, and a weekly drift-check workflow.

### Changed
- `scripts/analyze_insights.py` rewritten: current API keys (flat, prefixed, dotted), `spend_micros`, click-through conversion basis by default, `order_created_*` revenue, reach/frequency, pt-BR number parsing, no invented zeros, evidence-aware classification, per-entity period comparison with CPA decomposition, attribution mismatch warnings, contribution ROAS and break-even CPA.
- Optimization playbook: target bidding, merge-only context-hint updates, frequency-based creative fatigue.
- Campaign creation: immutable objective and event, creative limits, tracking-template precedence, location verification before activation.
- Monitoring: audit-log change attribution, snapshot retention, new alerts.
- Policy: current inventory rules, Policy Center, LGPD.
- Runtime: CLI capability gate; private account names replaced with placeholders.

### Fixed
- KPI script no longer marks campaigns "healthy / scale-candidate" from view-through conversions, missing spend, or directional evidence, and no longer reports revenue as missing for `order_created_attributed_sales`.

## [1.0.0] — 2026-12-02

Initial public release: audit, analysis, optimization, monitoring, creation, report contract, KPI script.
