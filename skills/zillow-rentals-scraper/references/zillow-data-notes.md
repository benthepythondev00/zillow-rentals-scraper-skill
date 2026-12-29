# Zillow data notes

The Zillow Rentals Scraper Actor reads Zillow rental search and listing pages over HTTPS with browser-grade TLS fingerprints (`curl_cffi`). It starts direct, moves to an Apify datacenter proxy, then rotates through US residential exits when a request is blocked. It needs no Zillow login, cookie, API key or paid unblocker. This reference explains observed upstream data, building vs home differences, monitor behavior, error recovery, rights and related Actors.

## What the Actor reads

- **Search page:** `https://www.zillow.com/homes/for_rent/<slug>_rb/` (or a pasted Zillow rental URL). The source keeps the text case, replaces whitespace with `-` and leaves comma and hyphen, so `Austin, TX` becomes `https://www.zillow.com/homes/for_rent/Austin,-TX_rb/`. The Actor parses `__NEXT_DATA__` at `searchPageState` and reads `cat1.searchResults.listResults`, `totalResultCount` and `totalPages`.
- **Filtered search API:** `PUT https://www.zillow.com/async-create-search-page-state` with a JSON body `{"searchQueryState": {...}, "wants": {"cat1": ["listResults"]}, "requestId": <page>}`. Filters map to `mp.min`/`mp.max` for monthly rent, `beds.min`, `baths.min` and home-type switches `sf`, `tow`, `mf`, `con`, `land`, `apa`, `manu`, `apco`. Zillow serves at most 20 pages (about 820 listings) per search.
- **Listing detail page:** GET the row `url`. For a building the parser looks for the first `building` object with `floorPlans` or `buildingName`; for a home it looks for `gdpClientCache` (a JSON string) and its `property` object. The page is parsed from `__NEXT_DATA__` without running browser JavaScript.
- **Place lookup:** `https://www.zillowstatic.com/autocomplete/v3/suggestions?q=<location>` before a city or ZIP search. An empty `results` list marks the place as unknown.
- **Monitor state:** Apify named key-value store `zillow-rentals-scraper`, one record per monitor key holding `{"listings": {<listingId>: {"firstSeen", "lastSeen", "snapshot": {rentMin, rentMax, unitsAvailable, specials}}}, "updatedAt": <ISO time>}`. Kept to the most recent 20,000 listings.

Live probes on 2026-12-29: `https://www.zillow.com/robots.txt` answered HTTP 200 and allows `/homes/for_rent/`, `/homes/for_rent/*_p/` and `/homes/apartment-communities/`. `https://www.zillow.com/homes/for_rent/` answered HTTP 403 to a bare non-browser curl, which is why the Actor uses `curl_cffi` browser TLS impersonation and proxy rotation. The terms URL `https://www.zillow.com/corp/Terms.htm` answered HTTP 301 to `https://www.zillow.com/z/corp/terms`, which returned HTTP 403 to the bare probe on 2026-12-29; review Zillow's terms in a browser before high-volume or commercial use.

## Shaped output and why

- **One row per listing:** a building row is a community (with plan and unit detail when `includeDetails` is on); a home row is one single-family, condo or townhome rental. Rows are deduplicated by `listingId` across locations and pages.
- **Nulls are omitted:** the Actor pushes only non-null keys. The base building sample rows had 35 to 37 keys; home rows had 33 to 35 keys. `leasingContact`, `agentName` and `yearBuilt` were absent on all 2026-12-29 sample runs.
- **Rent range can span all units:** a building row's `rentMin` and `rentMax` are the range across every listed plan or unit, and the detail page's plan rents can replace the search values. A rent filter can therefore return a building whose `rentMin` is below `minRent` (Sonora `rentMin` `1333` in a `minRent: 2000` run) because another unit matches.
- **`propertyType` is a Zillow home-type filter, not a strict row filter:** `propertyType: "houses"` on Austin returned two `building` rows (Sonora and Avalon Townhome Collection Bee Cave) in run `uF01Ty8ISHPJIuZPo`. Check `listingType` and `propertyType` on returned rows.
- **Home-only fields:** `baths`, `sqft`, `yearBuilt`, `daysOnZillow`, `rentZestimate`, `availableFrom`, `allowedPets`, `fees`, `leaseTerm`, `priceHistory`, `agentName` and `brokerName` come from the home detail parser. `availableFrom` can also appear on search-only home rows.
- **Building-only fields:** `floorPlans`, `moveInSpecials`, `petPolicy`, `amenities`, `totalUnits`, `walkScore`, `transitScore`, `bikeScore` and `leasingContact` come from the building detail parser. `unitTypes` is `[]` on homes.
- **Scores can be zero:** `walkScore`, `transitScore` and `bikeScore` are saved when `0`; a missing score key means Zillow did not publish one.

