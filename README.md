# third_place_mapping
Harris County Third Place Mapping and Analysis

Maps third places (community gathering spaces beyond home and work) across Harris County, Texas, by Census tract and by Kinder Institute Community Tabulation Area. Uses the definitions and data sources of the national [Third Place Index](https://thirdplaceindex.org/methodology/).

See [docs/project-plan.md](docs/project-plan.md) for the full plan.

## Web map

The interactive map is in [web/](web/) (React, Vite, MapLibre). See [web/README.md](web/README.md) to run it.

## Pipeline

Python scripts in [scripts/](scripts/) rebuild everything from the raw downloads, in this order: `fetch_boundaries.py`, `fetch_osm_places.py`, `fetch_acs.py`, `clean_places.py`, `assign_places.py`, `build_scores.py`, `validate.py`, `analyze.py`, `export_web.py`, then `check_web_data.py` to confirm the map data matches. Results: [docs/validation.md](docs/validation.md) and [docs/findings.md](docs/findings.md).
