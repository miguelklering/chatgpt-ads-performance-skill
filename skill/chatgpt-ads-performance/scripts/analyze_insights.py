#!/usr/bin/env python3
"""Calculate and classify ChatGPT Ads (OpenAI Advertiser API) insight metrics.

Accepts JSON (a list, or an object with data/results/rows/items) or CSV exports.

Design rules:
- Never invent a metric. A field that is absent stays unavailable ("—"), not zero.
- Understand the current API shapes: flat keys (campaign_id), entity/segment
  prefixed metric keys (campaign_impressions, country_spend), dotted keys
  (campaign.impressions), spend in major units or spend_micros,
  order_created_attributed_sales / order_created_roas, and the click/view split
  of conversions.
- Decide on click-through conversions by default. Total `conversions` in
  Insights include one-day view-through conversions unless views are excluded.
- Parse pt-BR / European number formatting ("1.234,56").
- Classify with evidence: "healthy" and "inefficient" require decision-ready data.
- Compare against a prior period per entity and decompose CPA changes into
  CPC and CVR effects.

Python 3.10+; standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable, Optional

ENTITY_PREFIXES = (
    "ad_account_",
    "campaign_",
    "ad_group_",
    "ad_",
    "product_",
    "country_",
    "device_",
    "platform_",
)

ALIASES: dict[str, tuple[str, ...]] = {
    "impressions": ("impressions",),
    "clicks": ("clicks",),
    "spend": ("spend", "amount_spent", "cost"),
    "spend_micros": ("spend_micros",),
    "conversions_total": ("conversions",),
    "conversions_click": ("click_through_conversions",),
    "conversions_view": ("view_through_conversions",),
    "revenue": (
        "order_created_attributed_sales",
        "attributed_sales_amount",  # deprecated API field
        "revenue",
        "conversion_value",
        "purchase_value",
        "attributed_revenue",
    ),
    "reach": ("reach",),
    "click_reach": ("click_reach",),
    "frequency": ("frequency",),
    "unique_ctr": ("unique_ctr",),
    "view_time": ("avg_measured_ad_view_time_seconds",),
}
ADDITIVE = (
    "impressions",
    "clicks",
    "spend",
    "conversions_total",
    "conversions_click",
    "conversions_view",
    "revenue",
)
NON_ADDITIVE = ("reach", "click_reach", "frequency", "unique_ctr", "view_time")
CURRENCY_KEYS = ("order_created_attributed_sales_currency", "attributed_sales_currency", "currency")
SEPARATOR_COMMA_DECIMAL = re.compile(r"^-?[\d.\s]*,\d+$")


# --------------------------------------------------------------------------- parsing


def detect_decimal(rows: list[dict[str, Any]]) -> str:
    """Return 'comma' when string values look like pt-BR/EU decimals."""
    for row in rows:
        for value in flatten(row).values():
            if isinstance(value, str):
                text = clean_number_text(value)
                if SEPARATOR_COMMA_DECIMAL.match(text):
                    return "comma"
    return "dot"


def clean_number_text(value: str) -> str:
    text = value.strip()
    text = re.sub(r"^[A-Za-z]{0,3}\$\s*|^[€£¥]\s*|\s*[€£¥]$", "", text)
    text = text.replace(" ", "").replace(" ", "")
    if text.endswith("%"):
        text = text[:-1]
    return text


def parse_number(value: Any, decimal: str = "dot") -> Optional[float]:
    if value is None or value == "" or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return None if (isinstance(value, float) and math.isnan(value)) else float(value)
    text = clean_number_text(str(value))
    if not text:
        return None
    if decimal == "comma":
        text = text.replace(".", "").replace(",", ".")
    else:
        text = text.replace(",", "")
    try:
        return float(text)
    except ValueError:
        return None


def flatten(value: Any, prefix: str = "") -> dict[str, Any]:
    output: dict[str, Any] = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            output.update(flatten(item, name))
    else:
        output[prefix] = value
    return output


def canonical(key: str) -> str:
    """campaign.impressions / campaign_impressions / metrics.impressions -> impressions."""
    name = key.lower().rsplit(".", 1)[-1]
    if name in {a for aliases in ALIASES.values() for a in aliases}:
        return name
    for prefix in ENTITY_PREFIXES:
        if name.startswith(prefix):
            stripped = name[len(prefix):]
            if stripped in {a for aliases in ALIASES.values() for a in aliases}:
                return stripped
    return name


def load_payload(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() in (".csv", ".tsv"):
        with path.open(newline="", encoding="utf-8-sig") as handle:
            sample = handle.read(4096)
            handle.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
            except csv.Error:
                dialect = csv.excel
            return [dict(row) for row in csv.DictReader(handle, dialect=dialect)], {}
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    meta: dict[str, Any] = {}
    if isinstance(payload, list):
        rows = payload
    elif isinstance(payload, dict):
        rows = None
        for key in ("data", "results", "rows", "items"):
            if isinstance(payload.get(key), list):
                rows = payload[key]
                break
        if rows is None:
            rows = [payload]
        else:
            meta = {k: v for k, v in payload.items() if not isinstance(v, list)}
    else:
        raise ValueError("Expected a JSON object, JSON list, or CSV file")
    return [row for row in rows if isinstance(row, dict)], meta


def row_metrics(row: dict[str, Any], decimal: str) -> tuple[dict[str, float], Optional[str]]:
    flat = flatten(row)
    exact = {k.lower(): v for k, v in flat.items()}
    canon: dict[str, Any] = {}
    for key, value in flat.items():
        canon.setdefault(canonical(key), value)
    found: dict[str, float] = {}
    for metric, aliases in ALIASES.items():
        for alias in aliases:
            raw = exact.get(alias, canon.get(alias))
            number = parse_number(raw, decimal)
            if number is not None:
                found[metric] = number
                break
    if "spend" not in found and "spend_micros" in found:
        found["spend"] = found["spend_micros"] / 1_000_000
    found.pop("spend_micros", None)
    currency = None
    for key in CURRENCY_KEYS:
        if isinstance(exact.get(key), str) and exact[key]:
            currency = exact[key].upper()
            break
    return found, currency


def entity_value(row: dict[str, Any], field: str) -> str:
    flat = flatten(row)
    if field in flat and flat[field] is not None:
        return str(flat[field])
    alt = field.replace(".", "_")
    if alt in flat and flat[alt] is not None:
        return str(flat[alt])
    for key, value in flat.items():
        if key.rsplit(".", 1)[-1] == field and value is not None:
            return str(value)
    return ""


DEFAULT_KEYS = ("entity_id", "ad_id", "ad_group_id", "campaign_id", "ad_account_id", "id", "name")


def group_rows(
    rows: list[dict[str, Any]], group_by: list[str], decimal: str
) -> tuple[dict[str, dict[str, Any]], set[str]]:
    grouped: dict[str, dict[str, Any]] = {}
    currencies: set[str] = set()
    for index, row in enumerate(rows):
        parts = [entity_value(row, field) for field in group_by] if group_by else []
        if not any(parts):
            fallback = next((entity_value(row, k) for k in DEFAULT_KEYS if entity_value(row, k)), "")
            parts = [fallback or f"row-{index + 1}"]
        key = " | ".join(part or "(blank)" for part in parts)
        item = grouped.setdefault(key, {"entity": key, "_present": set(), "_rows": 0})
        item["_rows"] += 1
        metrics, currency = row_metrics(row, decimal)
        if currency:
            currencies.add(currency)
        for metric, number in metrics.items():
            if metric in ADDITIVE:
                item[metric] = item.get(metric, 0.0) + number
                item["_present"].add(metric)
            elif metric in NON_ADDITIVE:
                item.setdefault("_non_additive", {}).setdefault(metric, []).append(number)
    for item in grouped.values():
        for metric, values in item.pop("_non_additive", {}).items():
            if item["_rows"] == 1 and len(values) == 1:
                item[metric] = values[0]
                item["_present"].add(metric)
    return grouped, currencies


# ------------------------------------------------------------------------ metrics


def safe_div(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    if numerator is None or denominator in (None, 0):
        return None
    return numerator / denominator


def wilson_interval(successes: float, trials: float, z: float = 1.96) -> Optional[tuple[float, float]]:
    if trials <= 0 or successes < 0 or successes > trials:
        return None
    p = successes / trials
    denominator = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / denominator
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * trials)) / trials) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def evidence_label(clicks: Optional[float], conversions: Optional[float], t: argparse.Namespace) -> str:
    if clicks is None or conversions is None:
        return "insufficient"
    if clicks < t.min_clicks or conversions < t.min_conversions:
        return "insufficient"
    if clicks < t.decision_clicks or conversions < t.decision_conversions:
        return "directional"
    return "decision-ready"


def enrich(item: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    present: set[str] = item.pop("_present")
    item.pop("_rows", None)
    get = lambda name: item.get(name) if name in present else None  # noqa: E731

    impressions, clicks, spend, revenue = get("impressions"), get("clicks"), get("spend"), get("revenue")
    total, click_conv, view_conv = get("conversions_total"), get("conversions_click"), get("conversions_view")

    flags: list[str] = []
    basis = args.conversion_basis
    if basis == "click":
        if click_conv is not None:
            conversions = click_conv
        elif total is not None and (view_conv in (None, 0)):
            conversions = total
            if view_conv is None:
                flags.append("click-basis-unverified-using-total")
        elif total is not None and view_conv is not None:
            conversions = max(total - view_conv, 0.0)
        else:
            conversions = None
    else:
        conversions = total if total is not None else click_conv

    m: dict[str, Any] = {
        "entity": item["entity"],
        "impressions": impressions,
        "clicks": clicks,
        "spend": spend,
        "conversions": conversions,
        "conversions_total": total,
        "conversions_click": click_conv,
        "conversions_view": view_conv,
        "revenue": revenue,
        "reach": get("reach"),
        "frequency": get("frequency") if get("frequency") is not None else safe_div(impressions, get("reach")),
        "unique_ctr": get("unique_ctr"),
        "view_time_seconds": get("view_time"),
        "conversion_basis": basis,
    }
    m["ctr"] = safe_div(clicks, impressions)
    m["cpc"] = safe_div(spend, clicks)
    m["cpm"] = safe_div(spend * 1000 if spend is not None else None, impressions)
    m["cvr"] = safe_div(conversions, clicks)
    m["cpa"] = safe_div(spend, conversions)
    m["view_share"] = safe_div(view_conv, total)
    m["roas"] = safe_div(revenue, spend)
    m["revenue_per_click"] = safe_div(revenue, clicks)
    if args.margin is not None and revenue is not None and spend is not None:
        contribution = revenue * args.margin
        m["contribution_roas"] = safe_div(contribution, spend)
        m["profit_after_ads"] = contribution - spend
    else:
        m["contribution_roas"] = None
        m["profit_after_ads"] = None
    interval = wilson_interval(conversions, clicks) if (conversions is not None and clicks) else None
    m["cvr_ci95_low"], m["cvr_ci95_high"] = interval if interval else (None, None)
    m["evidence"] = evidence_label(clicks, conversions, args)
    m["available_metrics"] = sorted(present)
    status, more = classify(m, args)
    m["status"] = status
    m["flags"] = flags + more
    return m


def classify(m: dict[str, Any], args: argparse.Namespace) -> tuple[str, list[str]]:
    flags: list[str] = []
    target_cpa, target_roas = args.target_cpa, args.target_roas
    if m["impressions"] in (None, 0):
        return "insufficient-data", ["no-impressions" if m["impressions"] == 0 else "impressions-missing"]
    if m["spend"] is None:
        return "tracking-risk", ["spend-missing"]
    if m["clicks"] and m["spend"] == 0:
        flags.append("spend-zero-with-clicks")
    if m["conversions"] is None:
        if target_cpa is not None or args.conversion_required:
            return "tracking-risk", flags + ["conversion-field-missing"]
    if target_roas is not None and m["revenue"] is None:
        return "tracking-risk", flags + ["revenue-field-missing"]
    if m["clicks"] and m["clicks"] >= args.min_clicks and m["conversions"] == 0:
        flags.append("clicks-without-conversions")
    if target_cpa and m["conversions"] == 0 and m["spend"] >= 2 * target_cpa:
        flags.append("spend-above-2x-target-cpa-without-conversion")
    if m["view_share"] is not None and m["view_share"] >= 0.5:
        flags.append("view-through-majority")
    if m["frequency"] is not None and m["frequency"] >= args.frequency_alert:
        flags.append("high-frequency")

    evidence = m["evidence"]
    if evidence == "insufficient":
        risky = {"clicks-without-conversions", "spend-above-2x-target-cpa-without-conversion", "spend-zero-with-clicks"}
        return ("tracking-risk" if risky & set(flags) else "insufficient-data"), flags
    if target_cpa is None and target_roas is None:
        return "watch", flags + ["no-economic-target"]

    cpa, roas = m["cpa"], m["roas"]
    cpa_pass = target_cpa is None or (cpa is not None and cpa <= target_cpa)
    roas_pass = target_roas is None or (roas is not None and roas >= target_roas)
    cpa_material = target_cpa is not None and cpa is not None and cpa > target_cpa * (1 + args.material_miss)
    roas_material = target_roas is not None and roas is not None and roas < target_roas * (1 - args.material_miss)

    if cpa_pass and roas_pass:
        if evidence == "decision-ready":
            return "healthy", flags + ["scale-candidate"]
        return "watch", flags + ["on-target-directional"]
    if cpa_material:
        flags.append("cpa-materially-above-target")
    if roas_material:
        flags.append("roas-materially-below-target")
    if (cpa_material or roas_material) and evidence == "decision-ready":
        return "inefficient", flags
    return "watch", flags + ["off-target"]


def summarize(entities: list[dict[str, Any]]) -> dict[str, Any]:
    total: dict[str, Any] = {"entity": "TOTAL", "_present": set(), "_rows": len(entities)}
    source = {
        "impressions": "impressions",
        "clicks": "clicks",
        "spend": "spend",
        "conversions_total": "conversions_total",
        "conversions_click": "conversions_click",
        "conversions_view": "conversions_view",
        "revenue": "revenue",
    }
    for metric, key in source.items():
        values = [e[key] for e in entities if e.get(key) is not None]
        # a total is only available when every entity reported the field
        if values and len(values) == len(entities):
            total[metric] = sum(values)
            total["_present"].add(metric)
    return total


def pct_change(current: Optional[float], prior: Optional[float]) -> Optional[float]:
    if current is None or prior in (None, 0):
        return None
    return (current - prior) / abs(prior)


def cpa_decomposition(cur: dict[str, Any], pri: dict[str, Any]) -> Optional[dict[str, float]]:
    """CPA = CPC / CVR  ->  ln(CPA1/CPA0) = ln(CPC1/CPC0) - ln(CVR1/CVR0)."""
    values = (cur.get("cpa"), pri.get("cpa"), cur.get("cpc"), pri.get("cpc"), cur.get("cvr"), pri.get("cvr"))
    if any(v in (None, 0) for v in values):
        return None
    total = math.log(cur["cpa"] / pri["cpa"])
    cpc = math.log(cur["cpc"] / pri["cpc"])
    cvr = -math.log(cur["cvr"] / pri["cvr"])
    if total == 0:
        return {"cpa_change": 0.0, "cpc_share": 0.0, "cvr_share": 0.0}
    return {"cpa_change": cur["cpa"] / pri["cpa"] - 1, "cpc_share": cpc / total, "cvr_share": cvr / total}


COMPARED = ("impressions", "clicks", "spend", "conversions", "revenue", "ctr", "cpc", "cpm", "cvr", "cpa", "roas")


def comparison(cur: dict[str, Any], pri: Optional[dict[str, Any]]) -> dict[str, Any]:
    if not pri:
        return {}
    out: dict[str, Any] = {m: pct_change(cur.get(m), pri.get(m)) for m in COMPARED}
    out["cpa_decomposition"] = cpa_decomposition(cur, pri)
    return out


# ------------------------------------------------------------------------ report


def build_report(args: argparse.Namespace) -> dict[str, Any]:
    warnings: list[str] = []
    rows, meta = load_payload(args.input)
    decimal = args.decimal if args.decimal != "auto" else detect_decimal(rows)
    grouped, currencies = group_rows(rows, args.group_by, decimal)
    entities = [enrich(item, args) for item in grouped.values()]
    entities.sort(key=lambda r: r["spend"] or 0, reverse=True)

    currency = args.currency
    if currency and currencies and currencies != {currency.upper()}:
        warnings.append(f"Data currency {sorted(currencies)} differs from --currency {currency}.")
    if not currency:
        currency = next(iter(currencies)) if len(currencies) == 1 else "UNKNOWN"
        if currency == "UNKNOWN":
            warnings.append("Account currency not provided or not found in the data; pass --currency.")
    if len(currencies) > 1:
        warnings.append(f"Mixed currencies in data: {sorted(currencies)}.")

    total = enrich(summarize(entities), args)

    prior_total = None
    prior_by_entity: dict[str, dict[str, Any]] = {}
    if args.prior:
        prior_rows, _ = load_payload(args.prior)
        prior_decimal = args.decimal if args.decimal != "auto" else detect_decimal(prior_rows)
        prior_grouped, _ = group_rows(prior_rows, args.group_by, prior_decimal)
        prior_entities = [enrich(item, args) for item in prior_grouped.values()]
        prior_by_entity = {e["entity"]: e for e in prior_entities}
        prior_total = enrich(summarize(prior_entities), args)
        if not args.attribution or not args.prior_attribution:
            warnings.append(
                "Attribution settings not declared for both periods (--attribution/--prior-attribution); "
                "comparison may mix windows."
            )
        elif args.attribution != args.prior_attribution:
            warnings.append(
                f"Attribution differs: current '{args.attribution}' vs prior '{args.prior_attribution}'. "
                "Conversion deltas are not comparable."
            )
    elif not args.attribution:
        warnings.append("Attribution settings not declared (--attribution), e.g. '30d_click/1d_view/ad_event_time'.")

    for entity in entities:
        entity["change"] = comparison(entity, prior_by_entity.get(entity["entity"]))
    if any("click-basis-unverified-using-total" in e["flags"] for e in entities):
        warnings.append(
            "click_through_conversions missing: decisions use total conversions, which may include view-through."
        )
    if any(k in json.dumps(rows[:50]) for k in ("attributed_sales_amount", '"roas"')):
        warnings.append("Deprecated revenue fields detected; request order_created_attributed_sales / order_created_roas.")

    delivery = None
    if args.planned_spend and total.get("spend") is not None:
        delivery = total["spend"] / args.planned_spend

    break_even_cpa = args.aov * args.margin if (args.aov is not None and args.margin is not None) else None

    return {
        "currency": currency,
        "decimal_format": decimal,
        "conversion_basis": args.conversion_basis,
        "attribution": {"current": args.attribution, "prior": args.prior_attribution},
        "source_meta": meta,
        "group_by": args.group_by,
        "targets": {"cpa": args.target_cpa, "roas": args.target_roas, "break_even_cpa": break_even_cpa},
        "thresholds": {
            "min_clicks": args.min_clicks,
            "min_conversions": args.min_conversions,
            "decision_clicks": args.decision_clicks,
            "decision_conversions": args.decision_conversions,
            "material_miss": args.material_miss,
        },
        "budget_delivery": delivery,
        "total": total,
        "prior_total": prior_total,
        "total_change": comparison(total, prior_total),
        "entities": entities,
        "warnings": warnings,
    }


def fmt_number(value: Optional[float], decimals: int = 2) -> str:
    return "—" if value is None else f"{value:,.{decimals}f}"


def fmt_percent(value: Optional[float]) -> str:
    return "—" if value is None else f"{value * 100:.2f}%"


def fmt_money(value: Optional[float], currency: str) -> str:
    return "—" if value is None else f"{value:,.2f} {currency}"


def fmt_delta(value: Optional[float]) -> str:
    return "—" if value is None else f"{value * 100:+.1f}%"


def render_markdown(report: dict[str, Any]) -> str:
    cur = report["currency"]
    t = report["targets"]
    lines = [
        "# ChatGPT Ads performance analysis",
        "",
        f"- Currency: {cur}",
        f"- Conversion basis: {report['conversion_basis']}-through",
        f"- Attribution: {report['attribution']['current'] or 'not declared'}",
        f"- Target CPA: {fmt_money(t['cpa'], cur) if t['cpa'] else 'not provided'}",
        f"- Target ROAS: {fmt_number(t['roas'])}x" if t["roas"] else "- Target ROAS: not provided",
    ]
    if t["break_even_cpa"] is not None:
        lines.append(f"- Break-even CPA: {fmt_money(t['break_even_cpa'], cur)}")
    if report["budget_delivery"] is not None:
        lines.append(f"- Budget delivery: {fmt_percent(report['budget_delivery'])}")
    if report["warnings"]:
        lines += ["", "## Warnings", ""] + [f"- {w}" for w in report["warnings"]]
    lines += [
        "",
        f"| Entity | Spend ({cur}) | Impr. | Clicks | CTR | CPC ({cur}) | Conv. | CVR | CPA ({cur}) | ROAS | Freq. | Evidence | Status |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in report["entities"] + [report["total"]]:
        lines.append(
            "| {e} | {s} | {i} | {c} | {ctr} | {cpc} | {conv} | {cvr} | {cpa} | {roas} | {f} | {ev} | {st} |".format(
                e=("**TOTAL**" if row["entity"] == "TOTAL" else row["entity"].replace("|", "/")),
                s=fmt_number(row["spend"]),
                i=fmt_number(row["impressions"], 0),
                c=fmt_number(row["clicks"], 0),
                ctr=fmt_percent(row["ctr"]),
                cpc=fmt_number(row["cpc"]),
                conv=fmt_number(row["conversions"], 0),
                cvr=fmt_percent(row["cvr"]),
                cpa=fmt_number(row["cpa"]),
                roas=(f"{row['roas']:.2f}x" if row["roas"] is not None else "—"),
                f=fmt_number(row["frequency"]),
                ev=row["evidence"],
                st=row["status"],
            )
        )
    changed = [r for r in report["entities"] if r.get("change")]
    if report["total_change"] or changed:
        lines += [
            "",
            "## Period comparison",
            "",
            "| Entity | Spend | Clicks | Conv. | CPC | CVR | CPA | CPA driver |",
            "|---|---:|---:|---:|---:|---:|---:|---|",
        ]
        for row in changed + [{"entity": "TOTAL", "change": report["total_change"]}]:
            ch = row["change"]
            if not ch:
                continue
            dec = ch.get("cpa_decomposition")
            driver = "—"
            if dec:
                driver = f"CPC {dec['cpc_share'] * 100:.0f}% / CVR {dec['cvr_share'] * 100:.0f}%"
            lines.append(
                f"| {row['entity']} | {fmt_delta(ch['spend'])} | {fmt_delta(ch['clicks'])} | "
                f"{fmt_delta(ch['conversions'])} | {fmt_delta(ch['cpc'])} | {fmt_delta(ch['cvr'])} | "
                f"{fmt_delta(ch['cpa'])} | {driver} |"
            )
    flagged = [row for row in report["entities"] if row["flags"]]
    if flagged:
        lines += ["", "## Flags", ""] + [f"- {row['entity']}: {', '.join(row['flags'])}" for row in flagged]
    return "\n".join(lines)


# ------------------------------------------------------------------------- CLI


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Analyze OpenAI Ads (ChatGPT Ads) insight exports without inventing missing fields."
    )
    p.add_argument("input", nargs="?", type=Path, help="Current-period JSON or CSV")
    p.add_argument("--prior", type=Path, help="Equivalent prior-period JSON or CSV")
    p.add_argument("--group-by", default="", help="Comma-separated fields (default: entity_id/ad_id/ad_group_id/campaign_id)")
    p.add_argument("--currency", help="Ad account currency, e.g. BRL. Read from data when omitted.")
    p.add_argument("--decimal", choices=("auto", "dot", "comma"), default="auto", help="Number format of string values")
    p.add_argument("--conversion-basis", choices=("click", "total"), default="click",
                   help="click: click-through conversions (default); total: click + view-through")
    p.add_argument("--attribution", help="Declared attribution of the current export, e.g. 30d_click/1d_view/ad_event_time")
    p.add_argument("--prior-attribution", help="Declared attribution of the prior export")
    p.add_argument("--target-cpa", type=float)
    p.add_argument("--target-roas", type=float)
    p.add_argument("--margin", type=float, help="Contribution margin rate (0-1) for contribution ROAS")
    p.add_argument("--aov", type=float, help="Average order or customer value for break-even CPA (needs --margin)")
    p.add_argument("--planned-spend", type=float, help="Planned spend for the period, for budget delivery")
    p.add_argument("--conversion-required", action="store_true", help="Treat a missing conversion field as tracking risk")
    p.add_argument("--min-clicks", type=int, default=30)
    p.add_argument("--min-conversions", type=int, default=3)
    p.add_argument("--decision-clicks", type=int, default=100)
    p.add_argument("--decision-conversions", type=int, default=10)
    p.add_argument("--material-miss", type=float, default=0.3, help="Relative miss that counts as material (default 0.3)")
    p.add_argument("--frequency-alert", type=float, default=4.0)
    p.add_argument("--format", choices=("json", "markdown"), default="markdown")
    p.add_argument("--output", type=Path)
    p.add_argument("--self-test", action="store_true")
    return p


def self_test() -> int:
    args = parser().parse_args(["--currency", "BRL", "--target-cpa", "50", "--attribution", "30d/1d/ad_event_time"])
    args.group_by = ["campaign_id"]
    rows = [
        {"campaign_id": "A", "impressions": 20000, "clicks": 400, "spend": 800.0,
         "conversions": 40, "click_through_conversions": 12, "view_through_conversions": 28},
        {"campaign_id": "B", "campaign_impressions": 10000, "campaign_clicks": 200, "spend_micros": 400_000_000,
         "click_through_conversions": 20},
    ]
    grouped, _ = group_rows(rows, args.group_by, "dot")
    by = {e["entity"]: e for e in (enrich(i, args) for i in grouped.values())}
    assert round(by["A"]["cpa"], 2) == 66.67, by["A"]["cpa"]
    assert by["A"]["status"] == "inefficient", by["A"]["status"]
    assert by["B"]["spend"] == 400.0 and by["B"]["impressions"] == 10000
    assert by["B"]["status"] == "healthy" and "scale-candidate" in by["B"]["flags"]
    assert parse_number("1.234,56", "comma") == 1234.56
    assert parse_number("R$ 1.234,56", "comma") == 1234.56
    assert parse_number("1,234.56", "dot") == 1234.56
    print("Self-test passed")
    return 0


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = parser().parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.input:
        print("input is required unless --self-test is used", file=sys.stderr)
        return 2
    args.group_by = [f.strip() for f in args.group_by.split(",") if f.strip()]
    try:
        report = build_report(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rendered = (
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=list)
        if args.format == "json"
        else render_markdown(report)
    )
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
