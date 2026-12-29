# Output fields

Every row returned by the [Zillow Rentals Scraper Actor](https://apify.com/benthepythondev/zillow-rentals-scraper) is a JSON object. Building rows (`listingType: "building"`) and home rows (`listingType: "home"`) share a base of search and detail fields; home rows add home-only fields and omit building-only fields. The Actor removes `null` values before saving, so a missing key means Zillow did not publish that value for the listing. A run with no listing rows saves one status row (`status` `no_results` or `unknown_location`) instead.

## Live key counts on 2026-12-29

- **Building row with details on:** 35 to 37 keys across the 3 rows of run `Uey0VHJQEgFolNG6h` (Lookout 36, Big Valley 35, MAA Quarry Oaks 37). The 24-key search-only Standby row lacks the detail fields listed below as "detail only".
- **Home row with details on:** 33 to 35 keys across the 2 rows of run `fefuLSaOvJsHs70rx` (`29476766` 35 keys, `29474865` 33 keys).
- **Monitor row:** the base row plus `changeType`, `firstSeen`, `lastSeen` and whichever of `previousRent`, `currentRent`, `rentDelta`, `rentDeltaPct`, `previousUnitsAvailable` are non-null.

## Field table

| Field | Type | Where | Meaning | Live example |
| --- | --- | --- | --- | --- |
| `listingId` | string | building, home | Zillow lot id for a building or zpid for a home | `2738891304`, `29476766` |
| `listingType` | string | building, home | `building` or `home` | `building` |
| `name` | string | building, home | Building name or home street address | `Lookout`, `3000 S 5th St` |
| `url` | string | building, home | Zillow detail page URL | `https://www.zillow.com/apartments/austin-tx/lookout/Ch7CPv/` |
| `address` | string | building, home | Full address line | `13059 Four Star Blvd, Austin, TX 78737` |
| `street` | string | building, home | Street part | `13059 Four Star Blvd` |
| `city` | string | building, home | City name | `Austin` |
| `state` | string | building, home | Two-letter state code | `TX` |
| `zip` | string | building, home | ZIP code | `78737` |
| `neighborhood` | string | building only | Neighborhood name when published | `McNeil` |
| `county` | string | building, home | County name | `Hays County`, `Travis County` |
| `latitude` | number | building, home | Decimal latitude (WGS 84) | `30.204426` |
| `longitude` | number | building, home | Decimal longitude (WGS 84) | `-97.98428` |
| `propertyType` | string | building, home | `BUILDING` for buildings; Zillow home type for homes | `BUILDING`, `SINGLE_FAMILY` |
| `rentMin` | integer | building, home | Lowest advertised monthly total rent | `1330` (home `5000`) |
| `rentMax` | integer | building, home | Highest advertised monthly total rent | `2780` (home `5000`) |
| `baseRentMin` | integer | building | Lowest base rent before required monthly fees | `1274` |
| `baseRentMax` | integer | building | Highest base rent before fees | `2724` |
| `bedsMin` | integer | building, home | Lowest bedroom count (0 is a studio) | `1` (home `5`) |
| `bedsMax` | integer | building, home | Highest bedroom count | `3` (home `5`) |
| `baths` | number | home (search can fill building too) | Bathroom count | `2` |
| `sqft` | number | home (search can fill building too) | Square footage | `1600` |
| `unitsAvailable` | integer | building, home | Available unit count (1 for a home) | `42` |
| `totalUnits` | integer | building | Total building units when published | `241` |
| `availableFrom` | string | home (search only) | Earliest move-in date `YYYY-MM-DD` or `now` | `2027-01-01` |
| `daysOnZillow` | integer | home | Days listed on Zillow | `41` |
| `rentZestimate` | integer | home | Zillow rent estimate | `4411` |
| `unitTypes` | array | building, home | `[{beds, rentFrom}]` summary of rents per bedroom count; `[]` on homes | `[{"beds": 1, "rentFrom": 1330}]` |
| `floorPlans` | array | building, detail only | `[{name, beds, baths, sqft, rentMin, rentMax, baseRentMin, baseRentMax, availableFrom, leaseTerm, units}]` | plan `A1`, 1 bed, 1 bath, 568 sqft, `1330` to `1395`, `12 Months` |
| `floorPlans[].units` | array | building, detail only | `[{unit, rent, baseRent, sqft, availableFrom}]` | `Unit 2317`, rent `1330`, base `1274`, `568` sqft, `2026-12-07` |
| `phone` | string | building, home, detail only | Leasing office or listing phone | `(737) 355-7228`, `737-388-1859` |
| `leasingContact` | string | building, detail only | Contact name from contact info when present | absent in all 2026-12-29 samples |
| `agentName` | string | home, detail only | Listing agent name when present | absent in all 2026-12-29 samples |
| `brokerName` | string | home, detail only | Brokerage or property manager when present | `Copland Property Group` |
| `moveInSpecials` | array of strings | building, detail only | Move-in special descriptions | `["Lease Today and Enjoy up to 10 WEEKS FREE! ..."]` |
| `petPolicy` | array | building, detail only | `[{type, allowed, monthlyFee, oneTimeFee, deposit, maxNumber}]` | `{"type": "cats", "allowed": true, "monthlyFee": 20, "oneTimeFee": 400, "deposit": null, "maxNumber": 2}` |
| `allowedPets` | array of strings | home, detail only | Zillow allowed-pets labels | `["Cats", "Dogs", "Small Dogs"]` |
| `fees` | array | home, detail only | `[{type, amount}]` as text | `[{"type": "Deposit", "amount": "$3,000"}]` |
| `leaseTerm` | string | home, detail only | Lease term text | `1 Year`, `Contact For Details` |
| `amenities` | array of strings | building, detail only | Deduplicated amenity labels, capped at 60 | `["Dryer", "Washer", "Club House: Clubhouse With WiFi In Common Areas", ...]` |
| `description` | string | building, home, detail only | Listing description text | `Hill Country character, inside and out...` |
| `walkScore` | integer | building, detail only | Walk Score | `40` |
| `transitScore` | integer | building, detail only | Transit Score | `0` |
| `bikeScore` | integer | building, detail only | Bike Score | `22` |
| `has3DTour` | boolean | building, home, detail only | 3D tour flag | `false` |
| `photoCount` | integer | building, home, detail only | Photo count from the listing page | `40` |
| `imageUrl` | string | building, home | Lead photo URL from Zillow | `https://photos.zillowstatic.com/fp/...-p_e.jpg` |
| `yearBuilt` | integer | home, detail only | Year built when present | absent in all 2026-12-29 samples |
| `priceHistory` | array | home, detail only | Last 20 `{date, event, price}` events | `{"date": "2026-11-17", "event": "Listed for rent", "price": 5000}` |
| `detailsLoaded` | boolean | building, home | True when the listing page was read and merged | `true` |
| `scrapedAt` | string | building, home | UTC ISO timestamp when the row was written | `2026-12-29T16:25:37+00:00` |
| `changeType` | string | monitor | `new`, `rent_up`, `rent_down`, `availability_change`, `special_added`, `special_removed` | `new` |
| `previousRent` | integer | monitor | `rentMin` from the previous run when a rent move occurred | `null` on a `new` row |
| `currentRent` | integer | monitor | `rentMin` of this run | `1334` |
| `rentDelta` | number | monitor | `currentRent - previousRent` | `-75` in the Actor test |
| `rentDeltaPct` | number | monitor | `rentDelta / previousRent * 100`, rounded to 2 decimals | `-5.0` in the Actor test |
| `previousUnitsAvailable` | integer | monitor | Available unit count before an `availability_change` | `27` |
| `firstSeen` | string | monitor | UTC timestamp when this `listingId` first entered the monitor | `2026-12-29T16:26:29+00:00` |
| `lastSeen` | string | monitor | UTC timestamp of this run | `2026-12-29T16:26:29+00:00` |
| `status` | string | status row | `no_results` or `unknown_location` | `no_results` |
| `message` | string | status row | Human-readable status message | `The run finished and found no results for this input.` |
| `location` | string | status row | The unknown-location input that produced the row | `Zzqxv, QQ` |

## Null and omission rules

- **Nulls are dropped before saving.** `main.py` pushes `{key: value for key, value in row.items() if value is not None}`. A key appears only when Zillow returned a non-null value and the Actor parsed it. Do not read a missing `phone`, `neighborhood`, `baths`, `sqft`, `yearBuilt`, `leasingContact` or `agentName` as zero or false.
- **Empty arrays are kept.** `unitTypes: []` on homes is saved. Detail fetch failure leaves the row without detail keys and with `detailsLoaded: false`.
- **`rentMin` / `rentMax` can be corrected by the detail page.** The building detail parser replaces the search summary rent range with the plan rents when plans are found, and replaces `unitsAvailable` with the building summary's available unit count when present.
- **`baths` and `sqft` on building rows.** Search normalization can attach them from the search card, but in the 2026-12-29 3-row sample no building row carried `baths` or `sqft`; floor-plan values sit inside `floorPlans[]`.
- **`availableFrom` vs floor plans.** Home rows can have a top-level `availableFrom`; building rows carry availability dates inside `floorPlans` and `floorPlans[].units` (`now` or a `YYYY-MM-DD` date).
- **`petPolicy.deposit`** can be `null` inside an otherwise present pet entry (for example Lookout's cat entry has `deposit: null`); nested nulls are not stripped.
- **Monitor fields are partially null.** Only non-null change keys are saved, so a `new` row has `changeType`, `currentRent`, `firstSeen`, `lastSeen` while a `rent_down` row adds `previousRent`, `rentDelta` and `rentDeltaPct` and an `availability_change` row adds `previousUnitsAvailable`.

## Live sample rows

From run `Uey0VHJQEgFolNG6h` on 2026-12-29 (build `1.1.11`, input `{"locations":["Austin, TX"],"maxResults":3,"includeDetails":true}`, dataset `eA1QQ4NRp0a71Bq33`):

- Row 1: `listingId` `2738891304`, `listingType` `building`, `name` `Lookout`, `address` `13059 Four Star Blvd, Austin, TX 78737`, `rentMin` `1330`, `rentMax` `2780`, `baseRentMin` `1274`, `baseRentMax` `2724`, `bedsMin` `1`, `bedsMax` `3`, `unitsAvailable` `42`, `totalUnits` `241`, `phone` `(737) 355-7228`, 15 floor plans, 42 units across those plans, one move-in special, 2 pet-policy entries, 16 amenities, `walkScore` `40`, `transitScore` `0`, `bikeScore` `22`, `photoCount` `40`, `detailsLoaded` `true`.
- Row 2: `listingId` `2775876226`, `listingType` `building`, `name` `Big Valley`, `address` `2115 Big Valley Dr, Manchaca, TX 78652`, `rentMin` `1392`, `rentMax` `2722`, `bedsMin` `0`, `bedsMax` `3`, `unitsAvailable` `63`, `totalUnits` `303`, 20 floor plans, 63 units, 1 special, 2 pet entries, 17 amenities, `photoCount` `30`.
- Row 3: `listingId` `1001413708`, `listingType` `building`, `name` `MAA Quarry Oaks`, `address` `6263 McNeil Dr, Austin, TX 78729`, `rentMin` `986`, `rentMax` `1726`, `bedsMin` `1`, `bedsMax` `3`, `unitsAvailable` `27`, `totalUnits` `533`, `neighborhood` `McNeil`, 9 floor plans, 27 units, 1 special, 3 pet entries, 44 amenities, `photoCount` `19`.

From run `fefuLSaOvJsHs70rx` on 2026-12-29 (input `{"locations":["78704"],"maxResults":2,"propertyType":"houses","minRent":2000,"maxRent":6000,"includeDetails":true}`, dataset `JMn6EXVgeDiIyNbBu`):

- `3000 S 5th St` (`29476766`): `listingType` `home`, `propertyType` `SINGLE_FAMILY`, `rentMin` `5000`, `rentMax` `5000`, `bedsMin` `5`, `bedsMax` `5`, `baths` `2`, `sqft` `1600`, `unitsAvailable` `1`, `availableFrom` `2027-01-01`, `daysOnZillow` `41`, `rentZestimate` `4411`, `allowedPets` `["Cats", "Dogs", "Small Dogs"]`, `fees` `[{"type": "Deposit", "amount": "$5,000"}]`, `leaseTerm` `1 Year`, `priceHistory` 6 entries, `photoCount` `31`, `phone` `737-388-1859`.
- `2404 Forest Ave` (`29474865`): `listingType` `home`, `propertyType` `SINGLE_FAMILY`, `rentMin` `3000`, `rentMax` `3000`, `bedsMin` `2`, `bedsMax` `2`, `baths` `1`, `unitsAvailable` `1`, `daysOnZillow` `40`, `rentZestimate` `2987`, `fees` `[{"type": "Deposit", "amount": "$3,000"}]`, `leaseTerm` `Contact For Details`, `priceHistory` 12 entries, `brokerName` `Copland Property Group`, `phone` `512-572-4809`.

From monitor run `qej7DWFLiuBEi224x` on 2026-12-29 (`monitorId` `ie-skill-selftest-78704`, dataset `X5SJO8F72tUGcyGns`):

- Row 1: `listingId` `2747966700`, `listingType` `building`, `name` `Fifteen15 South Lamar Apartments`, `address` `1515 S Lamar Blvd, Austin, TX 78704`, `rentMin` `1334`, `rentMax` `3009`, `unitsAvailable` `27`, `neighborhood` `Zilker`, `changeType` `new`, `currentRent` `1334`, `firstSeen` and `lastSeen` `2026-12-29T16:26:29+00:00`, 41 keys total.

From the immediate repeat run `AgKPRSYe5SaQOC8Ih` (dataset `FbjaMnXlqPqZMfaD4`):

- Row 1: `{"status": "no_results", "message": "The run finished and found no results for this input."}`.

From unknown-location run `bdDQ4aj7fSlNLpTe2` (dataset `JshVbiS5row8UwgbA`):

- Row 1: `{"status": "unknown_location", "location": "Zzqxv, QQ", "message": "Zillow knows no place called 'Zzqxv, QQ'. Check the spelling, e.g. 'Austin, TX', or use a ZIP code."}`.

The committed JSON files are under [examples/](../examples); the full row for each sample is in `real-sample-output.json`, `home-sample-output.json`, `monitor-sample-output.json`, `monitor-no-changes-output.json` and `unknown-location-sample-output.json`.

## Downstream checks

- Key rows on `listingId` and keep `url` and `scrapedAt` for traceability.
- Check `detailsLoaded` before relying on `floorPlans`, `phone`, `moveInSpecials` or `petPolicy`.
- Treat missing keys as not published; never infer a phone, agent or amenity.
- In monitor mode a single run can emit several rows for one `listingId`; group by `listingId` and read every `changeType`.
- Drop objects whose `status` is `no_results` or `unknown_location` before counting listings.
- Escape `description` and other text before rendering in HTML; contact phone numbers and agent names are personal or business contact data subject to privacy and marketing rules.