## Monitor mode (`onlyChanges` and `monitorId`)

- The monitor key is `monitorId` sanitized to `[a-zA-Z0-9!\-_.'()]` and truncated to 250 characters. With no `monitorId`, the key is `auto-` plus the first 16 hex characters of SHA-256 over the JSON of `minRent`, `maxRent`, `minBeds`, `minBaths`, `propertyType` and `locations`.
- A listing not previously seen produces `{"changeType": "new", "previousRent": null, "currentRent": rentMin, "rentDelta": null, "rentDeltaPct": null}`. Only non-null fields are saved, so the row adds `changeType`, `currentRent`, `firstSeen` and `lastSeen`.
- A changed listing compares `rentMin`, `unitsAvailable` and the sorted `moveInSpecials` list. `rentMax` and other fields are not diffed. Rent change emits `rent_up` when `rentMin` rose and `rent_down` when it fell, with `previousRent`, `currentRent`, `rentDelta` and `rentDeltaPct`. Availability emits `availability_change` with `previousUnitsAvailable`. Specials emit `special_added` and `special_removed`.
- One listing with several changes emits one row per change in the same run, all sharing `firstSeen`/`lastSeen`. When a detail page failed (`detailsLoaded` false), the previous specials list is kept so a failed page does not look like ended specials.
- Unchanged listings are not saved and not charged. If nothing changed, the run ends `SUCCEEDED` with one `no_results` status row, which is billed as one result event (observed in run `AgKPRSYe5SaQOC8Ih`). Removed listings are not reported.
- Keep the same locations, filters, `monitorId` and `includeDetails` between runs. A first run with a new `monitorId` saves every listing as `new`.

## Monitoring recipe

1. Pick locations and filters, for example `{"locations": ["78704"], "maxResults": 20, "onlyChanges": true, "monitorId": "austin-78704-rents"}`.
2. Run the bundled CLI with `--dry-run` to see the cap, then run live. The first run returns every listing as `new`.
3. Save the input as an Apify Task and schedule it daily or weekly with a `maxTotalChargeUsd` cap that covers the worst case (`4 * maxResults * $0.005 + $0.00005` on Free at 512 MB, plus a small buffer).
4. Filter later runs for `changeType` values such as `rent_down`, `new` or `availability_change`, key rows on `listingId` and keep `url` and `scrapedAt`.
5. Use ZIP codes or rent bands for large cities because one search serves about 820 listings and a new listing only shows up as `new` when it fits inside `maxResults`.

## Error recovery

