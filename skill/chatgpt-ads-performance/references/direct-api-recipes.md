# Direct API recipes

Exact read sequences for running every skill workflow without the optional CLI.
Base URL `https://api.ads.openai.com/v1`, header `Authorization: Bearer $OPENAI_ADS_API_KEY`.
Partner keys add `OpenAI-Ad-Account: <id>`. Use `curl -G` with `--data-urlencode` for
array and JSON-encoded parameters. Page with `after=<last_id>` until `has_more` is false.

Rate limits apply per ad account and per IP: 600 requests/minute per endpoint, 1,200/minute
overall; bulk job creation 10 requests per 10 seconds. Run calls sequentially.

## Contents

1. Account and delivery health (replaces `pulse`, `ad-review`, `spend-limits`)
2. Measurement integrity (replaces `conversion-check`)
3. Comparable performance data
4. Landing and review diagnostics (replaces `landing-check`)
5. Change history
6. Writes (replaces `plan-apply`)
7. Serving-issue code map

## 1. Account and delivery health

```bash
curl -G "$BASE/ad_account" -H "$AUTH"                                   # currency_code, timezone, status, review, account_integrity_review
curl -G "$BASE/ad_account/spend_limit_windows" -H "$AUTH"               # windows + daily limit (403/404 = unavailable for this key)
curl -G "$BASE/campaigns" -H "$AUTH" --data-urlencode 'include[]=serving_issues' --data-urlencode 'limit=100'
curl -G "$BASE/ad_groups" -H "$AUTH" --data-urlencode "campaign_id=$CMPN" \
     --data-urlencode 'include[]=serving_issues' --data-urlencode 'include[]=bid_too_low'
curl -G "$BASE/ads" -H "$AUTH" --data-urlencode "ad_group_id=$ADGRP" --data-urlencode 'include[]=serving_issues'
```

Check `campaign.targeting` (locations, excluded_locations, platforms, audiences), `budget`,
`start_time`/`end_time`, `bidding_config` (see `bidding-and-budgets.md`), each ad's `status`,
`review_status`, `review`, and any appeal or `review_resume_confirmation` (system-paused
campaign awaiting confirmation). An empty `serving_issues` array is not a promise of impressions.

## 2. Measurement integrity

```bash
curl -G "$BASE/conversions/pixels" -H "$AUTH"
curl -G "$BASE/conversions/event_settings" -H "$AUTH"       # event_type, attribution_window_days, sources, linked campaigns
curl -G "$BASE/conversions/events" -H "$AUTH" --data-urlencode "pid=$PIXEL_ID" --data-urlencode 'limit=50'
#  -> a sample of roughly the last 15 minutes only. Browser events: pixel_sdk; server events: server_to_server.
#  -> test traffic: test_events=only|include|exclude, test_session_id=<id>
```

Then `POST /conversions/insights` with explicit settings and `include=["attributed_events"]` to
see every attributed standard and custom event with value and currency (see section 3).
Server payloads can be validated without saving by sending `"validate_only": true` to the
Conversions API.

## 3. Comparable performance data

Always send explicit attribution, an inclusive full-day `date_range` ending yesterday, and the
account timezone. Request click-through conversions separately.

```bash
curl -G "$BASE/ad_account/insights" -H "$AUTH" \
  --data-urlencode 'aggregation_level=campaign' \
  --data-urlencode 'time_granularity=daily' \
  --data-urlencode 'attribution_window_days=30' \
  --data-urlencode 'view_through_attribution_window_days=1' \
  --data-urlencode 'attribution_time_basis=ad_event_time' \
  --data-urlencode 'time_ranges[]={"type":"date_range","since":"2026-11-01","until":"2026-11-30"}' \
  --data-urlencode 'fields[]=campaign_id' --data-urlencode 'fields[]=campaign_name' \
  --data-urlencode 'fields[]=readable_time' --data-urlencode 'fields[]=data_status' \
  --data-urlencode 'fields[]=impressions' --data-urlencode 'fields[]=clicks' \
  --data-urlencode 'fields[]=spend' --data-urlencode 'fields[]=cpc' --data-urlencode 'fields[]=cpm' \
  --data-urlencode 'fields[]=conversions' --data-urlencode 'fields[]=click_through_conversions' \
  --data-urlencode 'fields[]=view_through_conversions' --data-urlencode 'fields[]=post_click_cvr' \
  --data-urlencode 'fields[]=order_created_attributed_sales' --data-urlencode 'fields[]=order_created_roas' \
  --data-urlencode 'limit=2000'
```

- Add `fields[]=reach`, `frequency`, `click_reach`, `unique_ctr`, `unique_cpc`, `cost_per_1000_reached`,
  `avg_measured_ad_view_time_seconds` for audience and attention analysis. Reach is not additive across rows or days.
- `includes[]=zero_impression_items` (unsegmented only) lists entities that did not deliver.
- One segment per request: `segments[]=country|device|platform|product`. Platform segments carry
  delivery metrics only, not conversions. Request segment-prefixed fields such as `country.clicks`.
