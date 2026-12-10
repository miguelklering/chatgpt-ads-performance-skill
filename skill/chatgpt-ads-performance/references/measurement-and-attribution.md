# Measurement, attribution, and reporting semantics

Verified against the official docs and OpenAPI 2.3.0 on 2026-12-10.

## Contents

1. Attribution settings
2. Which conversion number to use
3. Revenue and ROAS fields
4. Three money units
5. Freshness, `data_status`, and retention
6. Segment limits
7. Audience and attention metrics
8. Conversion setup checklist
9. Closing the loop with CRM and calls
10. Privacy and consent (including LGPD)

## 1. Attribution settings

Since 2026-09-30 all four GET Insights endpoints accept:

- `attribution_window_days`: 7, 14, or 30 (click)
- `view_through_attribution_window_days`: 0 (exclude views) or 1
- `attribution_time_basis`: `ad_event_time` or `conversion_time`

With any explicit setting, omitted ones default to 30-day click, 1-day view, ad-event time. With
none, counts follow the account's default reporting policy. Always send all three explicitly and
record them in the report. Reports with different settings are not comparable.

When a conversion qualifies for both click and view attribution, the click wins.
`conversion_time` has limited coverage for non-goal events.

## 2. Which conversion number to use

| Field | Meaning | Use for |
|---|---|---|
| `conversions` | Goal conversions from clicks **plus** views within the windows | Total-impact reporting, labeled as such |
| `click_through_conversions` | Click-attributed goal conversions | CPA decisions, bidding, scaling, creative tests |
| `view_through_conversions` | View-attributed goal conversions | Upper-funnel signal; never as click evidence |
| `post_click_cvr` | Click-through conversions / clicks | CVR decisions |
| `cpa` (API) | Spend / `conversions` (includes views) | Do not compare with a click-based target |

Default decision basis in this skill: click-through. `scripts/analyze_insights.py` uses it unless
`--conversion-basis total` is passed. Flag entities where view-through is the majority of conversions.

## 3. Revenue and ROAS fields

- Use `order_created_attributed_sales`, `order_created_attributed_sales_currency`, and `order_created_roas`.
- `attributed_sales_amount`, `attributed_sales_count`, `attributed_sales_currency`, and `roas` were deprecated with removal scheduled for 2026-08-17. Treat their presence as a stale integration.
- `order_created_roas` counts only `order_created`. Subscription businesses (SaaS, cloud PBX, telecom plans) must take `subscription_created` and `trial_started` value from `POST /conversions/insights` with `include=["attributed_events"]` (fields `attributed_event_value_amount`, `attributed_event_value_currency`).
- `null` means unavailable or not computable — for example one attributed order without a normalizable value — not zero.

## 4. Three money units

| Context | Unit | Example (BRL 89.00) |
|---|---|---|
| Budgets, bids, targets, spend limits, `spend_micros` | micros (×1,000,000) | `89000000` |
| Pixel / Conversions API event `amount` | ISO 4217 minor unit | `8900` |
| Insights `spend`, `cpc`, `cpm`, attributed sales | major unit | `89.00` |

A wrong unit produces 100× or 1,000,000× errors. Check one known order end to end before trusting ROAS.

## 5. Freshness, `data_status`, and retention

- Impressions, clicks, CTR: minutes, may still change.
- Spend, CPC, CPM: finalized later. Use the returned CPC/CPM for recent windows instead of dividing latest spend by latest clicks.
- Conversions and sales: daily processing; allow at least one day. Current account-local day attribution is preliminary.
- Request `data_status` and exclude non-final days from decisions.
- Retention: hourly delivery ~30 days; product reporting ~30 days; other delivery 365 days; conversion endpoint daily up to 365 days per request. Persist monitoring snapshots — history disappears.

## 6. Segment limits

- One segment per request: product, country, device, or platform (enabled accounts).
- Platform segments carry delivery metrics only — **no conversions**. Judge platform economics with UTMs plus external analytics.
- Conversion breakdowns exist only for `device` and `country` (POST /conversions/insights).
- There is no prompt, query, or conversation report. Never claim to know which conversations triggered an ad.

## 7. Audience and attention metrics

Available in Insights since late November 2026: `reach`, `impression_reach`, `frequency`,
`click_reach`, `click_frequency`, `total_reach`, `total_frequency`, `unique_ctr`, `unique_cpc`,
`cost_per_1000_reached`, and `avg_measured_ad_view_time_seconds` with `ad_view_time_status`.

- Reach is deduplicated: never sum it across days, ads, or segments.
- Creative fatigue becomes testable: rising frequency with falling unique CTR, under stable targeting and bids, over comparable windows.
- View time counts foreground time with at least 50% of the ad visible before a click; it is sampled and weighted. Use it to compare creatives, not as an outcome.

## 8. Conversion setup checklist

1. Source exists (`GET /conversions/pixels`); event settings point to the right `source_ids` (not raw Pixel IDs).
2. One standard event per business outcome: `order_created`, `lead_created`, `appointment_scheduled`, `registration_completed`, `subscription_created`, `trial_started`, `checkout_started`, `items_added`, `contents_viewed`, `page_viewed`; app events `app_installed` / `app_opened` only via Conversions API with `action_source: "mobile_app"`.
3. Every analyzed campaign links the right event setting; conversion campaigns use exactly one standard event.
4. Browser and server events share the same event `id` for deduplication.
5. `oppref` survives redirects and is passed server-side; the Pixel browser reference can be sent as `events[].user.obref`.
6. Advanced matching where consented: email, phone, first/last name, region, postal code (hashed where required); Android GAID supported, IDFA not.
7. Test with `validate_only: true` and `GET /conversions/events` (≈15-minute sample, `test_events` filter). Pages without JavaScript can use the image tag (no user object).
8. Multiple advertisers' pixels on one site: send to a specific pixel instead of all.
9. Amounts in minor units with currency (section 4).

## 9. Closing the loop with CRM and calls

Optimize to the deepest reliable event. For lead generation:

- Send downstream outcomes (qualified lead, opportunity, closed sale) through the Conversions API with `action_source` set to `offline`, `phone_call`, `email`, or `physical_store` as appropriate, carrying the same identifiers captured at the click (`oppref`, `obref`, or consented email/phone).
- For businesses that run their own telephony, calls that start from an ad landing page can be reported as `phone_call` events when the call is tied back to a click identifier.
- Lead-form campaigns (`qualified_leads` mode, eligibility-gated) deliver leads by webhook (`/lead_sync_subscriptions`, HTTPS destination, `whsec_` signing secret). Verify signatures and route leads into the CRM within minutes.
- Report cost per stage (lead, MQL, SQL, customer) only when CRM data exists.

## 10. Privacy and consent (including LGPD)

- Configure the Pixel consent control and CSP before launch.
- Brazil: under the LGPD, record the legal basis and consent for Pixel identifiers and advanced matching, and for any customer list uploaded as a custom audience. Honor revocation by removing members.
- EEA and Switzerland: personalized ads are not available; custom audiences cannot be used for those targets.
- `opt_out: true` on an event excludes it from future user-level personalization.
- Never put personal data in URL parameters, logs, or committed files.
