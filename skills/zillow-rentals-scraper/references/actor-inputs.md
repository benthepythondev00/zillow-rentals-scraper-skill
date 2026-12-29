# Actor inputs

The [Zillow Rentals Scraper Actor](https://apify.com/benthepythondev/zillow-rentals-scraper) (`benthepythondev/zillow-rentals-scraper`, Actor id `Rjp5UiIzCpAb5EEGG`) reads 10 optional keys. Bounds and defaults below come from the live build `1.1.11` input schema (`92UnFGNKsEgARAkCC`, finished `2026-12-20T18:01:43.998Z`), the live Store API and the Actor source in the `api_selling` checkout, checked on 2026-12-29.

| Key | Type | Default | Live bounds and behavior |
| --- | --- | --- | --- |
| `locations` | array of strings | `["Austin, TX"]` | Up to 50 items. Each item is a city and state (`"Austin, TX"`), a 5-digit ZIP (`"78704"`) or a full Zillow rental search URL. Trimmed, blanks dropped. Missing or empty list falls back to `Austin, TX`. |
| `maxResults` | integer | `10` in the schema, prefill `10` | 1 to 10000 listings saved across all locations. The schema default is 10, while the source fallback when the key arrives missing or 0 is 20 (`main.py`); send `maxResults` explicitly. Zillow serves about 820 listings per search (20 pages). |
| `minRent` | integer | none | 0 to 1000000 monthly USD. Applied as Zillow filterState key `mp.min`. Description says listings with a unit at or above this rent. |
| `maxRent` | integer | none | 0 to 1000000 monthly USD. Applied as Zillow filterState key `mp.max`. |
| `minBeds` | integer | none | 0 to 10. Applied as `beds.min`. Leave empty for any, including studios. |
| `minBaths` | integer | none | 0 to 10. Applied as `baths.min`. |
| `propertyType` | string | `any` | `any`, `apartments`, `houses` or `townhomes`. Maps to Zillow home-type switches: `apartments` keeps `apa`, `apco`, `con`; `houses` keeps `sf`; `townhomes` keeps `tow`; `any` leaves the home types untouched. |
| `includeDetails` | boolean | `true` | Open each listing page for floor plans, units, leasing phone, move-in specials, pet policy, amenities, scores, photo count and home rent history. Set `false` for faster search-only rows with `detailsLoaded: false`. |
| `onlyChanges` | boolean | `false` | For scheduled runs. The first run saves every listing and remembers it in the named key-value store `zillow-rentals-scraper`. Later runs save only listings that are new or whose rent, available units or move-in specials changed. Keep the same locations, filters, `monitorId` and `includeDetails` between runs. |
| `monitorId` | string | derived | Saved-search name, for example `austin-2br-under-2500`. Sanitized to `[a-zA-Z0-9!\-_.'()]` and cut to 250 characters. Empty: derived from locations and the scope filters (`minRent`, `maxRent`, `minBeds`, `minBaths`, `propertyType`) as `auto-<sha256 prefix 16>`. |

There are no required keys and no other inputs. Sorting, URL-pattern matching, phone presence and text search are not inputs; filter returned rows locally.

## Runtime defaults and clamping

- **Locations:** `locations = [str(x).strip() for x in (inp.get("locations") or []) if str(x).strip()][:50]`. If empty, `locations = ["Austin, TX"]`. City and ZIP values become `https://www.zillow.com/homes/for_rent/<slug>_rb/` where runs of whitespace become `-` and comma and hyphen stay safe (`Austin, TX` becomes `/homes/for_rent/Austin,-TX_rb/`). A value starting with `http` is used unchanged only when `urlparse(location).hostname` ends with `zillow.com`; other URLs are skipped.
- **maxResults:** source clamps to `min(max(1, int(inp.get("maxResults") or 20)), 10000)`. If the run has a `maxTotalChargeUsd` cap, `budget_limit()` reduces the limit to the number of result events the cap covers.
- **Location split:** locations are processed in order; remaining `maxResults` is split evenly across remaining locations, rounded up (`share = -(-(remaining) // (remaining_locations))`). Rows are deduplicated by `listingId`, preserving first seen order.
- **Filters:** apply only to city and ZIP locations. A pasted Zillow URL keeps the filters already in the URL (`filters = {}` for pasted URLs).
- **Unknown places:** before searching, the Actor asks Zillow's autocomplete (`https://www.zillowstatic.com/autocomplete/v3/suggestions?q=<location>`). If the lookup returns an empty list, or the first search page has no result state or no region selection, the Actor pushes `{"status": "unknown_location", "location": <location>, "message": "Zillow knows no place called '<location>'. Check the spelling, e.g. 'Austin, TX', or use a ZIP code."}` instead of another city's listings. A failed autocomplete request counts as known.
- **No listing rows:** when the run finishes cleanly with zero pushes (no matches, or `onlyChanges` found no changes), the `_no_results_row` wrapper pushes one status row `{"status": "no_results", "message": "The run finished and found no results for this input."}`. The run ends `SUCCEEDED` and that row is billed as one result event.
- **Blocked:** when every connection route fails for a location, that location is skipped. If no location answered, the run raises `Zillow blocked every connection route for this run. No data was saved; please try again.` and fails.

## Request mapping and retries

1. **Search page:** GET `https://www.zillow.com/homes/for_rent/<slug>_rb/` (or the pasted URL), parsing the `__NEXT_DATA__` JSON at `searchPageState`.
2. **Filtered search:** for city and ZIP locations with filters, PUT `https://www.zillow.com/async-create-search-page-state` with `searchQueryState` carrying `filterState` entries for rent (`mp`), beds, baths and home-type switches, plus pagination. The Actor reads up to 20 pages, using the page total to estimate when the area has more rentals than Zillow will serve.
3. **Listing details:** with `includeDetails` true and at least one row, the Actor GETs each listing `url` (concurrency 5) and parses `__NEXT_DATA__` (`building` object or `gdpClientCache` property). A building row gains floor plans, units, phone, specials, pet policy, amenities, total units, walk/transit/bike scores and photo count, and the page's plan rents and available unit count can correct the search summary. A home row gains baths, sqft, year built, rent estimate, days on Zillow, availability date, lease term, allowed pets, fees, price history, agent and broker names. If a page fails, the row keeps its search values and `detailsLoaded: false`.
4. **Routing:** `curl_cffi` sessions impersonate browsers. Routes are tried in order: `chrome` direct, `chrome` datacenter proxy, then US residential proxy exits with fingerprints `chrome`, `safari18_0_ios` and `chrome131_android`. A route is kept until blocked (HTTP 403, 429, 500 or above, or a Zillow captcha page). After 4 consecutive dry routes the request is treated as blocked. Each request has a 40-second timeout.

## Pricing, cost math and charge cap

Live public Store pricing checked on 2026-12-29: `PAY_PER_EVENT`, effective `2026-10-02T13:37:20.466Z`, build `1.1.11`:

- `apify-actor-start` titled `Actor Start`: `$0.00005` Free, `$0.0000475` Bronze, `$0.000045` Silver, `$0.0000425` Gold. One-time event charged per GB of Actor memory with a one-event minimum.
- `apify-default-dataset-item` titled `Listing`: `$0.005` Free, `$0.00475` Bronze, `$0.0045` Silver, `$0.00425` Gold. Charged for every saved row, including `no_results` and `unknown_location` status rows.

The public Store API lists the four tiers above, and the markdown twin shows `from $4.25 / 1,000 listings` (the Gold rate). The authenticated owner pricing record in `actor_pricing.json` also declares Platinum and Diamond at the same rates as Gold (`$0.00425` per listing and `$0.0000425` per start event). The Store README summarizes the same table as Free `$5.00`, Starter `$4.75`, Scale `$4.50` and Business and above `$4.25` per 1,000 listings.

Build `1.1.11` declares `maxMemoryMbytes: 1024` and no `minMemoryMbytes`; the live default run option is 512 MB. Every allowed memory setting up to 1024 MB bills one `apify-actor-start` event, confirmed at 512 MB on every 2026-12-29 run.

Worst-case Free formula used by the CLI:

```
cost = 0.00005 * start_events
     + 0.005 * planned_rows
```

`planned_rows` is `maxResults` for a normal run, and `4 * maxResults` for an `onlyChanges` run because `changes_only` can append up to four rows per listing (rent move, availability change, special added, special removed). The schema accepts up to 10000 listings.

Examples on Free:

| Input shape | Worst-case estimate | Live result on 2026-12-29 |
| --- | --- | --- |
| `maxResults: 3`, normal run | `$0.01505` | 3 rows, charged 1 start + 3 result events |
| `maxResults: 10` (default) | `$0.05005` | Not run as a separate live sample |
| `maxResults: 100` | `$0.50005` | Not run as a separate live sample |
| `maxResults: 1`, `onlyChanges: true` | `$0.02005` (4 change rows max) | Run 1: 1 new row, 1 start + 1 item; run 2: 1 sentinel row, 1 start + 1 item |
| Unknown location, `maxResults: 1` | `$0.00505` | 1 `unknown_location` row, 1 start + 1 item |
| Explicit `--max-charge-usd 0.02` | cap `$0.02` | 3-listing sample used `maxTotalChargeUsd=0.02` |

The bundled CLI adds a `$0.005` buffer to the computed cap (one listing price) unless `--max-charge-usd` is given. `maxTotalChargeUsd` goes in the URL query string, never in the JSON body.

## Standby HTTP mode

The Actor sets `usesStandbyMode: true`. With an Apify API token:

- Host: `https://benthepythondev--zillow-rentals-scraper.apify.actor/`
- Method: GET with query parameters or POST with a JSON body (or query plus body; body wins on duplicate keys).
- Auth: `Authorization: Bearer <APIFY_TOKEN>`.
- Parameters: `locations` or `location` (semicolon or newline separated, JSON array, or repeated keys; up to 10 locations per call), `maxResults` (1 to 20, default 5), `minRent`, `maxRent`, `minBeds`, `minBaths` (0 to 10), `propertyType` (`any`, `apartments`, `houses`, `townhomes`) and `includeDetails` (boolean). `onlyChanges` and `monitorId` are not read in Standby.
- Answers: HTTP 200 with a JSON array of up to 20 rows; HTTP 400 `invalid_input`; HTTP 404 `no_results`; HTTP 502 `upstream_error`; HTTP 504 `upstream_timeout`; HTTP 413 `body_too_large`. Errors and an empty result are not charged; a 200 answer charges one result event per returned row.
- Readiness probe: sending header `x-apify-container-server-readiness-probe` returns HTTP 200 `{"status": "ready"}`. Requests without a token return HTTP 401 `api-token-missing` at the Apify edge.

Live Standby probe on 2026-12-29 (`jYjzMj4brW0NUAKbF`, 512 MB): GET `?locations=Austin,%20TX&maxResults=1&includeDetails=false` returned HTTP 200 with one row for Lookout (`2738891304`), 24 keys, `detailsLoaded: false`, `rentMin` `1330`, `rentMax` `2655`. The run record showed `apify-actor-start: 1` and `apify-default-dataset-item: 0` at read time.

## Verified live checks

All checks used build `1.1.11` (`92UnFGNKsEgARAkCC`), the live default tag on 2026-12-29, at 512 MB memory.

- **Sample run `Uey0VHJQEgFolNG6h`** (16:25:35Z to 16:25:39Z, input `{"locations":["Austin, TX"],"maxResults":3,"includeDetails":true}`, dataset `eA1QQ4NRp0a71Bq33`, cap `$0.02`): `SUCCEEDED`, 3 building rows for Lookout (`2738891304`), Big Valley (`2775876226`) and MAA Quarry Oaks (`1001413708`), charged `apify-actor-start: 1` and `apify-default-dataset-item: 3`. The 3 rows are the committed sample.
- **Filtered houses run `uF01Ty8ISHPJIuZPo`** (16:26:18Z to 16:26:25Z, input `{"locations":["Austin, TX"],"maxResults":2,"propertyType":"houses","minRent":2000,"maxRent":5000,"includeDetails":true}`, dataset `53pugxbHQXV8oXTGW`, cap `$0.01505`): `SUCCEEDED`, 2 rows, both `listingType: "building"` (Sonora `2775090570` and Avalon Townhome Collection Bee Cave `2750004238`), charged `apify-actor-start: 1` and `apify-default-dataset-item: 2`. Shows `propertyType: houses` and rent filters are not a row-level guarantee.
- **Home run `fefuLSaOvJsHs70rx`** (16:27:32Z to 16:27:38Z, input `{"locations":["78704"],"maxResults":2,"propertyType":"houses","minRent":2000,"maxRent":6000,"includeDetails":true}`, dataset `JMn6EXVgeDiIyNbBu`, cap `$0.01505`): `SUCCEEDED`, 2 `listingType: "home"` rows (`29476766` and `29474865`), charged `apify-actor-start: 1` and `apify-default-dataset-item: 2`. The 2 rows are the committed home sample.
- **Monitor run 1 `qej7DWFLiuBEi224x`** (16:26:26Z to 16:26:30Z, input `{"locations":["78704"],"maxResults":1,"onlyChanges":true,"monitorId":"ie-skill-selftest-78704","includeDetails":true}`, dataset `X5SJO8F72tUGcyGns`, key-value store `SJGlUwIGeayueXFGM`, cap `$0.01005`): `SUCCEEDED`, 1 row for Fifteen15 South Lamar Apartments (`2747966700`) with `changeType: "new"`, `currentRent` `1334`, `firstSeen` and `lastSeen` `2026-12-29T16:26:29+00:00`, charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`.
- **Monitor run 2 `AgKPRSYe5SaQOC8Ih`** (16:26:31Z to 16:26:34Z, same input, dataset `FbjaMnXlqPqZMfaD4`, cap `$0.01005`): `SUCCEEDED`, 1 row `{"status": "no_results", "message": "The run finished and found no results for this input."}`, charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`. Unchanged listings were not saved, but the sentinel row is billed as one result event.
- **Unknown location `bdDQ4aj7fSlNLpTe2`** (16:28:07Z to 16:28:09Z, input `{"locations":["Zzqxv, QQ"],"maxResults":1}`, dataset `JshVbiS5row8UwgbA`, cap `$0.01005`): `SUCCEEDED`, 1 `unknown_location` row, charged `apify-actor-start: 1` and `apify-default-dataset-item: 1`.
- **Standby probe `jYjzMj4brW0NUAKbF`** (started 16:38:01Z, 512 MB): HTTP 200 with 1 search-only row of 24 keys as described above.
- **Store stats during checks:** before these checks the Actor record showed 16 builds, 764 total runs, 5 total users, 0 users in the last 30 days, 3 in 90 days, 23 public runs in 30 days (all `SUCCEEDED`), 0 ratings and 0 bookmarks. After the checks the record showed 771 total runs with the same user counts; the verification runs above account for 7 of them.

## Direct API example

```bash
curl -sS -X POST \
  "https://api.apify.com/v2/acts/benthepythondev~zillow-rentals-scraper/run-sync-get-dataset-items?timeout=300&memory=512&maxTotalChargeUsd=0.05505" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"locations":["Austin, TX"],"maxResults":10}'
```

The response is a JSON array of dataset rows in Actor order. A status result is a single object with `status` `no_results` or `unknown_location` instead of a listing row.

## Before scaling

Re-run `python3 scripts/generate_snapshot.py --check` and check the live Actor page. Watch the cap, inspect `detailsLoaded` on returned rows, and remember that every list visible on the Actor page (`locations` and `propertyType`) maps to Zillow request filters that do not strictly remove every building row from a `houses` search.
