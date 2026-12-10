# Formats, campaign modes, and audience features

Verified on 2026-12-10. Many features are account-gated: feature-detect (a 403/404 usually means
"not enabled", not "broken") and never emulate a missing feature with a guessed request.

## Contents

1. Where ads appear and who sees them
2. Standard chat-card ads
3. Multi-image ads
4. Product-feed campaigns
5. Sponsored Business Agents (Conversations)
6. Qualified leads and lead sync
7. Custom audiences
8. Location and platform targeting
9. Tracking parameters
10. Bulk API
11. Hotel feeds (limited beta)

## 1. Where ads appear and who sees them

- Ads appear below ChatGPT responses, clearly labeled and separate from the answer; ads do not influence answers. OpenAI is testing larger images, wider cards, and a multi-image format during image generation.
- Eligible inventory: logged-in Free and Go users and logged-out experiences. Plus, Pro, Business, Enterprise, and Edu accounts see no ads. Accounts identified as under 18 see no ads.
- No ads near sensitive or regulated topics such as personal health, mental health, or politics, nor in brand-unsafe or vulnerable contexts. Context hints aimed at those topics cannot buy that inventory.
- Users can turn off ads personalization; contextual ads from the current chat still apply.
- Selection uses expected relevance and outcomes. Context hints, creative, landing page, and conversion signal all feed relevance.

## 2. Standard chat-card ads

- `creative.type: "chat_card"`; title 3–50 characters; body up to 100; HTTPS/HTTP destination up to 2,048 characters reachable by OpenAI's ad crawler.
- Image: JPEG, PNG, or WebP, at least 640×640, uploaded via `POST /upload` (file or `image_url`). Optional `image_crop` (normalized square) for single-image ads.
- Single-image ads show a default "Learn more" call to action that opens the landing page.
- Short copy reads best in the small placement; the reference CLI recommends roughly 16 characters of title and 32 of body as a working target, within the hard limits.
- `enable_dynamic_creative` exists on campaigns and ad groups, and the account flag `creative_optimization_opt_in` controls creative enhancements. Record both in the baseline because they change what is actually shown.
- Every creative edit creates a new submitted version and restarts review. Batch creative edits; never edit an ad that is in review unless necessary.
- An ad cannot move to another ad group.

## 3. Multi-image ads

- 4–6 distinct square images in `creative.file_ids`, one shared title, body, and destination. Do not send `file_id`, `image_crop`, `price`, or `business_agent_id` with it.
- Account-gated; standard Reach, Clicks, or Conversions campaigns; fixed bidding unless the account is enabled for multi-image with automatic bidding.
- Updating `file_ids` replaces the full ordered list. A single-image ad cannot be converted; create a new ad.
- The test isolates the visual sequence, not the message.

## 4. Product-feed campaigns

- Campaign `mode: "product_feed"` with a `product_feed_id` owned by the account; ads use `creative.type: "product_ad_template"`, which fills title, price, image, and URL from the feed.
- Ad groups inherit the feed; `product_set.filters` narrows products (multiple conditions on the same field are allowed). Confirm filters select ads-eligible products.
- Feeds ingest by upload or SFTP; monitor `GET /feeds/uploads` diagnostics (`missing_required_column`, `invalid_value`, `unsupported_file_type`, `invalid_sftp_directory_layout`).
- Keep price and availability fresh with the Delta Feeds API (`PATCH /feeds/{id}/products`). A stale price is both a policy and a conversion risk.
- Product reporting: `segments[]=product`, `includes[]=zero_impression_products` (enabled accounts) to find products that never serve; carousel product-card impressions and clicks are interaction metrics, not billable events. Product reporting history is ~30 days.
- Ad groups can hide sale prices after a promotion ends.
- Geography: the docs state country-level targeting for new product-feed campaigns; a November 2026 Ads Manager update announced regions and markets within a country. Feature-detect.
- Product-feed oCPC is in open beta. Legacy `max_bid_micros` on product-feed ad groups stays fixed; use explicit target fields to switch.

## 5. Sponsored Business Agents (Conversations)

