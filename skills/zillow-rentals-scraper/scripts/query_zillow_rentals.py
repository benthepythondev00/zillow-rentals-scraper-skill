#!/usr/bin/env python3
"""Run the Zillow Rentals Scraper Apify Actor and filter its rows locally.

Standard library only. The Actor reads Zillow rental search pages and listing
pages for US city-state names, ZIP codes or pasted Zillow rental search URLs and
returns structured JSON rows for apartment buildings and single homes for rent,
with rent range, floor plans, units, phone, specials, pet policy and (with a
saved monitor) rent and availability changes. Use --dry-run to see the exact
request and charge cap without making a paid call. Local filters and sorting run
after the Actor returns rows and do not add cost.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ACTOR = "benthepythondev~zillow-rentals-scraper"
API_BASE = "https://api.apify.com/v2"
# Live Store pricing checked 2026-12-29: PAY_PER_EVENT effective 2026-10-02
# with the Apify Free plan at $0.005 per saved listing and $0.00005 per Actor
# Start event (per GB of memory, minimum one event). Higher plans pay less:
# Bronze $0.00475, Silver $0.0045, Gold and above $0.00425 per listing.
# Build 1.1.11 declares maxMemoryMbytes 1024, so any allowed memory setting
# (512 to 1024 MB) bills one start event.
# shortcut: fixed Free-plan rates and build memory cap, refresh when the live pricing record changes.
PRICE_PER_RESULT_USD = 0.005
START_PRICE_USD = 0.00005
# One extra listing price keeps the cap cleanly above the expected total while
# still bounding spend hard at maxTotalChargeUsd.
CAP_BUFFER_USD = 0.005
MAX_RESULTS_LIMIT = 10000
DEFAULT_MAX_RESULTS = 10
MAX_LOCATIONS = 50
MAX_LOCATION_LENGTH = 500
# A changed listing can emit up to 4 change rows in one monitor run: rent move,
# availability change, special added and special removed (src/monitoring.py).
MAX_CHANGE_ROWS_PER_LISTING = 4
DEFAULT_MEMORY_MBYTES = 512
MIN_MEMORY_MBYTES = 512
MAX_MEMORY_MBYTES = 1024
PROPERTY_TYPES = ("any", "apartments", "houses", "townhomes")
LISTING_TYPES = ("building", "home")
CHANGE_TYPES = (
    "new", "rent_up", "rent_down", "availability_change",
    "special_added", "special_removed",
)
SORT_OPTIONS = (
    "rent-asc", "rent-desc", "beds-desc", "units-desc", "sqft-desc", "name",
)


def validate_location(value: str) -> str:
    text = (value or "").strip()
    if not text:
        raise ValueError(
            "--location must be a city and state such as \"Austin, TX\", a ZIP code "
            "or a Zillow rental search URL"
        )
    if len(text) > MAX_LOCATION_LENGTH:
        raise ValueError(f"--location takes at most {MAX_LOCATION_LENGTH} characters")
    if any(ch in text for ch in ("\n", "\r", "\t")):
        raise ValueError("--location must be a single line")
    if "://" in text:
        parsed = urllib.parse.urlparse(text)
        if parsed.scheme not in ("http", "https"):
            raise ValueError("--location Zillow URL must start with http:// or https://")
        host = (parsed.hostname or "").lower()
        if not (host == "zillow.com" or host.endswith(".zillow.com")):
            raise ValueError("--location URL must be on zillow.com")
    return text


def build_payload(args: argparse.Namespace) -> dict:
    locations = [validate_location(item) for item in (args.location or [])]
    if not locations:
        locations = ["Austin, TX"]
    locations = list(dict.fromkeys(locations))
    if len(locations) > MAX_LOCATIONS:
        raise ValueError(f"--location may be repeated at most {MAX_LOCATIONS} times")
    max_results = int(args.max_results)
    if not 1 <= max_results <= MAX_RESULTS_LIMIT:
        raise ValueError(
            f"--max-results must be between 1 and {MAX_RESULTS_LIMIT}; "
            "the Actor input schema bounds maxResults to that range"
        )
    property_type = (args.property_type or "any").strip().lower()
    if property_type not in PROPERTY_TYPES:
        raise ValueError(f"--property-type must be one of {', '.join(PROPERTY_TYPES)}")
    payload: dict = {"locations": locations}
    for flag, key, attr, cap in (
        ("--min-rent", "minRent", "min_rent", 1_000_000),
        ("--max-rent", "maxRent", "max_rent", 1_000_000),
        ("--min-beds", "minBeds", "min_beds", 10),
        ("--min-baths", "minBaths", "min_baths", 10),
    ):
        value = getattr(args, attr)
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= cap:
                raise ValueError(f"{flag} must be an integer between 0 and {cap}")
            payload[key] = value
    if "minRent" in payload and "maxRent" in payload and payload["minRent"] > payload["maxRent"]:
        raise ValueError("--min-rent cannot be greater than --max-rent")
    if property_type != "any":
        payload["propertyType"] = property_type
    payload["includeDetails"] = not getattr(args, "no_details", False)
    payload["maxResults"] = max_results
    if getattr(args, "only_changes", False):
        payload["onlyChanges"] = True
    monitor_id = (getattr(args, "monitor_id", "") or "").strip()
    if monitor_id:
        if len(monitor_id) > 250:
            raise ValueError("--monitor-id takes at most 250 characters")
        payload["monitorId"] = monitor_id
    return payload


def effective_memory(memory_mbytes: int) -> int:
    if not isinstance(memory_mbytes, int) or isinstance(memory_mbytes, bool):
        raise ValueError("--memory-mbytes must be an integer")
    if memory_mbytes < 128:
        raise ValueError("--memory-mbytes must be at least 128")
    return max(MIN_MEMORY_MBYTES, min(MAX_MEMORY_MBYTES, memory_mbytes))


def start_events(memory_mbytes: int) -> int:
    return max(1, math.ceil(effective_memory(memory_mbytes) / 1024))


def planned_max_rows(payload: dict) -> int:
    limit = int(payload["maxResults"])
    if payload.get("onlyChanges"):
        return limit * MAX_CHANGE_ROWS_PER_LISTING
    return limit


def estimate_cost(payload: dict, memory_mbytes: int = DEFAULT_MEMORY_MBYTES) -> float:
    estimate = planned_max_rows(payload) * PRICE_PER_RESULT_USD
    estimate += start_events(memory_mbytes) * START_PRICE_USD
    return round(estimate, 5)


def cost_cap(payload: dict, max_charge_usd: float | None,
             memory_mbytes: int = DEFAULT_MEMORY_MBYTES) -> float:
    if max_charge_usd is not None:
        if not math.isfinite(max_charge_usd) or max_charge_usd <= 0:
            raise ValueError("--max-charge-usd must be greater than 0")
        return round(max_charge_usd, 5)
    return round(estimate_cost(payload, memory_mbytes) + CAP_BUFFER_USD, 5)


def is_listing_row(row) -> bool:
    if not isinstance(row, dict):
        return False
    if row.get("status") in ("no_results", "unknown_location"):
        return False
    return bool(str(row.get("listingId") or "").strip())


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _sort_metric(row: dict, sort: str):
    if sort == "rent-asc":
        value = row.get("rentMin")
        return (True, 0) if not _number(value) else (False, value)
    if sort == "rent-desc":
        value = row.get("rentMin")
        return (True, 0) if not _number(value) else (False, -value)
    if sort == "beds-desc":
        value = row.get("bedsMin")
        return (True, 0) if not _number(value) else (False, -value)
    if sort == "units-desc":
        value = row.get("unitsAvailable")
        return (True, 0) if not _number(value) else (False, -value)
    if sort == "sqft-desc":
        value = row.get("sqft")
        return (True, 0) if not _number(value) else (False, -value)
    if sort == "name":
        value = str(row.get("name") or "").strip().lower()
        return (True, "") if not value else (False, value)
    return (False, 0)


def local_filters(
    rows: list,
    listing_type: str = "",
    change_types: list[str] | None = None,
    contains: str = "",
    has_phone: bool = False,
    has_special: bool = False,
    has_3d_tour: bool = False,
    details_only: bool = False,
    dedupe_by_id: bool = False,
    sort: str = "",
    top: int | None = None,
) -> list:
    if sort and sort not in SORT_OPTIONS:
        raise ValueError(f"sort must be one of: {', '.join(SORT_OPTIONS)}")
    if listing_type and listing_type not in LISTING_TYPES:
        raise ValueError(f"listing_type must be one of: {', '.join(LISTING_TYPES)}")
    if top is not None and top < 1:
        raise ValueError("--top must be at least 1")
    if contains and not str(contains).strip():
        raise ValueError("--contains must not be empty")
    change_set = set(change_types or [])
    needle = str(contains).strip().lower() if contains else ""
    kept = []
    seen_ids: set[str] = set()
    for row in rows:
        if not is_listing_row(row):
            continue
        if listing_type and str(row.get("listingType") or "").lower() != listing_type:
            continue
        if change_set and str(row.get("changeType") or "").lower() not in change_set:
            continue
        if has_phone and not str(row.get("phone") or "").strip():
            continue
        if has_special and not (row.get("moveInSpecials") or []):
            continue
        if has_3d_tour and row.get("has3DTour") is not True:
            continue
        if details_only and row.get("detailsLoaded") is not True:
            continue
        if needle:
            fields = (
                "name", "address", "street", "city", "state", "zip",
                "neighborhood", "county", "description", "propertyType",
            )
            haystack = " ".join(str(row.get(key) or "") for key in fields)
            amenities = row.get("amenities")
            if isinstance(amenities, list):
                haystack += " " + " ".join(str(item) for item in amenities)
            if needle not in haystack.lower():
                continue
        listing_id = str(row.get("listingId") or "").strip()
        if dedupe_by_id:
            if listing_id in seen_ids:
                continue
            seen_ids.add(listing_id)
        kept.append(row)
    if sort:
        kept.sort(key=lambda row: _sort_metric(row, sort))
    if top is not None:
        kept = kept[:top]
    return kept


def request_url(cap: float, timeout: int,
                memory_mbytes: int = DEFAULT_MEMORY_MBYTES,
                base: str = API_BASE) -> str:
    query = urllib.parse.urlencode({
        "timeout": timeout,
        "maxTotalChargeUsd": cap,
        "memory": effective_memory(memory_mbytes),
    })
    return f"{base}/acts/{ACTOR}/run-sync-get-dataset-items?{query}"


def run_request(payload: dict, cap: float, timeout: int, token: str,
                memory_mbytes: int = DEFAULT_MEMORY_MBYTES,
                base: str = API_BASE) -> list:
    url = request_url(cap, timeout, memory_mbytes, base)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "zillow-rentals-scraper-skill/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout + 30) as resp:
            body = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise RuntimeError(f"Apify API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apify API request failed: {exc.reason}") from exc
    data = json.loads(body) if body.strip() else []
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected Apify response: {body[:400]}")
    return data


def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description=(
            "Run the Zillow Rentals Scraper Apify Actor and print the returned "
            "US rental listing rows as JSON."
        ),
        epilog=(
            "Cost checked live 2026-12-29: pay per event effective 2026-10-02. "
            "On the Apify Free plan each saved listing costs $0.005 and each "
            "Actor Start event costs $0.00005 per GB of memory with a minimum "
            "of one event. Build 1.1.11 caps memory at 1024 MB, so a run at 512 "
            "or 1024 MB bills one start event. A no-match or unknown-location "
            "run saves one status row and bills one result event plus the start "
            "event ($0.00505 on Free). Example: 10 listings at 512 MB cost "
            "about 10 * $0.005 + $0.00005 = $0.05005 and the CLI caps at "
            "$0.05505. In --only-changes mode a single changed listing can "
            "emit up to 4 change rows, so the worst-case estimate is 4 * "
            "maxResults. No Zillow login or API key is needed; only APIFY_TOKEN."
        ),
    )
    p.add_argument("--location", action="append", default=[],
                   help="City and state (\"Austin, TX\"), ZIP code (\"78704\") or Zillow "
                        "rental search URL; repeat for several locations (default: Austin, TX).")
    p.add_argument("--max-results", type=int, default=DEFAULT_MAX_RESULTS,
                   help="Cap on listings saved across all locations, 1 to 10000 (default: 10).")
    p.add_argument("--min-rent", type=int, help="Minimum monthly rent in USD, 0 to 1000000.")
    p.add_argument("--max-rent", type=int, help="Maximum monthly rent in USD, 0 to 1000000.")
    p.add_argument("--min-beds", type=int, help="Minimum bedrooms, 0 to 10.")
    p.add_argument("--min-baths", type=int, help="Minimum bathrooms, 0 to 10.")
    p.add_argument("--property-type", choices=PROPERTY_TYPES, default="any",
                   help="Zillow home type to include (default: any).")
    p.add_argument("--no-details", action="store_true",
                   help="Set includeDetails false: faster search rows only, with "
                        "detailsLoaded false and no floor plans, phone or specials.")
    p.add_argument("--only-changes", action="store_true",
                   help="Scheduled monitor mode: after the first run save only new or changed "
                        "listings, with changeType and previous/current rent.")
    p.add_argument("--monitor-id", default="",
                   help="Saved-search name for --only-changes (default: derived from locations and filters).")
    p.add_argument("--listing-type", choices=LISTING_TYPES, default="",
                   help="Local filter: keep only building or home rows.")
    p.add_argument("--change-type", default="",
                   help="Local filter: comma-separated changeType values, e.g. rent_down,new.")
    p.add_argument("--contains", default="",
                   help="Local filter: keep rows whose name, address, description or amenities contain this text.")
    p.add_argument("--has-phone", action="store_true",
                   help="Local filter: keep rows with a non-empty phone.")
    p.add_argument("--has-special", action="store_true",
                   help="Local filter: keep rows with at least one move-in special.")
    p.add_argument("--has-3d-tour", action="store_true",
                   help="Local filter: keep rows whose has3DTour is true.")
    p.add_argument("--details-only", action="store_true",
                   help="Local filter: keep rows whose detailsLoaded is true.")
    p.add_argument("--dedupe-by-id", action="store_true",
                   help="Drop duplicate rows that share the same listingId.")
    p.add_argument("--sort", default="",
                   help="Local sort: rent-asc, rent-desc, beds-desc, units-desc, sqft-desc, name.")
    p.add_argument("--top", type=int, default=None,
                   help="Return at most this many rows after local filters and sorting.")
    p.add_argument("--max-charge-usd", type=float, default=None,
                   help="Explicit maxTotalChargeUsd cap; overrides the computed cap.")
    p.add_argument("--memory-mbytes", type=int, default=DEFAULT_MEMORY_MBYTES,
                   help="Actor memory in MB (clamped to 512-1024, default 512).")
    p.add_argument("--timeout", type=int, default=300,
                   help="Apify run timeout in seconds (default 300).")
    p.add_argument("--token", default=None,
                   help="Apify API token. Defaults to the APIFY_TOKEN environment variable.")
    p.add_argument("--output", default=None,
                   help="Write filtered rows to this path instead of stdout.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the exact request, cost estimate and cap without spending.")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        payload = build_payload(args)
        memory = effective_memory(args.memory_mbytes)
        cap = cost_cap(payload, args.max_charge_usd, memory)
        if args.timeout < 1:
            raise ValueError("--timeout must be at least 1")
        change_types: list[str] = []
        if args.change_type.strip():
            change_types = [part.strip().lower() for part in args.change_type.split(",") if part.strip()]
            if any(item not in CHANGE_TYPES for item in change_types):
                raise ValueError(f"--change-type values must be in: {', '.join(CHANGE_TYPES)}")
        local_filters(
            [], listing_type=args.listing_type, change_types=change_types,
            contains=args.contains, has_phone=args.has_phone,
            has_special=args.has_special, has_3d_tour=args.has_3d_tour,
            details_only=args.details_only, dedupe_by_id=args.dedupe_by_id,
            sort=args.sort, top=args.top,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    filters = {
        "listing_type": args.listing_type,
        "change_types": change_types,
        "contains": args.contains.strip(),
        "has_phone": bool(args.has_phone),
        "has_special": bool(args.has_special),
        "has_3d_tour": bool(args.has_3d_tour),
        "details_only": bool(args.details_only),
        "dedupe_by_id": bool(args.dedupe_by_id),
        "sort": args.sort,
        "top": args.top,
    }
    estimate = estimate_cost(payload, memory)

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "actor": ACTOR,
            "method": "POST",
            "url": request_url(cap, args.timeout, memory),
            "headers": {
                "Authorization": "Bearer <APIFY_TOKEN>",
                "Content-Type": "application/json",
            },
            "body": payload,
            "effective_memory": memory,
            "actor_start_events": start_events(memory),
            "planned_max_rows": planned_max_rows(payload),
            "max_total_charge_usd": cap,
            "estimated_cost_usd": estimate,
            "cap_buffer_usd": 0 if args.max_charge_usd is not None else CAP_BUFFER_USD,
            "local_filters": filters,
            "note": (
                "Live Store pricing checked 2026-12-29: PAY_PER_EVENT effective "
                "2026-10-02. On the Apify Free plan each saved listing costs "
                "$0.005 and each Actor Start event costs $0.00005 per GB of "
                "memory with a minimum of one event. Build 1.1.11 caps memory at "
                "1024 MB, so every allowed memory setting bills one start event. "
                "A no-match or unknown-location run saves one status row and "
                "bills one result event plus the start event ($0.00505). In "
                "onlyChanges mode one changed listing can emit up to 4 change "
                "rows, so the worst-case estimate is 4 * maxResults. Local "
                "filters run after the paid Actor call and do not add cost."
            ),
        }, indent=2, ensure_ascii=False))
        return 0

    token = (args.token or os.environ.get("APIFY_TOKEN") or "").strip()
    if not token:
        print("error: set APIFY_TOKEN or pass --token", file=sys.stderr)
        return 2
    try:
        raw_rows = run_request(payload, cap, args.timeout, token, memory)
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    output_rows = local_filters(
        raw_rows, listing_type=args.listing_type, change_types=change_types,
        contains=args.contains, has_phone=args.has_phone,
        has_special=args.has_special, has_3d_tour=args.has_3d_tour,
        details_only=args.details_only, dedupe_by_id=args.dedupe_by_id,
        sort=args.sort, top=args.top,
    )
    statuses = [
        row for row in raw_rows
        if isinstance(row, dict) and row.get("status") in ("no_results", "unknown_location")
    ]
    if statuses:
        status = statuses[0].get("status")
        message = statuses[0].get("message") or ""
        print(
            f"note: the Actor saved a {status} status row instead of listings "
            f"({message}); that row is still billed as one result event ($0.005 on "
            "Free) and is omitted from the listing output",
            file=sys.stderr,
        )
    if not output_rows and not statuses:
        print(
            "note: no listing rows were returned after local filters; "
            "the Actor may have found fewer listings than requested",
            file=sys.stderr,
        )
    text = json.dumps(output_rows, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(output_rows)} rows to {args.output}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
