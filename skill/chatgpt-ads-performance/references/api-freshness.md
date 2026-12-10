# API freshness and compatibility

## Contents

1. Authoritative sources
2. Freshness gate
3. Known 2026 changes and dated deadlines
4. Drift handling
5. Repository maintenance

## 1. Authoritative sources

Use official sources:

- https://developers.openai.com/ads
- https://developers.openai.com/ads/api-overview
- https://developers.openai.com/ads/api-quickstart
- https://developers.openai.com/ads/api-reference/authentication
- https://developers.openai.com/ads/openapi.json
- https://developers.openai.com/ads/reporting
- https://developers.openai.com/ads/troubleshooting
- https://openai.com/policies/ad-policies/
- https://developers.openai.com/ads/llms-full.txt (single-file docs; every page also has a `.md` twin)

Do not use third-party blog posts as endpoint authority.

The optional CLI source is https://github.com/faborsky/chatgpt-ads-app. Treat its README, releases, and command behavior as authority only for that third-party program, never for the official API contract.

## 2. Freshness gate

At the first session for an account, after a CLI update, after an unknown validation error, or when local documentation is more than seven days behind:

1. run `python3 scripts/check_api_drift.py`. It fingerprints the official OpenAPI spec (operations, enums, schema fields, deprecated fields) and the docs' deprecation notes, then diffs them with `references/api-baseline.json`. Exit 1 means drift: read the affected pages before any write that touches them. Exit 2 means the contract could not be fetched: continue read-only and say freshness was not verified.
2. read the official API changelog — but do not rely on it alone: target bidding (2026-11-18) and reach metrics (2026-11) shipped without changelog entries, and the spec version stayed 2.3.0 while its content changed
3. when using the optional CLI, compare the current OpenAPI specification with the CLI version and command map
4. check the relevant endpoint page
5. check current policy before creative writes
6. record the verification date

If official docs cannot be reached, continue read-only with established endpoints and warn that feature freshness was not verified. Do not use a new or changed write contract from memory.

## 3. Known 2026 changes and dated deadlines

Validate against current docs; last verified 2026-12-10 (OpenAPI 2.3.0):

- 2026-08-17: deprecated `attributed_sales_*` and `roas` scheduled for removal; use `order_created_attributed_sales` and `order_created_roas`
- 2026-08-25: custom audience add/remove/replace/merge, automatic identifier matching, small exclusion-only audiences
- 2026-09-09: daily account spending limit for postpaid accounts
- 2026-09-10: granular web platforms `desktop_web`, `ios_web`, `android_web`
- 2026-09-30: selectable click/view attribution windows and time basis on all four Insights endpoints; `conversions` now include one-day view-through by default
- 2026-10-26: enabled accounts can create ads with 4–6 square images using `creative.file_ids`
- 2026-11-05: deadline to migrate product-feed tracking from legacy ordering
- 2026-11-12: Ads Manager renames Maximize Results to "intelligent bidding"; Target CPA / Target CPC for new campaigns
- 2026-11-18 to 2026-12-31: legacy `max_bid_micros` requests can be saved as targets on enrolled accounts, even with `fixed_bid`
- 2026-11-20: ad policies revised; Policy Center gives more context on rejections
- 2026-11-25: reach, frequency, click reach, unique CTR/CPC, cost per 1,000 reached in Ads Manager and API; Business Agents available outside the US; "Learn more" CTA on single-image ads
- **2027-01-01: Max Bid and Max CPC deprecated** — every bidding write must use `target_micros` or intelligent bidding

Also available and feature-gated: Audit Logs, Bulk API (limited preview, not in the OpenAPI spec), product feeds and Delta Feeds, Sponsored Business Agents and `agent_insights`, qualified-lead campaigns with lead sync, landing-page crawler evidence, Hotel feeds (limited beta), partner eligibility sandbox. Feature-detect before use.

Do not assume the OpenAPI version number changes whenever the schema changes.

## 4. Drift handling

When CLI and official docs differ:

- read operations: use a documented CLI or raw GET only after confirming the endpoint
- writes: stop and show the incompatibility
- do not silently omit an unsupported field
- do not emulate a missing feature with a guessed request
- use raw write only after showing the exact official schema, dry-run equivalent, risk, and receiving explicit approval
- open an issue or prepare an implementation patch when the user requests code changes

If a report omits explicit attribution settings, label it legacy/default and do not compare it with a differently configured report.

## 5. Repository maintenance

For every API update:

1. run `scripts/check_api_drift.py`, review the diff, and refresh the baseline with `--write-baseline` only after the references are updated
2. update CLI endpoint support
3. update command and flag documentation
4. update this skill and affected references
5. update examples
6. add or update offline tests
7. run documentation consistency checks
8. record live-verified versus documentation-only behavior

Run `python3 -m unittest discover -s tests` from the repository root. Behavioral scenarios live in `evals/evals.json`.

Mechanical consistency does not replace behavioral skill evaluation. Test at least:

- broken measurement audit
- low-volume campaign with insufficient data
- profitable but delivery-constrained campaign
- high-spend campaign above target CPA
- rejected creative
- campaign creation with a stale API feature
- multiple accounts with ambiguous project mapping
- view-through-heavy campaign that looks healthy on total conversions
- bid change on an account enrolled in target bidding
- context-hint addition that must not wipe the existing list
