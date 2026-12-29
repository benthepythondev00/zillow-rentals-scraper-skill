#!/usr/bin/env python3
"""Fetch the public Apify Store metadata and latest build definition, then write or check data/actor.json."""
from __future__ import annotations

import argparse
import json
import pathlib
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "actor.json"
ACTOR_SLUG = "zillow-rentals-scraper"
API_URL = f"https://api.apify.com/v2/acts/benthepythondev~{ACTOR_SLUG}"
BUILD_URL = "https://api.apify.com/v2/actor-builds/{build_id}"
ACTOR_URL = f"https://apify.com/benthepythondev/{ACTOR_SLUG}"
MCP_URL = f"https://mcp.apify.com/?tools=benthepythondev/{ACTOR_SLUG}"
HEADERS = {"User-Agent": "zillow-rentals-scraper-skill/1.0", "X-IE-Probe": "1"}
CHECK_KEYS = (
    "actor",
    "actor_id",
    "name",
    "title",
    "description",
    "seo_title",
    "seo_description",
    "categories",
    "is_public",
    "is_deprecated",
    "is_listed",
    "store_url",
    "markdown_url",
    "mcp_url",
    "standby_url",
    "pricing_model",
    "pricing_effective_since",
    "pricing_events",
    "default_run_options",
    "latest_build",
    "input_keys",
    "input_max_results",
    "input_schema",
    "actor_permission_level",
)