- `reporting_timezone=UTC` with UTC-midnight bounds reconciles spend with invoices.
- Retention: hourly and product reporting about 30 days; other delivery reporting 365 days.

Dedicated conversion totals (match dates, entities and windows with delivery reports):

```bash
curl -X POST "$BASE/conversions/insights" -H "$AUTH" -H 'Content-Type: application/json' -d '{
  "aggregation_level": "campaign", "group_by_entity": true, "entity_ids": ["cmpn_123"],
  "time_granularity": "none",
  "time_ranges": ["{\"type\":\"date_range\",\"since\":\"2026-11-01\",\"until\":\"2026-11-30\"}"],
  "attribution_window_days": 30, "view_through_attribution_window_days": 1,
  "attribution_time_basis": "ad_event_time",
  "include": ["attributed_events"], "breakdown": "device"
}'
```

`group_by_entity: true` requires `entity_ids`; use `false` for one account-level row.
Breakdowns: `device` or `country`.

## 4. Landing and review diagnostics

```bash
curl -G "$BASE/ads/$AD/landing_page_crawl" -H "$AUTH"   # status, final_url, failure_code, robots_txt_allowed, user_agent, screenshot_url
curl -X POST "$BASE/ads/$AD/preview" -H "$AUTH"           # appearance only; not serving eligibility
```

Review reason codes to map: `crawl_failed`, `crawler_bot_blocked`, `crawler_captcha`,
`crawler_login_required`, `crawler_4xx/5xx`, `robots_txt`, `unsupported_content_type`,
`landing_page_unusable`, `landing_page_image_processing_failed`, `missing_favicon`.
Also test the URL yourself for HTTPS, a 200 response, redirects that preserve `oppref` and UTMs,
and mobile rendering.

## 5. Change history

```bash
curl -G "$BASE/audit_logs" -H "$AUTH" --data-urlencode "campaign_id=$CMPN" \
     --data-urlencode "start_time=$UNIX_START" --data-urlencode "end_time=$UNIX_END" --data-urlencode 'limit=100'
```

Requires an Ads API key (not OAuth). Use `actor_id` to separate changes by people, integrations,
and automation. Correlate performance shifts with the timestamps found here before attributing
causes.

## 6. Writes

- Show method, URL, and full JSON body; get explicit approval; send one operation; re-read the
  detail endpoint (reads are eventually consistent — retry the read, never the write).
- Supported creates accept `Idempotency-Key`. Retry an uncertain create with the same key and body.
- Creates: `POST /campaigns` → `POST /ad_groups` → `POST /upload` (images) → `POST /ads`, all `status: "paused"`.
- Updates use `POST /<resource>/{id}`; state changes use `/activate`, `/pause`, `/archive`.
- `context_hints` and `creative.file_ids` updates **replace** the whole list: GET, merge, send the
  complete list, GET again.
- Bulk API (limited preview, not in the OpenAPI spec): `POST /bulk_mutation_jobs` with
  `"validate_only": true` is the closest official dry run (it does not check image fetching or
  write-time limits). Up to 1,000 operations; inputs differ from single-resource bodies. A 404
  means the account is not enabled.

## 7. Serving-issue code map

| Code | Action |
|---|---|
| `ad_account_suspended`, `ad_account_brand_review_rejected/escalated_review` | Stop; account-level escalation, no media changes |
| `ad_account_brand_review_in_progress` | Wait; do not recreate objects |
| `ad_account_brand_review_missing_favicon`, `missing_favicon` | Upload an account favicon |
| `ad_account_payment_method_missing_or_unauthorized`, `ad_account_threshold_payment_failed` | Billing owner fixes payment |
| `ad_account_persona_verification_not_approved` / `_step_up_required` | Advertiser completes identity verification in Ads Manager |
| `campaign_not_active`, `ad_group_not_active`, `ad_not_active`, `campaign_not_started`, `campaign_ended` | Expected states; report only if unintended |
| `campaign_budget_exhausted`, `ad_account_budget_exhausted` | Pacing decision; check account limits separately |
| `review_not_approved`, `partial_serving_review_not_approved` | Read review reason; fix creative or landing; consider appeal |
| `ad_in_review`, `partial_serving_ad_in_review` | Wait; avoid further creative edits (each restarts review) |
| `landing_page_crawl_issue`, `partial_serving_landing_page_crawl_issue` | Run section 4 |
| `ad_over_18_only` | Ad limited to adult inventory; expect smaller reach |
| `policy_country_targeting_blocked` / `_limited` | Category restricted in a targeted country; remove or accept limit |
| `product_feed_country_targeting_blocked` / `_limited` | Feed products not eligible for targeted countries |
| `reserved_query_params_present` | Remove reserved parameters from the destination URL |
| `title_missing`, `advertiser_name_missing`, `image_or_favicon_missing`, `target_url_invalid` | Fix creative/account fields |
| `ad_group_has_no_ads`, `ad_group_has_no_serving_ready_ads`, `campaign_has_no_serving_ready_ad_groups` | Structural gap; create or approve children |
