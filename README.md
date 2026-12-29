# Zillow Rentals Scraper: Agent Skill (SKILL.md + skills.sh) for coding agents

Zillow Rentals Scraper is an Apify Actor that returns live US rental listings from Zillow as normalized JSON rows. It reads a city and state, a 5-digit ZIP or a pasted Zillow rental search URL, then opens each listing page and returns apartment buildings and single homes for rent with rent range, base rent, beds and baths, floor plans and individual units, availability, leasing phone, move-in specials, pet policy, amenities, walk, transit and bike scores, rent history and a scheduled change monitor. This repository packages the Actor as a portable agent skill (`skills/zillow-rentals-scraper/SKILL.md`) so Claude Code, Cursor, Codex, Gemini CLI and other agents that load Agent Skills can pull Zillow rental data, compare neighborhoods and run rent-drop alerts without writing the request code.

The skill teaches an agent when to use the Actor, which 10 input keys it reads, live pricing, the building and home row shapes, how `detailsLoaded`, `no_results` and `unknown_location` behave, how `onlyChanges` state works, and how to filter and sort returned rows locally. The bundled Python script uses only the standard library, validates every input and memory setting, computes the worst-case charge cap, calls the Apify REST API, filters, sorts and dedupes rows, and can write JSON to a file.

## Install

```bash
npx skills add benthepythondev00/zillow-rentals-scraper-skill --skill zillow-rentals-scraper -y
```

Requires an Apify API token in `APIFY_TOKEN` for live runs. A dry run needs no token. No Zillow account, login, cookie or Zillow API key is needed.

## Quick start

```bash
export APIFY_TOKEN=...
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location "Austin, TX" --max-results 3
```

Preview the exact request and charge cap without spending:

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location "Austin, TX" --max-results 3 --dry-run
```

Search single homes in one ZIP with rent filters and keep the cheapest two:

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location 78704 --max-results 2 --property-type houses \
  --min-rent 2000 --max-rent 6000 --listing-type home --sort rent-asc --top 2
```

Run a saved rent monitor:

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location 78704 --max-results 20 --only-changes --monitor-id austin-78704-rents
```

Local filters run after the Actor returns rows and do not lower its charge. The CLI prints `[]` with a stderr note when the Actor saves a `no_results` or `unknown_location` status row instead of listings.

## What does a live run return?

On 2026-12-29, live runs on build `1.1.11` (`92UnFGNKsEgARAkCC`, Actor `benthepythondev/zillow-rentals-scraper`, Actor id `Rjp5UiIzCpAb5EEGG`, 512 MB) returned:

- Run `Uey0VHJQEgFolNG6h` (dataset `eA1QQ4NRp0a71Bq33`, input `{"locations":["Austin, TX"],"maxResults":3,"includeDetails":true}`, cap `$0.02`): `SUCCEEDED` in 3.6 seconds with 3 building rows: Lookout (`2738891304`, rent `$1330` to `$2780`, 42 of 241 units available, 15 floor plans, 42 units, phone `(737) 355-7228`, 16 amenities), Big Valley (`2775876226`, `$1392` to `$2722`, 63 of 303 units) and MAA Quarry Oaks (`1001413708`, `$986` to `$1726`, 27 of 533 units, neighborhood `McNeil`). Charged `apify-actor-start: 1` and `apify-default-dataset-item: 3`.
- Run `fefuLSaOvJsHs70rx` (dataset `JMn6EXVgeDiIyNbBu`, input `{"locations":["78704"],"maxResults":2,"propertyType":"houses","minRent":2000,"maxRent":6000,"includeDetails":true}`, cap `$0.01505`): `SUCCEEDED` with 2 `home` rows: `3000 S 5th St` (`29476766`, `$5000`, 5 beds, 2 baths, 1600 sqft, `rentZestimate` `4411`, 6 price-history entries) and `2404 Forest Ave` (`29474865`, `$3000`, 2 beds, 1 bath, `brokerName` `Copland Property Group`, 12 price-history entries). Charged `apify-actor-start: 1` and `apify-default-dataset-item: 2`.
- Run `qej7DWFLiuBEi224x` (dataset `X5SJO8F72tUGcyGns`, input `{"locations":["78704"],"maxResults":1,"onlyChanges":true,"monitorId":"ie-skill-selftest-78704","includeDetails":true}`, cap `$0.01005`): `SUCCEEDED` with 1 `changeType: "new"` row for Fifteen15 South Lamar Apartments (`2747966700`, `currentRent` `1334`, 27 units available). Charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`.
- Run `AgKPRSYe5SaQOC8Ih` (dataset `FbjaMnXlqPqZMfaD4`, same input): `SUCCEEDED` with one sentinel row `{"status": "no_results", "message": "The run finished and found no results for this input."}`, charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`. Unchanged listings are skipped, but the sentinel row is still billed as one result event.
- Run `bdDQ4aj7fSlNLpTe2` (dataset `JshVbiS5row8UwgbA`, input `{"locations":["Zzqxv, QQ"],"maxResults":1}`): `SUCCEEDED` with one `{"status": "unknown_location", ...}` row, charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`.
- Standby probe `jYjzMj4brW0NUAKbF`: GET `?locations=Austin,%20TX&maxResults=1&includeDetails=false` on `https://benthepythondev--zillow-rentals-scraper.apify.actor/` returned HTTP 200 with one 24-key search row (`detailsLoaded: false`).

