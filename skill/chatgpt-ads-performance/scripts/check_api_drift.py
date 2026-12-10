#!/usr/bin/env python3
"""Detect drift between the official OpenAI Ads API contract and this skill's baseline.

Why: the public changelog does not list every change (target bidding, reach
metrics and new serving codes appeared without a changelog entry) and the
OpenAPI `info.version` can stay the same while the schema changes. This script
fingerprints the contract itself.

Usage:
    python3 check_api_drift.py                       # fetch live spec + docs, diff with baseline
    python3 check_api_drift.py --spec openapi.json --docs llms-full.txt
    python3 check_api_drift.py --write-baseline      # refresh references/api-baseline.json

Exit codes: 0 no drift, 1 drift detected, 2 could not fetch or parse.
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

SPEC_URL = "https://developers.openai.com/ads/openapi.json"
DOCS_URL = "https://developers.openai.com/ads/llms-full.txt"
HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "references" / "api-baseline.json"
DEPRECATION = re.compile(r"[^\n]*(deprecat|retire|scheduled for removal|must migrate|will be removed)[^\n]*", re.I)
CHANGELOG_HEADING = re.compile(r"^###\s+(.+?\d{4}.*)$", re.M)


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "chatgpt-ads-performance-skill/drift-check"})
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed official URLs
        return response.read().decode("utf-8")


def fingerprint(spec: dict[str, Any], docs: str) -> dict[str, Any]:
    operations = sorted(
        f"{method.upper()} {path}"
        for path, ops in spec.get("paths", {}).items()
        for method in ops
        if method in {"get", "post", "put", "patch", "delete"}
    )
    schemas = spec.get("components", {}).get("schemas", {})
    enums = {name: sorted(map(str, body["enum"])) for name, body in schemas.items() if "enum" in body}
    properties = {
        name: sorted(body.get("properties", {}).keys()) for name, body in schemas.items() if body.get("properties")
    }
    deprecated = sorted(
        f"{name}.{prop}"
        for name, body in schemas.items()
        for prop, detail in (body.get("properties") or {}).items()
        if isinstance(detail, dict) and detail.get("deprecated")
    )
    deprecation_lines = sorted({m.group(0).strip()[:300] for m in DEPRECATION.finditer(docs)})
    return {
        "checked_on": date.today().isoformat(),
        "spec_version": spec.get("info", {}).get("version"),
        "spec_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
        "operations": operations,
        "enums": enums,
        "properties": properties,
        "deprecated_properties": deprecated,
        "changelog_headings": CHANGELOG_HEADING.findall(docs)[:40],
        "deprecation_notes": deprecation_lines,
    }


def diff(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    out: list[str] = []
    if old.get("spec_version") != new.get("spec_version"):
        out.append(f"spec version {old.get('spec_version')} -> {new.get('spec_version')}")
    elif old.get("spec_sha256") != new.get("spec_sha256"):
        out.append(f"spec content changed while version stayed {new.get('spec_version')}")
    for label, key in (("operation", "operations"), ("deprecated field", "deprecated_properties"),
                       ("changelog entry", "changelog_headings"), ("deprecation note", "deprecation_notes")):
        before, after = set(old.get(key, [])), set(new.get(key, []))
        out += [f"+ {label}: {x}" for x in sorted(after - before)]
        out += [f"- {label}: {x}" for x in sorted(before - after)]
    for name in sorted(set(old.get("enums", {})) | set(new.get("enums", {}))):
        before, after = set(old.get("enums", {}).get(name, [])), set(new.get("enums", {}).get(name, []))
        if before != after:
            added, removed = sorted(after - before), sorted(before - after)
            out.append(f"~ enum {name}: +{added} -{removed}")
    for name in sorted(set(old.get("properties", {})) | set(new.get("properties", {}))):
        before, after = set(old.get("properties", {}).get(name, [])), set(new.get("properties", {}).get(name, []))
        if before != after:
            out.append(f"~ schema {name}: +{sorted(after - before)} -{sorted(before - after)}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--spec", type=Path, help="Local openapi.json instead of fetching")
    parser.add_argument("--docs", type=Path, help="Local llms-full.txt instead of fetching")
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--write-baseline", action="store_true")
    args = parser.parse_args()
    try:
        spec_text = args.spec.read_text(encoding="utf-8") if args.spec else fetch(SPEC_URL)
        docs_text = args.docs.read_text(encoding="utf-8") if args.docs else fetch(DOCS_URL)
        current = fingerprint(json.loads(spec_text), docs_text)
    except Exception as exc:  # noqa: BLE001 - report any fetch/parse problem plainly
        print(f"error: could not fetch or parse the official contract: {exc}", file=sys.stderr)
        print("Continue read-only and state that API freshness was not verified.", file=sys.stderr)
        return 2
    if args.write_baseline or not args.baseline.exists():
        args.baseline.write_text(json.dumps(current, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Baseline written: {args.baseline} (spec {current['spec_version']}, {len(current['operations'])} operations)")
        return 0
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    changes = diff(baseline, current)
    if not changes:
        print(f"No drift since {baseline.get('checked_on')} (spec {current['spec_version']}).")
        return 0
    print(f"API drift since {baseline.get('checked_on')}: {len(changes)} change(s)")
    for line in changes:
        print(line)
    print("\nRe-read the affected docs pages before any write that touches these fields.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
