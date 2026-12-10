# Runtime setup and direct API fallback

## Contents

1. Runtime choices
2. Install the optional CLI
3. Configure the API key
4. Verify access
5. Use the official API directly
6. Safety and troubleshooting

## 1. Runtime choices

This skill supports two runtimes:

1. **Optional CLI:** `chatgpt-ads-app`, an independent third-party project by Jindřich Fáborský. Source: https://github.com/faborsky/chatgpt-ads-app
2. **Direct API:** the official OpenAI Advertiser API. Documentation: https://developers.openai.com/ads/api-overview

The CLI is not bundled with this skill and is not an official OpenAI package. It adds convenience commands, JSON output, dry-runs, idempotency state, rate-budget handling, and multi-account safeguards. Direct API mode removes the CLI dependency but must implement those safeguards explicitly.

Prefer an existing, current CLI installation. If none exists, use direct API mode for documented operations unless the user specifically asks to install the CLI or the task depends on a CLI-only convenience workflow.

### CLI capability gate

"Current" means the installed CLI supports what the task needs. Check its version and README before use. As of 2026-12-10 the latest upstream release is v1.5.0 (2026-09-24), which predates:

- explicit attribution parameters on Insights (2026-09-30) — its reports use the account's default attribution
- multi-image ads (2026-10-26)
- Target CPC / Target CPA (`target_micros`, 2026-11-18) and the 2027-01-01 Max Bid retirement
- reach, frequency, and view-time metrics (2026-11)

Until the CLI supports them, use direct API mode (`direct-api-recipes.md`) for performance reports that compare periods or judge CPA, and for every bidding write. The CLI remains useful for account reads, serving and review summaries, and plan-based creation with fixed structures. Label any CLI-sourced conversion figure "default attribution".

## 2. Install the optional CLI

Requirements: Git, Python 3.9 or newer, an OpenAI Ads account, and an Advertiser API key.

Linux, macOS, WSL, or Git Bash:

```bash
git clone https://github.com/faborsky/chatgpt-ads-app.git
cd chatgpt-ads-app
./setup.sh
# Edit .env and add OPENAI_ADS_API_KEY. Do not paste the key into chat.
./run.sh account
```

Windows PowerShell:

```powershell
git clone https://github.com/faborsky/chatgpt-ads-app.git
Set-Location chatgpt-ads-app
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add OPENAI_ADS_API_KEY. Do not paste the key into chat.
.venv\Scripts\python.exe chatgpt_ads_cli.py account
```

For reproducible production use, pin a reviewed release or commit instead of silently following future changes on `main`. Re-read the upstream README and changelog after updating.

Set one of these so the skill can locate the checkout:

```bash
export CHATGPT_ADS_APP_DIR=/absolute/path/to/chatgpt-ads-app
```

Or record the absolute path in private project configuration. Do not commit machine-specific paths or credentials to the public skill repository.

## 3. Configure the API key

Create the key in OpenAI Ads Manager under **Settings -> API keys**. An Advertiser API key is scoped to an ad account. It is different from a general OpenAI Platform API key.

Single account in the CLI `.env`:

```dotenv
OPENAI_ADS_API_KEY=replace_with_your_ads_key
```

Multiple accounts:

```dotenv
OPENAI_ADS_API_KEY_BRAND_A=replace_with_account_key
OPENAI_ADS_API_KEY_BRAND_B=replace_with_account_key
OPENAI_ADS_DEFAULT_ACCOUNT=brand_a
```

Use `--account <name>` on CLI calls when more than one key exists. Before a write, retrieve the account and confirm its name, currency, and timezone.

Keep `.env` out of version control and restrict its permissions where supported:

```bash
chmod 600 .env
```

## 4. Verify access

CLI smoke test:

```bash
"$CHATGPT_ADS_APP_DIR/run.sh" account
```

Direct API smoke test:

```bash
curl -sS "https://api.ads.openai.com/v1/ad_account" \
  -H "Authorization: Bearer $OPENAI_ADS_API_KEY" \
  -H "Accept: application/json"
```

Confirm that the response contains the expected account ID, name, currency, timezone, status, and review state. Never print, log, or commit the key.

## 5. Use the official API directly

Official base URL:

```text
https://api.ads.openai.com/v1
```

Authentication header:

```text
Authorization: Bearer $OPENAI_ADS_API_KEY
```

Use current official endpoint documentation and the OpenAPI specification. Start with `GET /ad_account`, then retrieve the resources and Insights endpoints required by the task. Feed exported JSON or CSV into `scripts/analyze_insights.py` for deterministic KPI calculation.

Direct mode rules:

- begin with GET requests
- preserve explicit attribution windows, time basis, timezone, filters, and pagination
- respect account- and IP-based rate limits
- use `Idempotency-Key` on supported create requests
- create campaign objects as `paused` even if an official quickstart shows `active`
- show the exact method, URL, query, and JSON body before every write
- obtain explicit approval immediately before the write
- verify through a follow-up GET and use `GET /audit_logs` for change history
- for list fields (`context_hints`, `creative.file_ids`), send the complete merged list: updates replace
- never translate an undocumented CLI flag into a guessed API field

CLI convenience workflows are not API endpoints. `direct-api-recipes.md` has the exact request sequences. In direct mode:

- `pulse` becomes a sequence of account, campaign, review/serving, Insights, and conversion reads
- `conversion-check` becomes explicit pixel/CAPI/event-setting and campaign-linkage reads
- `plan-apply` becomes a reviewed sequence of campaign, ad-group, upload, and ad requests with separate idempotency keys and saved returned IDs

## 6. Safety and troubleshooting

- `401`: verify that the variable contains an Ads API key and that the `Bearer` header is present.
- `403`: verify account role and feature permission; some billing or partner features are gated.
- `404`: confirm the path and whether the account is enabled for the feature. Do not assume every 404 means a missing object.
- `429`: slow down and honor retry guidance. Do not retry writes without the same idempotency key.
- Schema or validation error: re-read the current endpoint documentation and OpenAPI schema before changing the request.

When the CLI and official API disagree, the official documentation and OpenAPI schema control. Continue read-only when possible and stop before writes until the incompatibility is resolved.