Key traps verified against the live Actor:

- **Rent and property-type filters are not row guarantees.** Run `uF01Ty8ISHPJIuZPo` with `propertyType: "houses"`, `minRent: 2000`, `maxRent: 5000` returned two `building` rows, and Sonora had `rentMin` `1333`. A rent filter can match one unit inside a building whose lowest rent is outside the range.
- **Null fields are omitted.** Rows had 35 to 37 keys for buildings and 33 to 35 keys for homes in the samples; `leasingContact`, `agentName` and `yearBuilt` were absent from every 2026-12-29 sample. Missing means Zillow did not publish it.
- **A quiet monitor run still costs one result event.** The Actor README says a quiet day costs only the start fee, but the second live monitor run saved one `no_results` sentinel row and charged `apify-actor-start: 1` plus `apify-default-dataset-item: 1` (`$0.00505` total on Free).
- **One changed listing can emit several change rows.** Rent move, availability change, special added and special removed each append a row, so the CLI uses `4 * maxResults` as the worst-case monitor estimate.
- **`maxResults` schema default is 10 while the source fallback is 20** when the key is missing or 0. Always pass `maxResults` explicitly. Zillow serves about 820 listings per search (20 pages).

## What is inside

| File | Contents |
| --- | --- |
| [skills/zillow-rentals-scraper/SKILL.md](skills/zillow-rentals-scraper/SKILL.md) | Skill instructions with YAML frontmatter (`name`, description, `license: MIT`), field table, setup, live pricing, 14 verified limits and traps, CLI quick start, input table, workflow and attribution. |
| [skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py](skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py) | Standard-library CLI: validates all 10 Actor inputs and memory (512 to 1024 MB), estimates worst-case cost with a `$0.005` buffer, enforces `maxTotalChargeUsd`, calls the Apify REST API, filters, sorts, dedupes, drops status rows with a stderr note and supports `--top` and `--output`. |
| [skills/zillow-rentals-scraper/references/actor-inputs.md](skills/zillow-rentals-scraper/references/actor-inputs.md) | The 10 input keys, schema and runtime defaults, request mapping, retries and routing, Standby mode, live pricing tiers, cost math and dated live runs. |
| [skills/zillow-rentals-scraper/references/output-fields.md](skills/zillow-rentals-scraper/references/output-fields.md) | All building, home, monitor and status fields, observed key counts, null and omission rules, and live sample rows. |
| [skills/zillow-rentals-scraper/references/zillow-data-notes.md](skills/zillow-rentals-scraper/references/zillow-data-notes.md) | Observed Zillow data flow, building vs home shapes, monitor recipe, error recovery, rights notes and related Actors. |
| [skills/zillow-rentals-scraper/examples/](skills/zillow-rentals-scraper/examples) | Inputs and live output rows for the 3-building sample, the 2-home sample, the monitor pair, the unknown-location status row and the home filters. |
| [scripts/generate_snapshot.py](scripts/generate_snapshot.py) | Refreshes `data/actor.json` from the public Apify Store API and latest build definition, picks the effective pricing record and fails on drift with `--check`. |
| [schema.jsonld](schema.jsonld) | Schema.org `SoftwareSourceCode` metadata for this skill repository. |
| [tests/test_skill.py](tests/test_skill.py) | Offline checks for frontmatter, prose hygiene, documented traps, field coverage, CLI validation, memory limits, cost caps, dry-run JSON, local filters, sorting, snapshot contract, sample rows, JSON-LD, install docs and prohibited links. |

