# City of Rogers page

An unofficial, plain-language page about the city of Rogers, Arkansas: rules, budget compared with spending, planning
items, variances and maps, built from public city, county and census sources. It is not a City of Rogers site.

## How it updates
`.github/workflows/refresh.yml` runs `update.py` every Monday, commits the new data and `site/index.html`, and
publishes `site/` with GitHub Pages. Run it by hand from the Actions tab.

Not automatic:
- Budget and audit figures (`data/adopted.json` and `build.py`) are checked by hand.
- Plain-language lines for variances and requests (`sources/hearings/variances.py`, `requests.py`).
- People are not named unless listed in `BUSINESS_PEOPLE` in `sources/hearings/rules.py`.

Problems and items waiting for a person are reported in the "Source health" issue.

The Org chart tab is built by `org.py` from `data/org.json`. Those facts are kept by hand: re-check them after elections and each new budget book.