- A user who sees an ad can open a separate, labeled conversation with the advertiser's agent. Campaign `mode: "business_agent"` with `business_agent_id`; eligibility-gated, impression billing.
- Available outside the US since late November 2026 for eligible ecommerce and online-service businesses; agents are created and published in the ChatGPT Business Hub.
- `GET /ad_account/agent_insights?window_days=1|7|14|30` returns observed conversations, user turns, average turns, and return visits for the published agent. It is partial captured traffic in UTC, **not** ad-attributed. Use campaign Insights for attributed performance; never add agent conversations to conversions.

## 6. Qualified leads and lead sync

- Campaign `mode: "qualified_leads"` (eligibility-gated, impression billing) collects lead-form responses inside ChatGPT.
- `POST /lead_sync_subscriptions` with an HTTPS `destination_url` and a `whsec_` signing secret pushes each lead (form ID, revision, answers, campaign/ad IDs). Verify signatures, deduplicate by `lead_id`, store in the CRM, and send qualified outcomes back as conversions.
- Lead-form management endpoints were withdrawn from the public spec; manage forms in Ads Manager unless the account has API access.

## 7. Custom audiences

- Not supported for campaigns targeting the EEA or Switzerland.
- Identifiers: `email`, `phone`, `email_sha256`, `phone_number_sha256`, `gaid`; automatic identifier matching available. Files go through `POST /uploads` (not `/upload`).
- Eligibility depends on use: `GET /custom_audiences?intended_use=inclusion|exclusion|bid_multiplier`. `ready` status alone does not prove inclusion size eligibility. Small and empty audiences can be exclusion-only.
- Membership: `add`, `remove`, `replace`, `merge`; operations are asynchronous — poll, resume, or cancel. Changes that shrink an included population below the minimum are rejected. `409 custom_audience_mutation_conflict` means a targeting update was not applied; wait and retry.
- High-value uses: exclude existing customers from acquisition campaigns; include or up-weight high-LTV lookalike lists only where bid multipliers are supported (fixed bid only).
- First-party data with documented consent only. Never brokered or scraped lists.

## 8. Location and platform targeting

- Locations: `GET /geo_lookup/search?q=` returns country, region, and market IDs; use `targeting.locations.include` and `excluded_locations`. Without location targeting a campaign can target all available locations.
- Field note from the reference CLI: campaigns auto-generated in Ads Manager defaulted to the United States. Verify the saved locations of every campaign before activation.
- Platforms: `ios_app`, `android_app`, `web`, or granular `desktop_web`, `ios_web`, `android_web`. On update, omission preserves; `null` clears; an empty list is invalid.
- Policy can block or limit categories per country (`policy_country_targeting_*` serving codes).

## 9. Tracking parameters

- `landing_page_configuration.query_string_template` exists on account, campaign, ad group, and ad. Templates **combine**; for duplicate keys the more specific level wins: Feed < Account < Campaign < Ad group < Ad.
- Macros include `{campaign_id}`, `{ad_id}`, and `{oppref}`. Keep `utm_content` unique per experimental cell.
- Product feeds on legacy ordering (feed URL wins) had to migrate by 2026-11-05; confirm the account uses the new ordering.
- `reserved_query_params_present` blocks serving: remove reserved keys from destinations.

## 10. Bulk API

- Limited preview, enabled per account, not in the OpenAPI spec. `POST /bulk_mutation_jobs`, up to 1,000 operations, 16 MiB, `validate_only`, `partial_failure`, per-operation `idempotency_key`.
- Bulk inputs differ from single-resource bodies (for example `max_budget_micros`, `budget_type`, `source_image_url`, `exclusion_hints`). Do not mix shapes.
- `validate_only` does not verify update targets, image fetching, entity limits, or write-time errors.
- Account limits: 5,000 non-archived campaigns, 5,000 ad groups, 5,000 active or paused ads (self-serve).

## 11. Hotel feeds (limited beta)

Hotel property feeds, `GET /ad_account/hotel_insights` and `/timeseries`, and `segments[]=hotel` exist for enrolled accounts. Hotel impressions and clicks combine settled and estimated data; spend and cost rates are settled-only; property conversions are unsupported. Inspect the coverage block before interpreting results.
