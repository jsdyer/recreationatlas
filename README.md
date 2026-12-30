# Recreation Atlas

Find recorded courts, fields, recreation spaces and parks in communities across Canada. Switch to [US · Recreation.gov](https://coolcode.ca/recreationatlas/?view=us) for a nationwide federal directory. Free to use, without an account or ads. Searches run in your browser after the selected local data file loads.

<!-- coolcode:guide -->
Choose Load street map to see all matching locations. Select a number to zoom in or browse records at the same spot. Use Fit results to return to the full set. Find a facility across Canada or open the Toronto drop-in schedule. Filter the city’s published times by date, activity, district or facility and check the course title and ages. Times use the Toronto time zone. Confirm cancellations and admission with the city before leaving.
For historical outdoor skating reports in Montréal, open Rink Weather and compare two parks by winter. Check the city for today’s conditions.
Switch to US · Recreation.gov to search by park, town, activity or listing ID. Filter by state, agency, activity or listing type. Find nearby starts a new search around the selected point. Distances are straight-line miles. Check dates, access and availability on Recreation.gov.
Open Recreation prices to split rink fees across players, compare lift tickets, ski rentals or pottery memberships, and find snowshoe loans. Ice history shows posted and proposed rates by fee year. Meadow Trove supplies prices and lending terms from selected operators. Compare saved editions to see differences. A new listing or a corrected source alone does not establish a price change.
<!-- /coolcode:guide -->

## Street map
The optional map uses a local copy of Leaflet 1.9.4 (licence in `web/vendor/LEAFLET-LICENSE`). Opening it requests street tiles from OpenStreetMap, which receives the viewed area and your IP address. Following a direct OpenStreetMap link shares that point. Search text stays in your browser unless you share the search URL. No device location permission is requested.

All filtered records with usable coordinates in the selected directory appear, including matches beyond the first page of cards. A number groups nearby pins at the current zoom. Records without coordinates remain searchable. Locations are source estimates and may identify a site rather than a particular entrance. Check access and status with the publisher.

## Data and attribution

Statistics Canada’s 2026 version of the Open Database of Sports and Recreational Facilities combines municipal and other sources. Coverage, accessibility information and operating status vary. Statistics Canada and the local source providers, Open Government Licence – Canada. Listings may be incomplete or out of date. The displayed retrieval date records when CoolCode downloaded the dataset, rather than when each source record was originally observed.

### US · Recreation.gov

The [Recreation Information Database](https://ridb.recreation.gov/download) supplies facilities, areas and relationships. The [RIDB API](https://ridb.recreation.gov/docs) supplies activity and agency labels via GET /api/v1/activities and /api/v1/organizations, using the apikey header only in the collector. See the [RIDB agreement](https://ridb.recreation.gov/access-agreement-ridb). CoolCode runs independently. The site publishes a derived place index without private credentials, contact information, descriptions or media. It never forwards visitor queries to RIDB. Opening a listing link visits Recreation.gov and may include the listing name.

The collector keeps enabled named facilities and recreation areas as separate records and joins activities and organizations by entity type and ID. ParentRecAreaID identifies the larger area, so a search for a park can also return its campgrounds. A physical address takes priority over a default address. The state filter uses that address even when it belongs to an office. Listings without a usable state remain under State unlisted. Missing coordinates, agency names or activities do not disqualify a listing. A few US-managed places are abroad. Unit counts include overnight and day-use campsite records by FacilityID, excluding management entries. Reservable is a directory flag. Only the operator can confirm openings on a specific date.

The export date comes from the facilities file in the ZIP. Updated is the individual source record date. The checked timestamp in [status.json](https://coolcode.ca/recreationatlas/us-data/status.json) records successful collection in UTC. Older snapshots remain in Git history. A weekly refresh can include source edits and deletions, so counts vary.

## Refresh and publication

Install GDAL with SQLite spatial functions (`gdal-bin` on Debian) for the manual inventory import. The importer uses ST_PointOnSurface on each original geometry and transforms EPSG:3347 to longitude and latitude. The build checks each community file against the SHA-256 saved with its compressed coordinates in `web/data/locations`, then adds the matching locations to the published community file. Keep the inventory and coordinates together when updating. Ordinary builds and Toronto updates do not need GDAL.

Run `python3 scripts/refresh.py` to download and validate the source dataset and regenerate `web/data/`. The optional `--file` argument for file-based sources accepts a previously downloaded official dataset. The national recreation download is approximately 269 MB and is processed locally. Failed source validation stops the refresh. Inspect the resulting changes, run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Commit the source and data updates, then push `main`; the Pages workflow builds and publishes the site.

## Expand or customize

The source imports cover the published records and partition them by place where practical. The starting place, query, related links and static examples live in `web/config.json`. Change or add an example using the same group code and a query that produces real source records. Run the build again to regenerate the result pages and project sitemap. A saved example reflects the downloaded source edition and should be refreshed when the underlying records change.

The application is static. Visitors need no API key. The national inventory refresh is manual. The separate Toronto collector checks daily. The selected source file is downloaded from CoolCode when a visitor chooses a place; the search query stays in the browser.


### US directory settings

Add an example to `examples` in `web/ridb-config.json`, such as `["Oregon camping", {"state":"OR","type":"Campground"}]`. Adjust `pageSize` or the positive values in `radiusMiles` there. Filters follow all listings in the export. Search terms are matched locally across listing names, parent areas, towns, states, IDs, activities and agencies. Shared links store filters in the URL fragment. Find nearby clears the filters and uses the selected listing as the centre, with the first configured radius in miles. It excludes the selected listing and uses great-circle distance between published points. Apply optional filters after choosing a centre.

To refresh, configure the Actions repository secret `RIDB_API_KEY` and run **Refresh Recreation.gov directory** from the Actions tab on main. The weekly Tuesday 09:19 UTC `ridb-refresh.yml` job runs `python3 scripts/ridb.py`, validates completeness and publishes `web/us-data/` through `pages.yml`. The job retains the previous snapshot on failure. Keep these files separate from the Canadian import. For local edits run the tests, build and browser check listed above, then push the reviewed changes to main and verify both tabs. To regenerate the guard, run `python3 scripts/add_schedule_guard.py --repository jsdyer/recreationatlas .github/workflows/dropin-refresh.yml .github/workflows/ridb-refresh.yml`.

[Rink Weather](https://coolcode.ca/rinkweather/) pairs historical Montréal opening reports with airport temperatures.

## Toronto drop-in schedules

Open [Toronto drop-in swim and skate times](https://coolcode.ca/recreationatlas/places/toronto-drop-in/) for the city’s published dates. The site defaults to sessions still scheduled today in Toronto. A past or future edition opens on an available date and labels its coverage. The facility directory remains available across Canada.

The [City of Toronto drop-in dataset](https://open.toronto.ca/dataset/registered-programs-and-drop-in-courses-offering/) publishes separate course and location tables under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-license/). The collector joins location IDs, uses the original activity and age restrictions, and expands only matching weekdays between the start and end dates. Scheduled sessions can change and admission or capacity is confirmed by the operator.

Each swim or skate row must match one venue by `Location ID`. Many sessions can use the same venue. A blank or repeated venue key or a session without a matching venue stops the refresh before it replaces the saved schedule. The export's `_id` only numbers rows within that file.

Run `python3 scripts/toronto_dropin.py` to refresh the Toronto snapshot. Review the source dates and regenerate the project with `python3 scripts/build.py`. The offline build emits one file per date, a venue directory, a small check-and-count file, the static example and its sitemap entry. The daily `dropin-refresh.yml` workflow also accepts manual dispatch and publishes via `pages.yml`. No key is needed. Changes to the city's section labels can be reviewed in `SECTIONS` in the collector.

### Navigation on subpages

Keep the CoolCode tool home link and search on independently opened records
and guides. Pages without the shared layout use `/assets/tool-finder.js` alone,
which adds no visit counter. After editing a template, run
`python3 scripts/build.py` and publish through the existing main branch
workflow. Check a nested page on CoolCode after deployment.

### Community and facility filters

In the Canadian directory, type part of a community name and choose one of the matching places. Accents are optional. Facility type uses the source’s exact facility field. Option counts are community totals before free-text search. Clear search and type keeps that community selected. The map, cards and shared link all use the same filters. The optional `type` parameter augments the existing `area` and `q` link. Switching communities resets the facility type.

## Recreation prices

[Compare ice, tickets and studio plans](https://coolcode.ca/recreationatlas/prices/). The 27 December 2026 capture comprises 106 arena or municipal rate listings, 78 ski hills (77 after the RED Mountain correction) and 82 studio plans. Click a location's operator link for the actual conditions. The datasets represent selected published listings. No assumptions about missing prices, complete provincial coverage or a national average are appropriate. For example, Vancouver's $130.56 prime minor-sport entitlement rate divided among 15 players is $8.70 each before tax. West End Rink has a separate rate. Youth and general rates have different eligibility and time windows.

Original CSVs from [Meadow Trove](https://meadowtrove.com/open-data) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with independent collection dates and operator links. Credit [Ice Rental Real Prices](https://ice.meadowtrove.com/minor-hockey-ice-rates/), [Ski Hill Real Prices](https://ski.meadowtrove.com/canada/) and [Pottery Studio Real Prices](https://clay.meadowtrove.com/). CoolCode sorts, indexes and adapts the tables, computes medians, divides posted hourly prices by the selected number of players and compares editions. Ski ticket bounds use posted prices. Studio monthly equivalents come from Meadow Trove and can include tax when explicitly extra. No monthly estimate is made for an unknown period. Different plans can have very different inclusions. The initial ski coverage excludes Quebec and southern Ontario.

[Ice history](https://coolcode.ca/recreationatlas/prices/#history) uses the fee years published by municipalities. Its first edition has 205 hourly rates in 23 municipalities covering 2025 through 2030. Choose a rate category and a town to compare years. A proposed fee is unapproved. The day a posted fee starts appears only when the source supplies it. Coverage favours municipalities publishing multiple years and can overrepresent increases. Credit [Ice Rental Real Prices](https://ice.meadowtrove.com/ice-rate-changes-2027/).

[Ski rentals](https://coolcode.ca/recreationatlas/prices/#rentals) compares posted full-day adult and child sets and part-day adult prices. Check ages, helmet costs and older price pages. [Snowshoe loans](https://coolcode.ca/recreationatlas/prices/#snowshoes) distinguishes stated free loans, donations and unknown fees. Check deposits, membership requirements and availability. Credit Ski Hill Real Prices for [rental prices](https://ski.meadowtrove.com/rentals-and-lessons/) and [snowshoe lenders](https://ski.meadowtrove.com/free-snowshoe-loans/). All six tables are adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

[Lift tickets](https://coolcode.ca/recreationatlas/prices/#ski) omit RED Mountain from the five editions preceding the corrected 29 December 2026 listing. That includes the first two captures on 29 December. An outdated table supplied the earlier figures. The first reliable range from the ticket store is $109.10–$198. Whistler Blackcomb joined the sample on 29 December at $218–$367 before GST. Its [booking calendar](https://ski.meadowtrove.com/cheapest-ways-to-ski/#whistler) illustrates why advance purchases can cost less. The first edition containing Ottawa Outdoor Gear Library and Niagara Falls Public Library covers 119 snowshoe lenders.

### Expand or customize price coverage

The offline build versions the price page’s stylesheet, script, comparison module and archive index by their contents. This keeps new tabs usable for returning visitors. The build applies the RED Mountain correction only in staging, preserves the raw copies in Git and recalculates edition hashes, date bounds and counts. The CSVs and JSON served at both the updated and bookmarked paths omit the superseded observation. Check `publish_ski_history` in `scripts/price_page.py` when reviewing source corrections.

The price-refresh workflow checks daily at 11:17 UTC or via Run workflow. Run `python3 scripts/prices.py` from the checkout to check the publisher manually. For a new archive only, `--seed DIR` reads the original named downloads. Review the URL patterns and required columns in `scripts/prices.py` when the publisher changes format. No venue allowlist is needed. The collector discovers season-specific links and the fixed multi-year ice history link on the source page and rejects missing files, duplicate keys, invalid prices, older editions or coverage losses above 15%. It validates all six inputs together before writing. If the ice history file grows beyond the overview count, it must retain every previous municipality, rate and year combination and match both the rate and municipality counts next to the [publisher’s CSV link](https://ice.meadowtrove.com/ice-rate-changes-2027/#data). This check verified the expansion to 227 rates across 25 municipalities on 30 December 2026. Other discrepancies stop the refresh. Review unexpected drops or format changes before adjusting those checks. The normal build is offline.

The current status at `web/data/prices/status.json` records the UTC check time. Each distinct edition saves the original CSV and a sorted JSON copy in its activity folder. Stable filenames include the Halifax capture date and a content fingerprint. Identical data in a different row order do not create an edition. A new source check date can create a new edition without a price change. Select an edition and an older baseline to compare like-for-like prices. Matching uses province, town and venue name with a fixed rate field. Changed plan, tax, season-label or eligibility text prevents a numeric change. Different amounts with the same check date are excluded from numerical changes. A missing match can be a rename. An observed difference can be a correction. The high at Nakiska first appeared as $169 on 28 December 2026 for the holiday period from 25 December through 3 January. That observation is excluded from numerical changes against the earlier $158 high.

The original series start on 27 December 2026. Earlier operator dates in the separate ice history come from published schedules. Each unique history row uses municipality, province, rate category and fee year. The history and snowshoe tabs let readers switch saved editions without computing a change between them. Keep the original CSV, normalized JSON and index together when publishing. Run the tests and offline build above, then push the reviewed changes to main for deployment.

Run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Commit all new archive files with the index. Push main for a Pages deployment. Automated refreshes commit verified data and dispatch pages.yml. The schedule guard includes all three collectors.
