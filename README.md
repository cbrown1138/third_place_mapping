# urban-third-place-mapping
Harris County Third Place Mapping and Analysis

Maps third places (community gathering spaces beyond home and work) across Harris County, Texas, by Census tract and by Kinder Institute Community Tabulation Area (CTA). Uses the definitions and data sources of the national [Third Place Index](https://thirdplaceindex.org/methodology/) (TPI).

- **Findings:** [docs/findings.md](docs/findings.md)
- **Checks against the TPI:** [docs/validation.md](docs/validation.md)
- **Plan, methods and decisions:** [docs/project-plan.md](docs/project-plan.md)
- **Data sources and download log:** [data/SOURCES.md](data/SOURCES.md)

## Web map

**Live map: https://cbrown1138.github.io/urban-third-place-mapping/**

The code is in [web/](web/) (React, Vite, MapLibre). See [web/README.md](web/README.md) to run it locally. Every push to `main` rebuilds and republishes the site (`.github/workflows/pages.yml`).

## Pipeline

Tested with Python 3.14. Set up the environment once:

```bash
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
```

Then run the scripts in [scripts/](scripts/) in this order, each with `.venv/bin/python scripts/<name>.py`:

1. `fetch_boundaries.py`, `fetch_osm_places.py`, `fetch_acs.py`: download the raw data into `data/raw/` (git-ignored). The TPI 1.1 file isn't downloaded by a script: get `third_place_index_1.1.csv` from [thirdplaceindex.org](https://thirdplaceindex.org/methodology/) and put it in `data/raw/tpi/`.
2. `build_tract_cta_crosswalk.py`: tract-to-CTA lookup in `data/reference/`.
3. `clean_places.py`, `assign_places.py`, `build_scores.py`: the tables in `data/processed/`.
4. `validate.py`, `analyze.py`: `docs/validation.md`, `docs/findings.md` tables and figures.
5. `export_web.py`, then `check_web_data.py` to confirm the map data matches the tables.

A new OpenStreetMap pull will give slightly different counts from the ones in this repo (pulled Nov 28, 2026).

## Data credits and licenses

| Data | Source | Terms |
| --- | --- | --- |
| Third places (`data/processed/places.csv`, `web/public/data/places.geojson`, and the counts built from them) | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) | [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). These files are derived databases and are shared under the same license |
| Census tracts, land area and ACS 2018–2022 demographics | U.S. Census Bureau | Public domain |
| Community Tabulation Areas 2020 | Kinder Institute for Urban Research, Urban Data Platform Team (2022), [doi:10.25612/837.6EP1WPN43RED](https://doi.org/10.25612/837.6EP1WPN43RED) | Free to share; credit the Kinder Institute |
| Method and national scores (`tpi_percentile`, `tpi_total_places`) | O'Neil, Evan (2025), National Third Place Index, v1.1 (corrected October 2026) | Cite the TPI. Its README lists its inputs as ODbL (OSM) and public domain (Census) |
| Basemap | [OpenFreeMap](https://openfreemap.org/), © OpenMapTiles, © OpenStreetMap contributors | Attribution shown on the map |