## Verify locally

```bash
python3 -m unittest discover -s tests -v
python3 scripts/generate_snapshot.py --check
```

The test suite is offline. `generate_snapshot.py --check` calls the public Apify Store API and the build endpoint, and confirms the committed metadata, effective pricing, input bounds, memory limits and build version still match the live Actor.

## Cost and limits

The Actor is pay per event effective `2026-10-02T13:37:20.466Z`. The public Store API and markdown twin list four plan tiers: `$0.005` per saved listing and `$0.00005` per Actor Start on Free, `$0.00475` and `$0.0000475` Bronze, `$0.0045` and `$0.000045` Silver, `$0.00425` and `$0.0000425` Gold. The Store markdown shows `from $4.25 / 1,000 listings`. The authenticated owner record and `actor_pricing.json` also declare Platinum and Diamond at the Gold rate. Build `1.1.11` caps memory at 1024 MB, so every allowed memory setting bills one start event; the Actor record's default run memory is 512 MB.

Saved rows cannot exceed `maxResults` in a normal run, so the Free-plan ceiling is `maxResults * $0.005 + $0.00005`: `$0.01505` for 3 listings, `$0.05005` for the default 10, `$0.50005` for 100 and `$5.00005` for 1000. In `onlyChanges` mode a changed listing can produce up to four rows (rent move, availability change, special added, special removed), so the bundled CLI uses `4 * maxResults` as the worst-case estimate: `$0.02005` for `maxResults: 1`, `$0.20005` for 10. It adds a `$0.005` buffer, so `--max-results 10` sends `maxTotalChargeUsd=0.05505`. A no-match, quiet monitor or unknown-location run saves one status row and bills one result event plus the start event (`$0.00505` on Free). State the estimate before the first run and keep the cap.

Behaviors worth knowing before relying on a result:

- `locations` accepts up to 50 city-state names, 5-digit ZIPs or Zillow rental search URLs. A pasted URL keeps its own filters and ignores the input rent, bed, bath and property-type filters.
- `maxResults` accepts 1 to 10000, schema default 10, source fallback 20 if missing or 0. Zillow serves about 820 listings per search (20 pages); split large cities by ZIP or rent band.
- `includeDetails` defaults to true and opens each listing page with concurrency 5; a failed listing page keeps the search row with `detailsLoaded: false`.
- `onlyChanges` stores state in the named key-value store `zillow-rentals-scraper`, keyed by `monitorId` or an auto hash of locations and filters, up to 20,000 listings per monitor. It compares `rentMin`, `unitsAvailable` and `moveInSpecials`; a `rentMax` change alone does not trigger a row, and removed listings are not reported.
- Standby HTTP mode caps at 20 rows and 10 locations, defaults `maxResults` to 5 and ignores `onlyChanges` and `monitorId`.
- Zillow rental pages are public listing data, but phone numbers and agent names are business contact details. Zillow's terms of use and privacy law govern outreach; the Actor and this skill are independent and not affiliated with Zillow.

## Attribution and live product

Built and maintained by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Run the Actor, read live pricing, or connect it through Apify MCP:

- Actor page: https://apify.com/benthepythondev/zillow-rentals-scraper
- MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/zillow-rentals-scraper
- Apify Console API tokens: https://console.apify.com/account/integrations
- Zillow robots.txt: https://www.zillow.com/robots.txt
- Related Apify Actors: [Zillow Search Scraper](https://apify.com/benthepythondev/zillow-scraper), [Zillow Detail Scraper](https://apify.com/benthepythondev/zillow-detail-scraper), [Zillow Rentals API](https://apify.com/benthepythondev/zillow-rentals-api), [Zumper Rental Scraper](https://apify.com/benthepythondev/zumper-rental-scraper), [HotPads Rental Scraper](https://apify.com/benthepythondev/hotpads-rental-scraper), [Apartments.com Rent Monitor](https://apify.com/benthepythondev/apartments-com-rent-monitor), [Rent.com Scraper](https://apify.com/benthepythondev/rent-com-scraper), [PadMapper Rental Scraper](https://apify.com/benthepythondev/padmapper-rental-scraper), [Redfin Rental Scraper](https://apify.com/benthepythondev/redfin-rental-scraper), [Craigslist Real Estate Scraper](https://apify.com/benthepythondev/craigslist-real-estate-scraper).