def event_price(ev: dict):
    if ev.get("eventPriceUsd") is not None:
        return ev["eventPriceUsd"]
    tiers = ev.get("eventTieredPricingUsd") or {}
    for plan in ("FREE", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"):
        if plan in tiers:
            return tiers[plan].get("tieredEventPriceUsd")
    return None


def tier_prices(ev: dict) -> dict:
    """Return every plan tier price when the event uses tiered pricing."""
    tiers = ev.get("eventTieredPricingUsd") or {}
    if not tiers:
        price = event_price(ev)
        return {"FREE": price} if price is not None else {}
    out = {}
    for plan in ("FREE", "BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"):
        if plan in tiers:
            value = tiers[plan].get("tieredEventPriceUsd")
            if value is not None:
                out[plan] = value
    return out


def parse_ts(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def effective_pricing_info(pricing_infos: list[dict]) -> dict | None:
    infos = [info for info in pricing_infos if info.get("pricingModel")]
    if not infos:
        return None
    now = datetime.now(timezone.utc)
    effective = []
    for info in infos:
        started = parse_ts(info.get("startedAt"))
        if started is None or started <= now:
            effective.append(info)
    pool = effective or infos
    return max(pool, key=lambda info: info.get("startedAt") or info.get("createdAt") or "")


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["data"]


def parse_input_schema(build_data: dict) -> tuple[list[str], dict | None, dict]:
    raw = build_data.get("inputSchema")
    if isinstance(raw, str):
        try:
            schema = json.loads(raw)
        except ValueError:
            schema = {}
    elif isinstance(raw, dict):
        schema = raw
    else:
        schema = {}
    props = schema.get("properties") if isinstance(schema, dict) else {}
    if not isinstance(props, dict):
        props = {}
    summary = {}
    for key in sorted(props):
        field = props[key]
        row = {}
        for attr in (
            "type", "default", "prefill", "enum", "minimum", "maximum",
            "maxItems", "editor",
        ):
            if attr in field:
                row[attr] = field[attr]
        if isinstance(field.get("items"), dict) and field["items"].get("type"):
            row["items_type"] = field["items"]["type"]
        summary[key] = row
    max_results = props.get("maxResults")
    input_max_results = None
    if isinstance(max_results, dict):
        input_max_results = {
            "type": max_results.get("type"),
            "default": max_results.get("default"),
            "prefill": max_results.get("prefill"),
            "minimum": max_results.get("minimum"),
            "maximum": max_results.get("maximum"),
        }
    return sorted(props), input_max_results, summary


def fetch_actor() -> dict:
    data = fetch_json(API_URL)

    info = effective_pricing_info(data.get("pricingInfos") or [])
    pricing_model = info.get("pricingModel") if info else None
    events: dict[str, dict] = {}
    if info and pricing_model == "PAY_PER_EVENT":
        charge_events = (info.get("pricingPerEvent") or {}).get("actorChargeEvents") or {}
        for name, ev in charge_events.items():
            price = event_price(ev)
            if price is not None:
                events[name] = {
                    "event": name,
                    "price_usd": price,
                    "tier_prices_usd": tier_prices(ev),
                    "title": ev.get("eventTitle"),
                }
    pricing_events = [events[name] for name in sorted(events)]

    build = {}
    input_keys: list[str] = []
    input_max_results = None
    input_schema: dict = {}
    tagged = data.get("taggedBuilds") or {}
    latest = tagged.get("latest") or {}
    if latest.get("buildId"):
        build_data = fetch_json(BUILD_URL.format(build_id=latest["buildId"]))
        definition = build_data.get("actorDefinition") or {}
        input_keys, input_max_results, input_schema = parse_input_schema(build_data)
        build = {
            "build_id": latest["buildId"],
            "build_number": build_data.get("buildNumber"),
            "finished_at": latest.get("finishedAt"),
            "min_memory_mbytes": definition.get("minMemoryMbytes"),
            "max_memory_mbytes": definition.get("maxMemoryMbytes"),
            "max_run_duration_secs": definition.get("maxRunDurationSecs"),
        }

    stats = data.get("stats") or {}
    return {
        "actor": f"benthepythondev/{ACTOR_SLUG}",
        "actor_id": data.get("id"),
        "name": data.get("name"),
        "title": data.get("title"),
        "description": data.get("description"),
        "seo_title": data.get("seoTitle"),
        "seo_description": data.get("seoDescription"),
        "categories": data.get("categories") or [],
        "is_public": data.get("isPublic"),
        "is_deprecated": data.get("isDeprecated"),
        "is_listed": data.get("isListed"),
        "store_url": ACTOR_URL,
        "markdown_url": ACTOR_URL + ".md",
        "mcp_url": MCP_URL,
        "standby_url": data.get("standbyUrl"),
        "pricing_model": pricing_model,
        "pricing_effective_since": info.get("startedAt") if info else None,
        "pricing_events": pricing_events,
        "default_run_options": {
            "build": (data.get("defaultRunOptions") or {}).get("build"),
            "memory_mbytes": (data.get("defaultRunOptions") or {}).get("memoryMbytes"),
            "timeout_secs": (data.get("defaultRunOptions") or {}).get("timeoutSecs"),
        },
        "latest_build": build,
        "input_keys": input_keys,
        "input_max_results": input_max_results,
        "input_schema": input_schema,
        "actor_permission_level": data.get("actorPermissionLevel"),
        "stats": {
            "total_runs": stats.get("totalRuns"),
            "total_users": stats.get("totalUsers"),
            "users_30_days": stats.get("totalUsers30Days"),
            "last_run_started_at": stats.get("lastRunStartedAt"),
            "public_runs_30_days": stats.get("publicActorRunStats30Days"),
        },
        "generated_from": API_URL,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    snapshot = fetch_actor()
    text = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.is_file():
            print("missing data/actor.json")
            return 1
        current = json.loads(OUT.read_text(encoding="utf-8"))
        for key in CHECK_KEYS:
            if current.get(key) != snapshot[key]:
                print(
                    f"drift in {key}: committed={current.get(key)!r} live={snapshot[key]!r}"
                )
                return 1
        print(
            f"ok: {snapshot['title']} matches the committed snapshot "
            f"({snapshot['actor_id']}, pricing {snapshot['pricing_model']} since "
            f"{snapshot['pricing_effective_since']}, latest build "
            f"{snapshot['latest_build'].get('build_number')}, memory "
            f"{snapshot['latest_build'].get('min_memory_mbytes')}-"
            f"{snapshot['latest_build'].get('max_memory_mbytes')} MB)"
        )
        return 0
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUT}")
        return 0
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
