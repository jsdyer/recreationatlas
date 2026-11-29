# Recreation Atlas

Find recorded courts, fields, recreation spaces and parks in communities across Canada. Free to use, without an account or ads. Searches run in your browser after the selected local data file loads.

<!-- coolcode:guide -->
Statistics Canada’s 2026 version of the Open Database of Sports and Recreational Facilities combines municipal and other sources. Coverage, accessibility information and operating status vary. Start with the prefilled example, choose another place and enter a name, topic or date. Select a result's original-source link for context. Statistics Canada and the local source providers, Open Government Licence – Canada. Listings may be incomplete or out of date.
<!-- /coolcode:guide -->

## Data and attribution

Statistics Canada’s 2026 version of the Open Database of Sports and Recreational Facilities combines municipal and other sources. Coverage, accessibility information and operating status vary. Statistics Canada and the local source providers, Open Government Licence – Canada. Listings may be incomplete or out of date. The displayed retrieval date records when CoolCode downloaded the dataset, rather than when each source record was originally observed.

## Refresh and publication

Run `python3 scripts/refresh.py` to download and validate the source dataset and regenerate `web/data/`. The optional `--file` argument for file-based sources accepts a previously downloaded official dataset. Public Art Atlas also accepts `--vancouver`, `--artists` and `--montreal` for local source files. The national recreation download is approximately 269 MB and is processed locally. Failed source validation stops the refresh. Inspect the resulting changes, run `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and `python3 tests/browser_smoke.py`. Commit the source and data updates, then push `main`; the Pages workflow builds and publishes the site.

## Expand or customize

The source imports cover the published records and partition them by place where practical. The starting place, query, related links and static examples live in `web/config.json`. Change or add an example using the same group code and a query that produces real source records. Run the build again to regenerate the result pages and project sitemap. A saved example reflects the downloaded source edition and should be refreshed when the underlying records change.

The application is static and needs no API key. No scheduled collector is configured. The selected source file is downloaded from CoolCode when a visitor chooses a place; the search query stays in the browser.
