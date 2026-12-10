# Bidding, targets, and budgets

Verified against the official docs and OpenAPI 2.3.0 on 2026-12-10. Re-check with
`scripts/check_api_drift.py` before relying on it.

## Contents

1. Objectives, billing, and strategies
2. Target bidding and the Max Bid retirement
3. Reading and verifying bidding_config
4. Intelligent bidding (Maximize Results)
5. Fixed bids and audience multipliers
6. Budgets and account spend limits
7. Optimization rules for targets
8. Market calibration

## 1. Objectives, billing, and strategies

| Campaign `bidding_type` | Billing (`billing_event_type`) | Strategies |
|---|---|---|
| `impressions` (Reach, CPM) | `impression` | `fixed_bid` |
| `clicks` (CPC) | `click` | `target_cpc`, `maximize_clicks`, `fixed_bid` |
| `conversions` (oCPC) | `click` (oCPM `impression` only on enabled accounts) | `target_cpa`, `maximize_conversions`, `fixed_bid` |

- oCPC optimizes toward one tracked standard event but still bills per valid click. A CPA target is an optimization input, not a price per conversion.
- The objective and the selected conversion event are immutable. CPM or CPC campaigns cannot become oCPC, and the event cannot change. A different goal means a new campaign. Design tests accordingly.
- Custom events cannot be optimization goals. Use exactly one active standard event setting connected to an active source.
- Qualified-lead and Conversations (Business Agent) campaigns require impression billing and account eligibility.

## 2. Target bidding and the Max Bid retirement

- `target_cpc` and `target_cpa` set an **average** cost goal in `target_micros` (account-currency micros). Individual clicks or conversions can cost more or less.
- Ads Manager calls these Target CPC and Target CPA. Max Bid and Max CPC fields are deprecated on **2027-01-01**. Migrate every write path before then.
- Between 2026-11-18 and 2026-12-31, on enrolled accounts, a legacy request with `max_bid_micros` — even with `strategy: "fixed_bid"` — can be saved as a target on an eligible standard ad group. Product-feed ad groups keep fixed bidding on legacy requests.
- Target bidding needs an eligible account and campaign and a daily budget, unless the account supports targets with a lifetime budget.

To set or change a target explicitly:

```json
{"bidding_config": {"billing_event_type": "click", "strategy": "target_cpa", "target_micros": 120000000}}
```

Omit `max_bid_micros` whenever `strategy` is `target_cpa` or `target_cpc`. To change only the amount, resend the current `billing_event_type`, set `strategy` to the current `target_strategy`, and send the new `target_micros`.

## 3. Reading and verifying bidding_config

After every create or update, retrieve the ad group and record what was actually saved:

- Target: `target_strategy` (`target_cpc` / `target_cpa`) and `target_micros`.
- Fixed bid: `strategy: "fixed_bid"` and `max_bid_micros`.
- Intelligent bidding: `strategy` is `maximize_clicks` or `maximize_conversions`.

Never report "bid raised to X" from the request body. Report the saved strategy and amount. If the saved strategy differs from the approved plan, stop and tell the user before further writes.

## 4. Intelligent bidding (Maximize Results)

Ads Manager now calls Maximize Results "intelligent bidding"; the API values remain `maximize_clicks` and `maximize_conversions`.

- Requires a daily campaign budget, `billing_event_type: "click"`, no `max_bid_micros`, and no audience multipliers.
- Ad-group creation with these strategies requires an `Idempotency-Key`.
- Switching from a lifetime budget requires first switching the campaign to a daily budget. Daily never goes back to lifetime.

## 5. Fixed bids and audience multipliers

- Amounts are micros: 1 currency unit = 1,000,000 micros. For CPM bidding, the API expects a bid per impression: CPM / 1,000 × 1,000,000.
- `custom_audience_bid_multipliers` work only with `fixed_bid` and only with audiences listed by `GET /custom_audiences?intended_use=bid_multiplier`. Range 0.1×–10× (`100000`–`10000000`).
- The future of multipliers after the Max Bid retirement is not documented. Treat it as an open question and verify on the account before planning around it.
- Multi-image ads require fixed bidding unless the account is also enabled for multi-image with automatic bidding.

## 6. Budgets and account spend limits

- A campaign has exactly one budget: `daily_spend_limit_micros` or `lifetime_spend_limit_micros`. Daily minimums depend on currency.
- Updating a budget replaces the amount; it does not add to it. A lifetime budget cannot go below spend to date.
- Before lowering a daily budget, check every non-archived ad group, including paused ones. Where enforced, the daily budget must cover each target and each effective fixed bid including audience adjustments.
- Account controls are independent of campaign budgets:
  - `GET /ad_account/spend_limit_windows` — date-range windows (some accounts).
  - `POST /ad_account/daily_spend_limit` — shared daily allowance for postpaid invoice accounts, resetting at account-local midnight. Self-serve keys may receive 403 "Only ad account admins…".
- Raising a campaign budget does not override an exhausted account limit.

## 7. Optimization rules for targets

- Change one target per ad group per review window. Default step 10–20%, smaller for high spend.
- A target that is too low starves delivery; a target above break-even buys unprofitable volume. Anchor CPA targets on break-even CPA from `analysis-framework.md`, never on platform averages.
- After changing a strategy or target, treat the following days as a learning window. The platform does not publish a learning-period length; do not invent one. Default to at least 72 hours and one complete attribution cycle before judging.
- `bid_too_low` is guidance, not a serving restriction. It is not raised for inactive ad groups or within 24 hours of an ad-group update, so its absence is not proof of competitiveness.
- Fixed bid versus target versus intelligent bidding is a structural experiment. Do not run two strategies in the same ad group and do not compare them on different budgets.

## 8. Market calibration

OpenAI's published click-bid guidance is calibrated to the US market. Field reports from the reference CLI found that cheaper markets deliver at materially lower bids, while a bid far too low practically stops delivery. For BRL and other non-USD accounts, start from the account's own break-even economics, check impressions after 48 hours, and raise only when delivery is thin and economics allow it.
