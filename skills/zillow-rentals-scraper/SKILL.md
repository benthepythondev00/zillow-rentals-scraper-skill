---
name: zillow-rentals-scraper
description: Search US Zillow rental listings through the Zillow Rentals Scraper Apify Actor and return structured JSON rows with listingId, listingType, url, name, address, city, state, zip, rentMin, rentMax, baseRentMin, baseRentMax, bedsMin, bedsMax, baths, sqft, unitsAvailable, totalUnits, unitTypes, floorPlans, units, phone, moveInSpecials, petPolicy, amenities, scores, priceHistory, rentZestimate and monitor fields changeType, previousRent, currentRent, rentDelta and rentDeltaPct. Use for apartments, houses and townhomes for rent by city, ZIP or pasted Zillow search URL, rent, bed, bath and property-type filters, and scheduled new-listing and rent-drop monitors with onlyChanges and monitorId. Includes a standard-library CLI with local filters, sorting, cost caps and a verified live sample. Needs an Apify token, not a Zillow login.
license: MIT
---

# Zillow Rentals Scraper

## What does this skill return?

The [Zillow Rentals Scraper Apify Actor](https://apify.com/benthepythondev/zillow-rentals-scraper) reads Zillow rental search pages and listing pages for US cities, ZIP codes or pasted Zillow rental search URLs. It returns one JSON row per apartment building or single home for rent, with rent range, base rent, beds, floor plans and individual units, availability, leasing phone, move-in specials, pet policy, amenities, walk, transit and bike scores, and for homes `rentZestimate`, fees, lease terms and rent history. An optional monitor mode returns only new or changed listings with `changeType`, `previousRent`, `currentRent`, `rentDelta` and `rentDeltaPct`. You need an Apify API token. No Zillow account, login, cookie or Zillow API key is needed.

Use this skill for rental market research, comps, apartment availability, leasing-office leads, move-in specials, rent-drop alerts and scheduled new-listing monitors. It does not return homes for sale or sold homes (use the related [Zillow Search Scraper](https://apify.com/benthepythondev/zillow-scraper)), and it does not detect listings that disappeared from Zillow.

## Output fields

Every listing row has a search set of about 24 fields and, when the listing page loads, up to 47 base fields plus monitor fields. Null values are omitted from the row.

| Field group | Fields and meaning | Live example |
| --- | --- | --- |
| Identity | `listingId` (Zillow lot or zpid), `listingType` (`building` or `home`), `name`, `url`, `propertyType` (`BUILDING` or a home type such as `SINGLE_FAMILY`) | `2738891304`, `building`, `Lookout`, `https://www.zillow.com/apartments/austin-tx/lookout/Ch7CPv/` |
| Location | `address`, `street`, `city`, `state`, `zip`, `neighborhood`, `county`, `latitude`, `longitude` | `13059 Four Star Blvd, Austin, TX 78737`, `Hays County`, `30.204426` |
| Rent and size | `rentMin`, `rentMax` (advertised monthly total), `baseRentMin`, `baseRentMax` (before required fees), `bedsMin`, `bedsMax`, `baths`, `sqft`, `unitTypes` (`[{beds, rentFrom}]`), `unitsAvailable`, `totalUnits`, `availableFrom`, `daysOnZillow`, `rentZestimate`, `priceHistory` (`[{date, event, price}]`) | `1330` to `2780`, base `1274` to `2724`, 1 to 3 beds, 42 units available of 241 |
| Floor plans and units | `floorPlans` (`[{name, beds, baths, sqft, rentMin, rentMax, baseRentMin, baseRentMax, availableFrom, leaseTerm, units}]`) and each unit (`{unit, rent, baseRent, sqft, availableFrom}`) | 15 plans and 42 units for Lookout; plan `A1` at `1330` to `1395` |
| Contact and rules | `phone`, `leasingContact`, `agentName`, `brokerName`, `moveInSpecials`, `petPolicy` (`[{type, allowed, monthlyFee, oneTimeFee, deposit, maxNumber}]`), `allowedPets`, `fees` (`[{type, amount}]`), `leaseTerm` | `(737) 355-7228`, one special, cats and dogs allowed at `$20` monthly |
| Content and scores | `amenities`, `description`, `walkScore`, `transitScore`, `bikeScore`, `has3DTour`, `photoCount`, `imageUrl`, `yearBuilt`, `detailsLoaded`, `scrapedAt` | 16 amenities, walk score `40`, 40 photos, `detailsLoaded: true` |
| Monitor fields | `changeType`, `previousRent`, `currentRent`, `rentDelta`, `rentDeltaPct`, `previousUnitsAvailable`, `firstSeen`, `lastSeen` | `new`, `currentRent` `1334`, `firstSeen` `2026-12-29T16:26:29+00:00` |
| Status rows | `status` (`no_results` or `unknown_location`), `message`, `location` | `{"status": "no_results", "message": "The run finished and found no results for this input."}` |

The full table, observed key counts and unit rules are in [references/output-fields.md](references/output-fields.md).

## Setup

1. Get an Apify API token from [Apify Console](https://console.apify.com/account/integrations) and export it as `APIFY_TOKEN`, or sign in with the Apify CLI (`apify login`).
2. Install this skill:

```bash
npx skills add benthepythondev00/zillow-rentals-scraper-skill --skill zillow-rentals-scraper -y
```

3. Or connect through the Apify MCP endpoint:

`https://mcp.apify.com/?tools=benthepythondev/zillow-rentals-scraper`

## How much does a run cost?

Live Store pricing checked on 2026-12-29: pay per event (`PAY_PER_EVENT`), effective since `2026-10-02T13:37:20.466Z`, build `1.1.11`:

| Apify plan | Per saved listing (`apify-default-dataset-item`) | Actor Start (`apify-actor-start`) | 3-listing run | 100-listing run |
| --- | --- | --- | --- | --- |
| Free | `$0.005` | `$0.00005` | `$0.01505` | `$0.50005` |
| Bronze | `$0.00475` | `$0.0000475` | `$0.0142975` | `$0.4750475` |
| Silver | `$0.0045` | `$0.000045` | `$0.013545` | `$0.450045` |
| Gold and above | `$0.00425` | `$0.0000425` | `$0.0127925` | `$0.4250425` |

The live Store markdown twin shows `from $4.25 / 1,000 listings` (the Gold rate). A released run at 512 or 1024 MB bills one start event because build `1.1.11` caps memory at 1024 MB. Saved rows cannot exceed `maxResults`, so the Free-plan ceiling is `maxResults * $0.005 + $0.00005`: 3 listings cost `$0.01505`, 10 cost `$0.05005`, 100 cost `$0.50005` and 1000 cost `$5.00005`. A no-match or unknown-location run saves one status row and still bills one result event plus the start event (`$0.00505` on Free). The bundled CLI adds a `$0.005` buffer, so `--max-results 10` sends `maxTotalChargeUsd=0.05505`. State the estimate before the first paid run and keep the cap.

## Verified limits and traps

Checked against live build `1.1.11` (`92UnFGNKsEgARAkCC`), Actor id `Rjp5UiIzCpAb5EEGG`, the live Store API, the input schema, the Actor source and live runs on 2026-12-29:

1. **Ten optional inputs.** `locations` (array up to 50, default `["Austin, TX"]`), `maxResults` (integer 1 to 10000, default and prefill 10), `minRent` and `maxRent` (0 to 1000000), `minBeds` and `minBaths` (0 to 10), `propertyType` (`any`, `apartments`, `houses`, `townhomes`, default `any`), `includeDetails` (default `true`), `onlyChanges` (default `false`) and `monitorId` (string). No key is required.
2. **Locations accept city-state, ZIP or Zillow URL.** A city or ZIP becomes `https://www.zillow.com/homes/for_rent/<slug>_rb/`. A pasted URL keeps its own filters and ignores the input rent, bed, bath and property-type filters. Blank locations are dropped and a missing list falls back to `Austin, TX`. A non-`zillow.com` URL is skipped.
3. **Unknown places return a status row, not a substitute city.** Live run `bdDQ4aj7fSlNLpTe2` (dataset `JshVbiS5row8UwgbA`) with `{"locations":["Zzqxv, QQ"],"maxResults":1}` saved one row `{"status": "unknown_location", "location": "Zzqxv, QQ", "message": "Zillow knows no place called 'Zzqxv, QQ'. Check the spelling, e.g. 'Austin, TX', or use a ZIP code."}` and charged one start plus one result event.
4. **`maxResults` is a global cap across locations.** It bounds saved listings across all locations, Zillow serves about 820 listings per search (20 pages), and a large city should be split by ZIP code or rent band. The source splits `maxResults` evenly across locations, rounded up.
5. **Default 3-listing run works and is fast.** Live run `Uey0VHJQEgFolNG6h` (dataset `eA1QQ4NRp0a71Bq33`, input `{"locations":["Austin, TX"],"maxResults":3,"includeDetails":true}`, cap `$0.02`) finished `SUCCEEDED` in 3.6 seconds with 3 building rows: Lookout (`2738891304`), Big Valley (`2775876226`) and MAA Quarry Oaks (`1001413708`). It charged `apify-actor-start: 1` and `apify-default-dataset-item: 3`.
6. **Rent filters match any unit in a building.** Live run `uF01Ty8ISHPJIuZPo` with `minRent: 2000`, `maxRent: 5000` and `propertyType: "houses"` returned two `building` rows: Sonora (`rentMin` `1333`) and Avalon Townhome Collection Bee Cave (`2885` to `3000`). Rows show the building-wide range, so a building can appear even when its `rentMin` is below `minRent`. `propertyType` is not a strict row-type filter either; check `listingType` and `propertyType` on the returned rows.
7. **Single homes come back with `listingType: "home"`.** Live run `fefuLSaOvJsHs70rx` (dataset `JMn6EXVgeDiIyNbBu`, input `{"locations":["78704"],"maxResults":2,"propertyType":"houses","minRent":2000,"maxRent":6000,"includeDetails":true}`) returned `3000 S 5th St` (`29476766`, `SINGLE_FAMILY`, `$5000`, 5 beds, 2 baths, 1600 sqft, `rentZestimate` `4411`, 41 days on Zillow, 6 price-history entries) and `2404 Forest Ave` (`29474865`, `$3000`, 2 beds, 1 bath, `brokerName` `Copland Property Group`, 12 price-history entries).
8. **Null fields are omitted, not set to null.** The Actor drops `None` values before saving. Building rows had 35 to 37 keys in the 3-row sample (for example `neighborhood` only on MAA Quarry Oaks), home rows had 33 to 35 keys, and `leasingContact`, `agentName` and `yearBuilt` were absent from all live 2026-12-29 samples. Treat a missing key as "Zillow did not publish it".
9. **`detailsLoaded: false` means search data only.** With `includeDetails: false` a standby call returned 24 keys for Lookout with no `floorPlans`, `phone`, `moveInSpecials`, `petPolicy` or `amenities`. A listing page that fails during a batch run keeps its search values and leaves `detailsLoaded: false`.
10. **`onlyChanges` keeps monitor state in a named key-value store.** The first run saves every listing with `changeType: "new"` and records a snapshot in the key-value store named `zillow-rentals-scraper` under `monitorId` (or an auto hash of locations and filters), up to 20,000 listings per monitor. Later runs compare `rentMin`, `unitsAvailable` and the sorted `moveInSpecials` list and emit `rent_up`, `rent_down`, `availability_change`, `special_added` or `special_removed`. A change in `rentMax` alone is not compared. Keep the same locations, filters, `monitorId` and `includeDetails` between runs.
11. **A quiet monitor run still bills one result event.** Live run `qej7DWFLiuBEi224x` (dataset `X5SJO8F72tUGcyGns`, `monitorId: "ie-skill-selftest-78704"`) saved one `changeType: "new"` row for Fifteen15 South Lamar Apartments (`2747966700`, `currentRent` `1334`). The repeated run `AgKPRSYe5SaQOC8Ih` (dataset `FbjaMnXlqPqZMfaD4`) saved one `{"status": "no_results", "message": "The run finished and found no results for this input."}` row and charged one start plus one result event, though the Actor README says a quiet day costs only the start fee. The bundled CLI prints `[]` with a stderr note for a status row.
12. **One listing can emit several change rows.** `changes_only` appends one row per change found, so a listing whose rent and availability both moved in the same run can appear more than once with different `changeType` values. `previousRent`, `rentDelta`, `rentDeltaPct` and `previousUnitsAvailable` appear when known; the `new` row in run `qej7DWFLiuBEi224x` carried only `changeType`, `currentRent`, `firstSeen` and `lastSeen` because the others were null. Use `--max-charge-usd` when monitoring large feeds.
13. **Standby HTTP mode caps at 20 rows and 10 locations.** GET or POST `https://benthepythondev--zillow-rentals-scraper.apify.actor/` with `Authorization: Bearer <APIFY_TOKEN>`; `locations` is semicolon or newline separated (max 10), `maxResults` is 1 to 20 (default 5), plus `minRent`, `maxRent`, `minBeds`, `minBaths`, `propertyType` and `includeDetails`. Live probe `jYjzMj4brW0NUAKbF` with `locations=Austin, TX&maxResults=1&includeDetails=false` returned HTTP 200 with one 24-key search row and `detailsLoaded: false`. Errors and an empty result return HTTP 400, 404 or 502 and are not charged; `onlyChanges` and `monitorId` are not supported in Standby.
14. **Titles and counts can drift.** Store pricing, build number and schema were read live on 2026-12-29. Re-check `data/actor.json` with `scripts/generate_snapshot.py --check` before quoting prices or limits.

## Quick start with the bundled script

The script uses only the Python standard library. Preview the request and cap without spending:

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location "Austin, TX" --max-results 3 --dry-run
```

Fetch 3 listings and write them to JSON:

```bash
export APIFY_TOKEN=...
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location "Austin, TX" --max-results 3 --output rows.json
```

Fetch single homes in one ZIP and keep the cheapest two:

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location 78704 --max-results 2 --property-type houses \
  --min-rent 2000 --max-rent 6000 --listing-type home --sort rent-asc --top 2
```

Run a saved rent monitor (same input on later runs returns only new or changed rows):

```bash
python3 skills/zillow-rentals-scraper/scripts/query_zillow_rentals.py \
  --location 78704 --max-results 20 --only-changes --monitor-id austin-78704-rents
```

Useful flags: `--location` (repeatable, city state, ZIP or Zillow URL), `--max-results` (1 to 10000, default 10), `--min-rent`, `--max-rent`, `--min-beds`, `--min-baths`, `--property-type`, `--no-details`, `--only-changes`, `--monitor-id`, local filters `--listing-type`, `--change-type`, `--contains`, `--has-phone`, `--has-special`, `--has-3d-tour`, `--details-only`, `--dedupe-by-id`, `--sort`, `--top`, plus `--max-charge-usd`, `--memory-mbytes`, `--timeout`, `--output` and `--dry-run`. Local filters inspect only rows the paid call returned and do not lower its charge.

## Actor inputs

| Key | Type | Default | Notes |
| --- | --- | --- | --- |
| `locations` | array of strings | `["Austin, TX"]` | Up to 50 entries: city and state (`"Austin, TX"`), 5-digit ZIP (`"78704"`) or full Zillow rental search URL. |
| `maxResults` | integer | `10` | 1 to 10000 listings saved across all locations. |
| `minRent` / `maxRent` | integer | none | Monthly USD, 0 to 1000000. Applied to cities and ZIPs, not to pasted URLs. |
| `minBeds` / `minBaths` | integer | none | 0 to 10 minimum bedrooms or bathrooms. |
| `propertyType` | string | `any` | `any`, `apartments`, `houses` or `townhomes`. Verify row `listingType`; see trap 6. |
| `includeDetails` | boolean | `true` | Open each listing page for floor plans, units, phone, specials, pet policy and home history. |
| `onlyChanges` | boolean | `false` | Scheduled monitor mode; keep the same locations, filters, `monitorId` and `includeDetails` between runs. |
| `monitorId` | string | derived | Saved-search name up to 250 sanitized characters; each id keeps its own state. |

## Direct REST example

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~zillow-rentals-scraper/run-sync-get-dataset-items?timeout=300&memory=512&maxTotalChargeUsd=0.05505" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"locations":["Austin, TX"],"maxResults":10}'
```

`timeout`, `memory` and `maxTotalChargeUsd` go in the URL query string, never in the JSON body.

## Workflow

1. Pick locations (city state, ZIP or pasted Zillow URL), filters and `maxResults`. State the cost estimate and keep `maxTotalChargeUsd` in the URL.
2. Run the bundled CLI with `--dry-run` first when unsure, then run live and check that rows carry `listingId`, `listingType` and `detailsLoaded`.
3. Check for a `status` row (`no_results` or `unknown_location`) before treating a run as an empty market.
4. Key rows on `listingId`; use `url` for the Zillow page. For a rent-drop watch, schedule `onlyChanges: true` with a fixed `monitorId` and keep rows whose `changeType` is `rent_down`, `new` or `availability_change`.
5. Follow Zillow terms and privacy law for collected phone numbers and agent names; the Actor is independent and not affiliated with Zillow.

## References

- [references/actor-inputs.md](references/actor-inputs.md): input keys, schema bounds, runtime behavior, retries, routing, Standby mode, live pricing tiers and dated live runs.
- [references/output-fields.md](references/output-fields.md): all listing, building, home, monitor and status fields, observed key sets, null rules and live rows.
- [references/zillow-data-notes.md](references/zillow-data-notes.md): observed Zillow data flow, building and home shapes, monitor recipe, error recovery, rights and related Actors.
- [examples/input-sample.json](examples/input-sample.json) and [examples/real-sample-output.json](examples/real-sample-output.json): the 3-listing Austin run `Uey0VHJQEgFolNG6h` on 2026-12-29.
- [examples/input-homes.json](examples/input-homes.json) and [examples/home-sample-output.json](examples/home-sample-output.json): the 2-home 78704 run `fefuLSaOvJsHs70rx` on 2026-12-29.
- [examples/input-monitor.json](examples/input-monitor.json), [examples/monitor-sample-output.json](examples/monitor-sample-output.json) and [examples/monitor-no-changes-output.json](examples/monitor-no-changes-output.json): monitor runs `qej7DWFLiuBEi224x` and `AgKPRSYe5SaQOC8Ih`.

## Attribution

Built by Ben ([benthepythondev on Apify](https://apify.com/benthepythondev)). Live Actor, pricing and input schema: [Zillow Scraper: Apartments for Rent + Rent Change Monitor](https://apify.com/benthepythondev/zillow-rentals-scraper). This independent project is not affiliated with or endorsed by Zillow. Respect Zillow terms and privacy law when using the data; the collector is the data controller.
