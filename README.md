# Recreation Atlas

Find recorded courts, fields, recreation spaces and parks in communities across Canada. Free to use, without an account or ads. Searches run in your browser after the selected local data file loads.

<!-- coolcode:guide -->
Choose Load street map to see all matching locations. Select a number to zoom in or browse records at the same spot. Use Fit results to return to the full set. Find a facility across Canada or open the Toronto drop-in schedule. Filter the city’s published times by date, activity, district or facility and check the course title and ages. Times use the Toronto time zone. Confirm cancellations and admission with the city before leaving.
For historical outdoor skating reports in Montréal, open Rink Weather and compare two parks by winter. Check the city for today’s conditions.
<!-- /coolcode:guide -->

## Street map
The optional map uses a local copy of Leaflet 1.9.4 (licence in `web/vendor/LEAFLET-LICENSE`). Opening it requests street tiles from OpenStreetMap, which receives the viewed area and your IP address. Following a direct OpenStreetMap link shares that point. Search text stays in your browser unless you share the search URL. No device location permission is requested.

All filtered records with usable Canadian coordinates appear, including matches beyond the first page of cards. A number groups nearby pins at the current zoom. Records without coordinates remain searchable. Locations are source estimates and may identify a site rather than a particular entrance. Check access and status with the publisher.

## Data and attribution

Statistics Canada’s 2026 version of the Open Database of Sports and Recreational Facilities combines municipal and other sources. Coverage, accessibility information and operating status vary. Statistics Canada and the local source providers, Open Government Licence – Canada. Listings may be incomplete or out of date. The displayed retrieval date records when CoolCode downloaded the dataset, rather than when each source record was originally observed.

## Refresh and publication

Install GDAL with SQLite spatial functions (`gdal-bin` on Debian) for the manual inventory import. The importer uses ST_PointOnSurface on each original geometry and transforms EPSG:3347 to longitude and latitude. The build checks each community file against the SHA-256 saved with its compressed coordinates in `web/data/locations`, then adds the matching locations to the published community file. Keep the inventory and coordinates together when updating. Ordinary builds and Toronto updates do not need GDAL.

Run `python3 scripts/refresh.py` to download and validate the source dataset and regenerate `web/data/`. The optional `--file` argument for file-based sources accepts a previously downloaded official dataset. The national recreation download is approximately 269 MB and is processed locally. Failed source validation stops the refresh. Inspect the resulting changes, run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Commit the source and data updates, then push `main`; the Pages workflow builds and publishes the site.

## Expand or customize

The source imports cover the published records and partition them by place where practical. The starting place, query, related links and static examples live in `web/config.json`. Change or add an example using the same group code and a query that produces real source records. Run the build again to regenerate the result pages and project sitemap. A saved example reflects the downloaded source edition and should be refreshed when the underlying records change.

The application is static and needs no API key. The national inventory refresh is manual. The separate Toronto collector checks daily. The selected source file is downloaded from CoolCode when a visitor chooses a place; the search query stays in the browser.


[Rink Weather](https://coolcode.ca/rinkweather/) pairs historical Montréal opening reports with airport temperatures.

## Toronto drop-in schedules

Open [Toronto drop-in swim and skate times](https://coolcode.ca/recreationatlas/places/toronto-drop-in/) for the city’s published dates. The site defaults to sessions still scheduled today in Toronto. A past or future edition opens on an available date and labels its coverage. The facility directory remains available across Canada.

The [City of Toronto drop-in dataset](https://open.toronto.ca/dataset/registered-programs-and-drop-in-courses-offering/) publishes separate course and location tables under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-license/). The collector joins location IDs, uses the original activity and age restrictions, and expands only matching weekdays between the start and end dates. Scheduled sessions can change and admission or capacity is confirmed by the operator.

Run `python3 scripts/toronto_dropin.py` to refresh the Toronto snapshot. Review the source dates and regenerate the project with `python3 scripts/build.py`. The offline build emits one file per date, a venue directory, a small check-and-count file, the static example and its sitemap entry. The daily `dropin-refresh.yml` workflow also accepts manual dispatch and publishes via `pages.yml`. No key is needed. Changes to the city's section labels can be reviewed in `SECTIONS` in the collector.

### Navigation on subpages

Keep the CoolCode tool home link and search on independently opened records
and guides. Pages without the shared layout use `/assets/tool-finder.js` alone,
which adds no visit counter. After editing a template, run
`python3 scripts/build.py` and publish through the existing main branch
workflow. Check a nested page on CoolCode after deployment.