| Symptom | Cause | Action |
| --- | --- | --- |
| One row with `status: no_results` | No matching listings, or no changes in monitor mode | Widen filters or check spelling; do not count the status row as a listing |
| One row with `status: unknown_location` | Autocomplete did not know the place, or first search page had no region | Use `City, ST` or a 5-digit ZIP; the Actor never substitutes another location |
| Row has `detailsLoaded: false` | Listing page failed or `includeDetails` was false | Row keeps search values; rerun with `includeDetails: true` or read the listing URL directly |
| Run fails with `Zillow blocked every connection route` | Every direct, datacenter and residential route was blocked or dry for every location | Retry later; no data was saved for that run |
| Fewer rows than `maxResults` | Zillow blocked a page mid-run, area has fewer listings, or the ~820-per-search ceiling was hit | Split large cities by ZIP or rent band |
| Standby HTTP 400 `invalid_input` | Missing `locations`, more than 10 locations, `maxResults` above 20, `minRent` above `maxRent`, or unknown `propertyType` | Fix the parameter; errors are not charged |
| Standby HTTP 404 `no_results` | Standby caps at 20 rows and 10 locations and returns 404 when no rows match | Relax filters; not charged |
| Standby HTTP 502 or 504 | Zillow could not be read in time | Retry later; not charged |

## Rights, privacy and platform policy

- This package is maintained by `benthepythondev` and is not affiliated with or endorsed by Zillow. Zillow is a trademark of its owner; no Zillow branding or media is packaged here.
- The Actor reads public Zillow rental listing pages without logging in or bypassing a paywall. Zillow's terms of use and robots directives and applicable privacy law govern how you use the data; check them for your situation.
- Listing rows can include leasing office phone numbers, agent names and broker names. The Actor README's FAQ states that phone numbers and agent names are business contact details and that privacy and marketing rules such as GDPR, CCPA and CAN-SPAM still apply to outreach, and Zillow's terms of use apply to use of the data. The collector is the data controller.
- Photo URLs in `imageUrl` point to `photos.zillowstatic.com`. Respect image rights and Zillow terms before republishing photos.
- No paid placement, outreach, account change or Store listing edit is part of this skill package. All live runs were capped with `maxTotalChargeUsd` and documented in [references/actor-inputs.md](actor-inputs.md).

## Related Apify Actors

Checked HTTP 200 on 2026-12-29:

- [Zillow Search Scraper](https://apify.com/benthepythondev/zillow-scraper): homes for sale and sold
- [Zillow Detail Scraper](https://apify.com/benthepythondev/zillow-detail-scraper): property details by URL, ZPID or address
- [Zillow Rentals API](https://apify.com/benthepythondev/zillow-rentals-api): Zillow rentals as JSON via Standby
- [Zumper Rental Scraper](https://apify.com/benthepythondev/zumper-rental-scraper): apartments and houses with rent-change and new-listing monitoring
- [HotPads Rental Scraper](https://apify.com/benthepythondev/hotpads-rental-scraper): HotPads rentals with a lead score
- [Apartments.com Rent Monitor](https://apify.com/benthepythondev/apartments-com-rent-monitor): units, specials and rent changes per property
- [Rent.com Scraper](https://apify.com/benthepythondev/rent-com-scraper): Rent.com listings with a value score
- [PadMapper Rental Scraper](https://apify.com/benthepythondev/padmapper-rental-scraper): PadMapper rental listings
- [Redfin Rental Scraper](https://apify.com/benthepythondev/redfin-rental-scraper): Redfin rental listings with a value score
- [Craigslist Real Estate Scraper](https://apify.com/benthepythondev/craigslist-real-estate-scraper): owner-posted rentals and sales

## Official links

- Zillow robots.txt checked HTTP 200 on 2026-12-29: https://www.zillow.com/robots.txt
- Zillow terms URL (HTTP 403 to a bare non-browser probe; read in a browser): https://www.zillow.com/z/corp/terms
- Zillow rental search example from live run `Uey0VHJQEgFolNG6h`: https://www.zillow.com/apartments/austin-tx/lookout/Ch7CPv/
- Apify Actor page: https://apify.com/benthepythondev/zillow-rentals-scraper
- Apify MCP endpoint: https://mcp.apify.com/?tools=benthepythondev/zillow-rentals-scraper
- Apify Console API tokens: https://console.apify.com/account/integrations
- Apify Actor run API: https://docs.apify.com/api/v2#/reference/actors/run-collection/run-sync-get-dataset-items
- Apify Standby docs: https://docs.apify.com/platform/actors/running/standby
