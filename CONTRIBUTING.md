# Contributing

Thanks for helping keep this skill accurate. ChatGPT Ads changes often, so the most valuable
contributions are verified API or policy changes.

1. Link the official source (developers.openai.com/ads, the OpenAPI spec, openai.com/policies/ad-policies, or an Ads Manager notice) and its date.
2. Run `python3 skill/chatgpt-ads-performance/scripts/check_api_drift.py` and include the relevant diff.
3. Update the affected references and SKILL.md; refresh the baseline with `--write-baseline` only after the references reflect the change.
4. Add or update tests in `tests/` and scenarios in `evals/evals.json`.
5. Run `python3 -m unittest discover -s tests`.
6. Never commit API keys, account or campaign IDs, pixel IDs, or personal data.

Keep `SKILL.md` lean: put detail in `references/` and link it from the progressive-loading list.
