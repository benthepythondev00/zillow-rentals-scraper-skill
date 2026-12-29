"""Offline tests for the Zillow Rentals Scraper agent skill package."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "zillow-rentals-scraper"
SKILL_MD = SKILL_DIR / "SKILL.md"
SCRIPT = SKILL_DIR / "scripts" / "query_zillow_rentals.py"
ACTOR_URL = "https://apify.com/benthepythondev/zillow-rentals-scraper"
STANDBY_URL = "https://benthepythondev--zillow-rentals-scraper.apify.actor/"
MCP_URL = "https://mcp.apify.com/?tools=benthepythondev/zillow-rentals-scraper"
REQUIRED_FIELDS = {
    "listingId", "listingType", "name", "url", "address", "street", "city",
    "state", "zip", "neighborhood", "county", "latitude", "longitude",
    "propertyType", "rentMin", "rentMax", "baseRentMin", "baseRentMax",
    "bedsMin", "bedsMax", "baths", "sqft", "unitsAvailable", "totalUnits",
    "availableFrom", "daysOnZillow", "rentZestimate", "unitTypes", "floorPlans",
    "phone", "leasingContact", "agentName", "brokerName", "moveInSpecials",
    "petPolicy", "allowedPets", "fees", "leaseTerm", "amenities", "description",
    "walkScore", "transitScore", "bikeScore", "has3DTour", "photoCount",
    "imageUrl", "yearBuilt", "priceHistory", "detailsLoaded", "scrapedAt",
    "changeType", "previousRent", "currentRent", "rentDelta", "rentDeltaPct",
    "previousUnitsAvailable", "firstSeen", "lastSeen", "status", "message",
    "location",
}

sys.path.insert(0, str(SKILL_DIR / "scripts"))
sys.path.insert(0, str(ROOT / "scripts"))
import query_zillow_rentals as q  # noqa: E402
import generate_snapshot as gs  # noqa: E402


class FrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", self.text, re.S)
        self.assertIsNotNone(m, "SKILL.md must start with YAML frontmatter")
        self.meta = {}
        for line in m.group(1).splitlines():
            key, _, value = line.partition(":")
            self.meta[key.strip()] = value.strip()
        self.body = m.group(2)

    def test_name_format(self):
        self.assertEqual(self.meta.get("name"), "zillow-rentals-scraper")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(self.meta["name"]), 64)

    def test_description(self):
        desc = self.meta.get("description", "")
        self.assertTrue(20 <= len(desc) <= 1024, len(desc))
        self.assertNotIn(": ", desc)
        self.assertNotIn("\u2014", desc)
        self.assertNotIn("\u2013", desc)
        for word in ("Zillow", "rental", "listingId", "onlyChanges", "Apify"):
            self.assertIn(word, desc)

    def test_license(self):
        self.assertEqual(self.meta.get("license"), "MIT")
        self.assertIn("MIT License", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_progressive_disclosure(self):
        self.assertLess(len(self.text.splitlines()), 220)
        self.assertIn("references/actor-inputs.md", self.body)
        self.assertIn("references/output-fields.md", self.body)
        self.assertIn("references/zillow-data-notes.md", self.body)
        self.assertIn("examples/real-sample-output.json", self.body)
        self.assertIn("examples/home-sample-output.json", self.body)
        self.assertIn("examples/monitor-sample-output.json", self.body)

    def test_public_prose_hygiene(self):
        for path in [
            SKILL_MD,
            ROOT / "README.md",
            ROOT / "llms.txt",
            ROOT / "schema.jsonld",
            SKILL_DIR / "references" / "actor-inputs.md",
            SKILL_DIR / "references" / "output-fields.md",
            SKILL_DIR / "references" / "zillow-data-notes.md",
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"em dash in {path.name}")
            self.assertNotIn("\u2013", text, f"en dash in {path.name}")
            low = text.lower()
            for bad in ("github.io", "stripe.com", "gumroad", "rapidapi",
                        "paypal.com", "api.market", "whop.com", "lemonsqueezy"):
                self.assertNotIn(bad, low, f"{bad} in {path.name}")
            for invisible in ("\u200b", "\u200c", "\u200d", "\ufeff"):
                if path.name != "schema.jsonld":
                    self.assertNotIn(invisible, text, f"invisible char in {path.name}")

    def test_attribution_and_cost(self):
        self.assertIn(ACTOR_URL, self.text)
        self.assertIn(MCP_URL, self.text)
        self.assertIn(STANDBY_URL, self.text)
        self.assertIn("0.005", self.text)
        self.assertIn("0.00005", self.text)
        self.assertIn("maxTotalChargeUsd", self.text)
        self.assertIn("2026-12-29", self.text)
        self.assertIn("maxResults", self.text)
        self.assertIn("pay per event", self.text.lower())

    def test_documented_input_traps(self):
        refs = (SKILL_DIR / "references" / "actor-inputs.md").read_text(encoding="utf-8")
        notes = (SKILL_DIR / "references" / "zillow-data-notes.md").read_text(encoding="utf-8")
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        combined = "\n".join((self.body, refs, notes, out, readme))
        for text in (self.body, refs, readme):
            self.assertIn("maxResults", text)
            self.assertIn("no_results", text)
            self.assertIn("unknown_location", text)
        for needle in ("locations", "minRent", "maxRent", "minBeds", "minBaths",
                       "propertyType", "includeDetails", "onlyChanges", "monitorId",
                       "Uey0VHJQEgFolNG6h", "fefuLSaOvJsHs70rx",
                       "qej7DWFLiuBEi224x", "AgKPRSYe5SaQOC8Ih",
                       "bdDQ4aj7fSlNLpTe2", "jYjzMj4brW0NUAKbF",
                       "uF01Ty8ISHPJIuZPo", "92UnFGNKsEgARAkCC",
                       "Rjp5UiIzCpAb5EEGG", "512", "1024", "1.1.11",
                       "20 pages", "20,000", "4 * maxResults"):
            self.assertIn(needle, combined, needle)
        for needle in ("listingId", "rentMin", "unitsAvailable", "moveInSpecials",
                       "floorPlans", "changeType", "detailsLoaded", "no_results",
                       "unknown_location", "rentDeltaPct"):
            self.assertIn(needle, out, needle)
        self.assertIn("Standby HTTP mode", refs)
        self.assertIn("HTTP 400", refs)
        self.assertIn("Monitoring recipe", notes)
        self.assertIn("Rights, privacy and platform policy", notes)
        self.assertIn("Titles and counts can drift", self.body)

    def test_output_field_table_covers_all_fields(self):
        out = (SKILL_DIR / "references" / "output-fields.md").read_text(encoding="utf-8")
        skill = self.body
        for field in REQUIRED_FIELDS:
            self.assertIn(f"`{field}`", out, field)
            self.assertIn(f"`{field}`", skill, field)


class ScriptTests(unittest.TestCase):
    def args(self, **over):
        base = dict(
            location=[], max_results=10, min_rent=None, max_rent=None,
            min_beds=None, min_baths=None, property_type="any",
            no_details=False, only_changes=False, monitor_id="",
            listing_type="", change_type="", contains="", has_phone=False,
            has_special=False, has_3d_tour=False, details_only=False,
            dedupe_by_id=False, sort="", top=None, max_charge_usd=None,
            memory_mbytes=512, timeout=300, token=None, dry_run=True,
            output=None,
        )
        base.update(over)
        return argparse.Namespace(**base)

    def test_payload_and_validation(self):
        self.assertEqual(q.build_payload(self.args()), {
            "locations": ["Austin, TX"], "includeDetails": True, "maxResults": 10,
        })
        self.assertEqual(q.build_payload(self.args(
            location=[" 78704 ", "Austin, TX", "78704"],
            max_results=5, min_rent=1500, max_rent=4000, min_beds=1,
            min_baths=1, property_type="apartments", no_details=True,
            only_changes=True, monitor_id="austin-2br",
        )), {
            "locations": ["78704", "Austin, TX"],
            "minRent": 1500,
            "maxRent": 4000,
            "minBeds": 1,
            "minBaths": 1,
            "propertyType": "apartments",
            "includeDetails": False,
            "maxResults": 5,
            "onlyChanges": True,
            "monitorId": "austin-2br",
        })
        self.assertEqual(q.build_payload(self.args(
            location=["https://www.zillow.com/homes/for_rent/Austin,-TX_rb/"],
            max_results=1, property_type="any",
        )), {
            "locations": ["https://www.zillow.com/homes/for_rent/Austin,-TX_rb/"],
            "includeDetails": True, "maxResults": 1,
        })
        for bad in (
            dict(location=["   "]),
            dict(location=["https://example.com/rentals"]),
            dict(location=["ftp://zillow.com/rentals"]),
            dict(location=[f"loc-{i}" for i in range(51)]),
            dict(location=["Austin, TX\n78704"]),
            dict(location=["x" * 501]),
            dict(max_results=0),
            dict(max_results=10001),
            dict(min_rent=-1),
            dict(max_rent=1000001),
            dict(min_rent=5000, max_rent=3000),
            dict(min_beds=11),
            dict(min_baths=11),
            dict(property_type="condos"),
            dict(monitor_id="x" * 251),
        ):
            with self.assertRaises(ValueError, msg=str(bad)):
                q.build_payload(self.args(**bad))

    def test_memory_and_start_events(self):
        self.assertEqual(q.effective_memory(128), 512)
        self.assertEqual(q.effective_memory(256), 512)
        self.assertEqual(q.effective_memory(512), 512)
        self.assertEqual(q.effective_memory(1024), 1024)
        self.assertEqual(q.effective_memory(4096), 1024)
        self.assertEqual(q.start_events(512), 1)
        self.assertEqual(q.start_events(1024), 1)
        self.assertEqual(q.start_events(4096), 1)
        with self.assertRaises(ValueError):
            q.effective_memory(64)

    def test_planned_rows_and_cost_cap(self):
        three = {"locations": ["Austin, TX"], "maxResults": 3}
        self.assertEqual(q.planned_max_rows(three), 3)
        self.assertEqual(q.estimate_cost(three, 512), 0.01505)
        self.assertEqual(q.cost_cap(three, None, 512), 0.02005)
        ten = {"locations": ["Austin, TX"], "maxResults": 10}
        self.assertEqual(q.estimate_cost(ten, 512), 0.05005)
        self.assertEqual(q.cost_cap(ten, None, 512), 0.05505)
        monitor = {"locations": ["78704"], "maxResults": 1, "onlyChanges": True}
        self.assertEqual(q.planned_max_rows(monitor), 4)
        self.assertEqual(q.estimate_cost(monitor, 512), 0.02005)
        self.assertEqual(q.cost_cap(monitor, None, 512), 0.02505)
        bigger_monitor = {"locations": ["78704"], "maxResults": 10, "onlyChanges": True}
        self.assertEqual(q.planned_max_rows(bigger_monitor), 40)
        self.assertEqual(q.estimate_cost(bigger_monitor, 512), 0.20005)
        self.assertEqual(q.cost_cap(bigger_monitor, None, 512), 0.20505)
        self.assertEqual(q.cost_cap(three, 0.5, 512), 0.5)
        for cap in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                q.cost_cap(three, cap, 512)

    def test_request_url(self):
        url = q.request_url(0.02005, 300, 512)
        self.assertTrue(url.startswith(
            "https://api.apify.com/v2/acts/benthepythondev~zillow-rentals-scraper/"
            "run-sync-get-dataset-items?"
        ))
        self.assertIn("timeout=300", url)
        self.assertIn("maxTotalChargeUsd=0.02005", url)
        self.assertIn("memory=512", url)
        self.assertIn("memory=1024", q.request_url(0.5, 60, 4096))

    def test_dry_run_cli(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--location", "Austin, TX", "--max-results", "3", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertTrue(out["dry_run"])
        self.assertEqual(out["body"], {
            "locations": ["Austin, TX"], "includeDetails": True, "maxResults": 3,
        })
        self.assertEqual(out["max_total_charge_usd"], 0.02005)
        self.assertEqual(out["estimated_cost_usd"], 0.01505)
        self.assertEqual(out["planned_max_rows"], 3)
        self.assertEqual(out["effective_memory"], 512)
        self.assertEqual(out["actor_start_events"], 1)
        self.assertIn("4 * maxResults", out["note"])
        self.assertIn("$0.005", out["note"])
        self.assertNotIn("APIFY_TOKEN=", proc.stdout)
        self.assertNotIn("Bearer ey", proc.stdout)

        proc = subprocess.run(
            [sys.executable, str(SCRIPT),
             "--location", "78704",
             "--location", "https://www.zillow.com/homes/for_rent/Austin,-TX_rb/",
             "--min-rent", "1500", "--max-rent", "4000",
             "--min-beds", "1", "--min-baths", "1",
             "--property-type", "apartments", "--no-details", "--only-changes",
             "--monitor-id", "austin-78704-rents", "--max-results", "2",
             "--memory-mbytes", "4096",
             "--listing-type", "building", "--change-type", "rent_down,new",
             "--contains", "pool", "--has-phone", "--has-special",
             "--has-3d-tour", "--details-only", "--dedupe-by-id",
             "--sort", "rent-asc", "--top", "5", "--dry-run"],
            capture_output=True, text=True, check=True,
        )
        out = json.loads(proc.stdout)
        self.assertEqual(out["body"], {
            "locations": ["78704",
                          "https://www.zillow.com/homes/for_rent/Austin,-TX_rb/"],
            "minRent": 1500,
            "maxRent": 4000,
            "minBeds": 1,
            "minBaths": 1,
            "propertyType": "apartments",
            "includeDetails": False,
            "maxResults": 2,
            "onlyChanges": True,
            "monitorId": "austin-78704-rents",
        })
        self.assertEqual(out["effective_memory"], 1024)
        self.assertEqual(out["actor_start_events"], 1)
        self.assertEqual(out["planned_max_rows"], 8)
        self.assertEqual(out["estimated_cost_usd"], 0.04005)
        self.assertEqual(out["max_total_charge_usd"], 0.04505)
        self.assertEqual(out["local_filters"], {
            "listing_type": "building",
            "change_types": ["rent_down", "new"],
            "contains": "pool",
            "has_phone": True,
            "has_special": True,
            "has_3d_tour": True,
            "details_only": True,
            "dedupe_by_id": True,
            "sort": "rent-asc",
            "top": 5,
        })

    def test_invalid_options_cli(self):
        cases = [
            (["--location", "   ", "--dry-run"], "must be a city and state"),
            (["--location", "https://example.com/x", "--dry-run"], "zillow.com"),
            (["--location", "Austin, TX", "--max-results", "0", "--dry-run"],
             "between 1 and 10000"),
            (["--location", "Austin, TX", "--min-rent", "5000", "--max-rent", "3000",
              "--dry-run"], "cannot be greater"),
            (["--location", "Austin, TX", "--min-beds", "11", "--dry-run"],
             "between 0 and 10"),
            (["--location", "Austin, TX", "--memory-mbytes", "64", "--dry-run"],
             "at least 128"),
            (["--location", "Austin, TX", "--sort", "bogus", "--dry-run"],
             "sort must be one of"),
            (["--location", "Austin, TX", "--top", "0", "--dry-run"],
             "--top must be at least 1"),
            (["--location", "Austin, TX", "--change-type", "bogus", "--dry-run"],
             "change-type values must be in"),
            (["--location", "Austin, TX", "--monitor-id", "x" * 251, "--dry-run"],
             "at most 250 characters"),
        ]
        for extra, needle in cases:
            proc = subprocess.run(
                [sys.executable, str(SCRIPT)] + extra,
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 2, extra)
            self.assertIn(needle, proc.stderr, extra)
        too_many = []
        for i in range(51):
            too_many += ["--location", f"City {i}, TX"]
        proc = subprocess.run(
            [sys.executable, str(SCRIPT)] + too_many + ["--dry-run"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("at most 50 times", proc.stderr)

    def test_missing_token_exits_2(self):
        env = {k: v for k, v in os.environ.items() if k != "APIFY_TOKEN"}
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--location", "Austin, TX", "--max-results", "1"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("APIFY_TOKEN", proc.stderr)

    def test_local_filters(self):
        row_a = {
            "listingId": "1", "listingType": "building", "name": "Lookout",
            "city": "Austin", "state": "TX", "rentMin": 1330, "bedsMin": 1,
            "unitsAvailable": 42, "phone": "(737) 355-7228",
            "moveInSpecials": ["Ten weeks free"], "has3DTour": False,
            "detailsLoaded": True, "amenities": ["Swimming Pool"],
        }
        row_b = {
            "listingId": "2", "listingType": "building", "name": "Big Valley",
            "city": "Manchaca", "state": "TX", "rentMin": 1392, "bedsMin": 0,
            "unitsAvailable": 63, "phone": "", "moveInSpecials": [],
            "has3DTour": True, "detailsLoaded": False, "amenities": ["Gym"],
        }
        row_c = {
            "listingId": "3", "listingType": "home", "name": "3000 S 5th St",
            "address": "3000 S 5th St, Austin, TX 78704", "city": "Austin",
            "state": "TX", "rentMin": 5000, "bedsMin": 5, "sqft": 1600,
            "unitsAvailable": 1, "phone": "737-388-1859",
            "moveInSpecials": [], "has3DTour": False, "detailsLoaded": True,
            "amenities": [],
        }
        row_d = {
            "listingId": "4", "listingType": "home", "name": "2404 Forest Ave",
            "city": "Austin", "state": "TX", "rentMin": 3000, "bedsMin": 2,
            "sqft": 900, "unitsAvailable": 1, "phone": "512-572-4809",
            "moveInSpecials": [], "has3DTour": False, "detailsLoaded": False,
            "amenities": ["Pool"],
        }
        monitor_row = {
            "listingId": "1", "listingType": "building", "name": "Lookout",
            "rentMin": 1300, "unitsAvailable": 44, "changeType": "rent_down",
            "previousRent": 1330, "currentRent": 1300, "detailsLoaded": True,
        }
        status_row = {"status": "no_results", "message": "none"}
        rows = [row_a, row_b, row_c, row_d, monitor_row, status_row]
        ids = lambda result: [r["listingId"] for r in result]  # noqa: E731
        self.assertEqual(ids(q.local_filters(rows, listing_type="home")), ["3", "4"])
        self.assertEqual(ids(q.local_filters(rows, listing_type="building")),
                         ["1", "2", "1"])
        self.assertEqual(ids(q.local_filters(rows, change_types=["rent_down"])), ["1"])
        self.assertEqual(ids(q.local_filters(rows, change_types=["new", "rent_up"])), [])
        self.assertEqual(ids(q.local_filters(rows, contains="pool")), ["1", "4"])
        self.assertEqual(ids(q.local_filters(rows, contains="forest")), ["4"])
        self.assertEqual(ids(q.local_filters(rows, has_phone=True)),
                         ["1", "3", "4"])
        self.assertEqual(ids(q.local_filters(rows, has_special=True)), ["1"])
        self.assertEqual(ids(q.local_filters(rows, has_3d_tour=True)), ["2"])
        self.assertEqual(ids(q.local_filters(rows, details_only=True)),
                         ["1", "3", "1"])
        self.assertEqual(ids(q.local_filters(rows, dedupe_by_id=True)),
                         ["1", "2", "3", "4"])
        self.assertEqual(ids(q.local_filters(rows, sort="rent-asc")),
                         ["1", "1", "2", "4", "3"])
        self.assertEqual(ids(q.local_filters(rows, sort="rent-desc")),
                         ["3", "4", "2", "1", "1"])
        self.assertEqual(ids(q.local_filters(rows, sort="beds-desc")),
                         ["3", "4", "1", "2", "1"])
        self.assertEqual(ids(q.local_filters(rows, sort="units-desc")),
                         ["2", "1", "1", "3", "4"])
        self.assertEqual(ids(q.local_filters(rows, sort="sqft-desc")),
                         ["3", "4", "1", "2", "1"])
        self.assertEqual(ids(q.local_filters(rows, sort="name")),
                         ["4", "3", "2", "1", "1"])
        self.assertEqual(ids(q.local_filters(rows, top=2)), ["1", "2"])
        self.assertEqual(ids(q.local_filters(rows, has_phone=True, sort="rent-asc",
                                             top=2)), ["1", "4"])
        self.assertEqual(q.local_filters(rows, contains="no-such-text"), [])
        self.assertEqual(q.local_filters([status_row]), [])
        with self.assertRaises(ValueError):
            q.local_filters(rows, sort="bogus")
        with self.assertRaises(ValueError):
            q.local_filters(rows, listing_type="condo")
        with self.assertRaises(ValueError):
            q.local_filters(rows, top=0)
        with self.assertRaises(ValueError):
            q.local_filters(rows, contains="   ")


class BundleTests(unittest.TestCase):
    def test_snapshot_contract(self):
        snap = json.loads((ROOT / "data" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(snap["actor"], "benthepythondev/zillow-rentals-scraper")
        self.assertEqual(snap["store_url"], ACTOR_URL)
        self.assertEqual(snap["actor_id"], "Rjp5UiIzCpAb5EEGG")
        self.assertEqual(snap["name"], "zillow-rentals-scraper")
        self.assertEqual(snap["mcp_url"], MCP_URL)
        self.assertEqual(snap["standby_url"].rstrip("/"), STANDBY_URL.rstrip("/"))
        self.assertEqual(snap["pricing_model"], "PAY_PER_EVENT")
        self.assertTrue(snap["pricing_effective_since"].startswith("2026-10-02"))
        events = {e["event"]: e for e in snap["pricing_events"]}
        self.assertEqual([e["event"] for e in snap["pricing_events"]],
                         ["apify-actor-start", "apify-default-dataset-item"])
        self.assertEqual(events["apify-default-dataset-item"]["price_usd"], 0.005)
        self.assertEqual(events["apify-actor-start"]["price_usd"], 0.00005)
        self.assertEqual(events["apify-default-dataset-item"]["tier_prices_usd"]["GOLD"], 0.00425)
        self.assertEqual(events["apify-actor-start"]["tier_prices_usd"]["GOLD"], 0.0000425)
        self.assertEqual(snap["default_run_options"]["memory_mbytes"], 512)
        self.assertEqual(snap["default_run_options"]["timeout_secs"], 3600)
        self.assertEqual(snap["latest_build"]["build_number"], "1.1.11")
        self.assertEqual(snap["latest_build"]["max_memory_mbytes"], 1024)
        self.assertEqual(len(snap["input_keys"]), 10)
        self.assertEqual(snap["input_max_results"]["minimum"], 1)
        self.assertEqual(snap["input_max_results"]["maximum"], 10000)
        self.assertEqual(snap["input_max_results"]["default"], 10)
        self.assertIn("REAL_ESTATE", snap["categories"])
        self.assertIn("Zillow", snap["title"])
        self.assertTrue(snap["is_public"])
        self.assertFalse(snap["is_deprecated"])
        self.assertTrue(snap["is_listed"])

    def test_effective_pricing_picks_latest_started_entry(self):
        infos = [
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-07-06T22:23:02.738Z",
             "pricingPerEvent": {"actorChargeEvents": {
                 "apify-default-dataset-item": {"eventPriceUsd": 0.004},
             }}},
            {"pricingModel": "PAY_PER_EVENT", "startedAt": "2026-10-02T13:37:20.466Z",
             "pricingPerEvent": {"actorChargeEvents": {
                 "apify-default-dataset-item": {"eventTieredPricingUsd": {
                     "FREE": {"tieredEventPriceUsd": 0.005},
                     "GOLD": {"tieredEventPriceUsd": 0.00425}}},
             }}},
        ]
        info = gs.effective_pricing_info(infos)
        self.assertEqual(info["startedAt"], "2026-10-02T13:37:20.466Z")
        self.assertIsNone(gs.effective_pricing_info([]))
        self.assertEqual(gs.tier_prices({
            "eventTieredPricingUsd": {
                "FREE": {"tieredEventPriceUsd": 0.005},
                "GOLD": {"tieredEventPriceUsd": 0.00425},
            }
        }), {"FREE": 0.005, "GOLD": 0.00425})
        self.assertEqual(gs.tier_prices({"eventPriceUsd": 0.005}), {"FREE": 0.005})

    def test_sample_output(self):
        real = json.loads(
            (SKILL_DIR / "examples" / "real-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(real), 3)
        self.assertEqual([row["listingId"] for row in real],
                         ["2738891304", "2775876226", "1001413708"])
        for row in real:
            self.assertEqual(row["listingType"], "building")
            self.assertTrue(row["detailsLoaded"])
            self.assertGreaterEqual(len(row), 35)
        self.assertEqual(real[0]["name"], "Lookout")
        self.assertEqual(real[0]["rentMin"], 1330)
        self.assertEqual(real[0]["rentMax"], 2780)
        self.assertEqual(real[0]["phone"], "(737) 355-7228")
        self.assertEqual(len(real[0]["floorPlans"]), 15)
        homes = json.loads(
            (SKILL_DIR / "examples" / "home-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(homes), 2)
        self.assertEqual([row["listingId"] for row in homes], ["29476766", "29474865"])
        for row in homes:
            self.assertEqual(row["listingType"], "home")
        self.assertEqual(homes[0]["name"], "3000 S 5th St")
        self.assertEqual(homes[0]["rentMin"], 5000)
        self.assertEqual(homes[0]["bedsMin"], 5)
        self.assertEqual(homes[0]["rentZestimate"], 4411)
        self.assertEqual(homes[1]["name"], "2404 Forest Ave")
        self.assertEqual(homes[1]["brokerName"], "Copland Property Group")
        monitor = json.loads(
            (SKILL_DIR / "examples" / "monitor-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(monitor), 1)
        self.assertEqual(monitor[0]["listingId"], "2747966700")
        self.assertEqual(monitor[0]["changeType"], "new")
        self.assertEqual(monitor[0]["currentRent"], 1334)
        no_changes = json.loads(
            (SKILL_DIR / "examples" / "monitor-no-changes-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(no_changes[0]["status"], "no_results")
        unknown = json.loads(
            (SKILL_DIR / "examples" / "unknown-location-sample-output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(unknown[0]["status"], "unknown_location")
        self.assertEqual(unknown[0]["location"], "Zzqxv, QQ")

    def test_input_examples(self):
        sample = json.loads(
            (SKILL_DIR / "examples" / "input-sample.json").read_text(encoding="utf-8")
        )
        homes = json.loads(
            (SKILL_DIR / "examples" / "input-homes.json").read_text(encoding="utf-8")
        )
        monitor = json.loads(
            (SKILL_DIR / "examples" / "input-monitor.json").read_text(encoding="utf-8")
        )
        unknown = json.loads(
            (SKILL_DIR / "examples" / "input-unknown-location.json").read_text(encoding="utf-8")
        )
        self.assertEqual(sample, {
            "locations": ["Austin, TX"], "maxResults": 3, "includeDetails": True,
        })
        self.assertEqual(homes, {
            "locations": ["78704"], "maxResults": 2, "propertyType": "houses",
            "minRent": 2000, "maxRent": 6000, "includeDetails": True,
        })
        self.assertEqual(monitor, {
            "locations": ["78704"], "maxResults": 1, "onlyChanges": True,
            "monitorId": "ie-skill-selftest-78704", "includeDetails": True,
        })
        self.assertEqual(unknown, {"locations": ["Zzqxv, QQ"], "maxResults": 1})

    def test_schema_jsonld(self):
        schema = json.loads((ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertEqual(schema["@type"], "SoftwareSourceCode")
        self.assertEqual(schema["codeRepository"],
                         "https://github.com/benthepythondev00/zillow-rentals-scraper-skill")
        self.assertEqual(schema["isBasedOn"]["url"], ACTOR_URL)
        self.assertEqual(schema["datePublished"], "2026-12-29")
        self.assertEqual(schema["dateModified"], "2026-12-29")
        self.assertEqual(schema["license"], "https://opensource.org/licenses/MIT")

    def test_docs_install_and_links(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        for text in (readme, llms):
            self.assertIn("npx skills add benthepythondev00/zillow-rentals-scraper-skill", text)
            self.assertIn(ACTOR_URL, text)
            self.assertIn(MCP_URL, text)
        self.assertIn(STANDBY_URL, readme)
        self.assertIn(STANDBY_URL, llms)
        self.assertIn("https://raw.githubusercontent.com/benthepythondev00/zillow-rentals-scraper-skill",
                      llms)

    def test_no_prohibited_links_in_bundle(self):
        bad = ("github.io", "stripe.com", "gumroad.com", "rapidapi.com", "paypal.com",
               "api.market", "whop.com", "lemonsqueezy")
        for path in ROOT.rglob("*"):
            if not path.is_file() or "tests" in path.parts or path.suffix == ".pyc":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for needle in bad:
                self.assertNotIn(needle, text, f"{needle} in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
