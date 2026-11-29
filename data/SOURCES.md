# Data Sources

One row per downloaded file or dataset. Raw files live in `data/raw/` and are not committed to git, so this log is how anyone can get them again. See [docs/project-plan.md](../docs/project-plan.md) for what each source is used for.

## Folder layout

```
data/
├── raw/          # Original downloads, unchanged (git-ignored)
│   ├── tpi/      # National Third Place Index file and its README
│   ├── kinder/   # Kinder Community Tabulation Areas
│   ├── tiger/    # Census TIGER/Line boundaries
│   ├── osm/      # Overpass API responses, one file per pull date
│   └── acs/      # ACS 5-year tables
├── interim/      # Cleaned and joined tables (git-ignored): boundaries.gpkg, acs_2022_tracts.csv
├── processed/    # Final scored tables and web map inputs (committed)
└── reference/    # Crosswalks and lookups (committed)
```

## Download log

| Dataset | Year | Source URL | Folder | Downloaded | Contents | License / terms |
| --- | --- | --- | --- | --- | --- | --- |
| Third Place Index (TPI) 1.1, corrected | 2025 v1.1 (corrected October 2026) | https://thirdplaceindex.org/data/third_place_index-main.zip (linked from https://thirdplaceindex.org/methodology/) | `raw/tpi/` | Copied Nov 28, 2026 from a local download dated Oct 10, 2026 | `third_place_index_1.1.csv`, 84,414 tracts, 1,115 in Harris County (1,066 Urbanized Area, 49 Rural) holding 8,542 places; SHA-256 `d0056f32…9971f4b`. `README.md` is the data dictionary and changelog. Read `geoid`, `geoid_2022`, `state_fips` as text | OSM-derived counts under ODbL; Census fields public domain. Cite O'Neil, Evan (2025), "National Third Place Index" |
| Kinder Community Tabulation Areas 2020 | 2020 | ArcGIS FeatureServer https://services.arcgis.com/lqRTrQp2HrfnJt8U/arcgis/rest/services/CTA2020_boundary_Projected_new/FeatureServer/0 (owner `drwenski_ricegis`). Official dataset: Kinder UDP https://www.kinderudp.org/#/datasetCatalog/6ep1wpn43red, DOI https://doi.org/10.25612/837.6EP1WPN43RED | `raw/kinder/` | Nov 28, 2026 | `cta2020_boundaries.geojson`: 143 polygons, fields `cta_code` (`K001`–), `cta_name`; queried with `outSR=4326` from an EPSG:2278 layer. `cta2020_layer_metadata.json`: layer metadata | Cite Kinder Institute for Urban Research–Urban Data Platform Team (2022), Community Tabulation Areas 2020 (Version 1). Free to share with credit to the Kinder Institute |
| TIGER/Line 2020 census tracts, Texas | 2020 | https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_48_tract.zip | `raw/tiger/tl_2020_48_tract/` | Nov 28, 2026 | Shapefile of 6,896 Texas tracts with `GEOID`, `ALAND`, `AWATER`; EPSG:4269; zip SHA-256 `344ff6fc…bd012166a23ef`. 1,115 tracts have `COUNTYFP = 201` | Public domain |
| OSM third places (Overpass API) | Pulled Nov 28, 2026 (OSM data as of 2026-11-29T04:14Z–04:30Z) | https://overpass-api.de/api/interpreter | `raw/osm/2026-11-28/` | Nov 28, 2026 | One JSON response per TPI category, unchanged, from `scripts/fetch_osm_places.py`; `manifest.json` has each query, the OSM timestamp and counts. All 38 tags in `reference/osm_tag_taxonomy.csv`, nodes, ways and relations, `out center tags`. Bbox (S,W,N,E) 29.4873,-95.9707,30.1806,-94.8985: the TIGER county outline plus 0.01°, so it includes some of the neighboring counties. 15,073 elements before clipping and de-duplication: food_beverage 4,434; public_spaces 3,307; civic_educational 2,975; traditional_retail 1,702; personal_service 1,165; fitness_wellness 1,043; commercial_retail 254; cultural_arts 126; entertainment_gaming 67; work_creation 0. No elements tagged `amenity=gym`, `leisure=plaza`, `leisure=community_garden`, `amenity=game_cafe`, `amenity=hackerspace` or `craft=workshop`. The TPI 1.1 file also has no coworking spaces in Harris County | ODbL; credit "© OpenStreetMap contributors" |
| ACS 2022 5-year table-based summary files: B01003, B19013, B15003, B09001 | 2018–2022 | https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/ (`acsdt5y2022-b01003.dat`, `-b19013.dat`, `-b15003.dat`, `-b09001.dat`) | `raw/acs/` | Nov 28, 2026 | Pipe-delimited, every U.S. geography, about 155 MB in all; `scripts/fetch_acs.py` filters to `GEO_ID` `1400000US48201…`. Used instead of the Census API, which now requires a key. Harris County: 1,115 tracts, population 4,726,177; median income suppressed for 11 tracts. Matches TPI 1.1 exactly for population, median income, percent bachelor's, population under 18 and percent under 18 | Public domain |

## Derived reference files

| File | Built by | Contents |
| --- | --- | --- |
| `reference/osm_tag_taxonomy.csv` | By hand, from the TPI methodology page and the TPI 1.1 columns | 38 OSM tags → `tpi_category`, `tpi_type`, and `tpi_core` (true for the 32 tags with a TPI 1.1 column) |
| `reference/tract_to_cta.csv` | `scripts/build_tract_cta_crosswalk.py` | 1,115 Harris County 2020 tracts → `cta_code`, `cta_name`, `ALAND`, `AWATER`, and `overlap_share` (share of tract area inside its CTA; min 0.9976). Every CTA has 1–33 tracts (median 6). Tract list matches TPI 1.1 exactly |

## Processed outputs (committed)

Rebuilt by running, in order: `fetch_boundaries.py`, `fetch_osm_places.py`, `fetch_acs.py`, `clean_places.py`, `assign_places.py`, `build_scores.py`, `validate.py`, `analyze.py`, `export_web.py` (writes `web/public/data/`), `check_web_data.py`.

| File | Built by | Contents |
| --- | --- | --- |
| `processed/places.csv` | `clean_places.py`, `assign_places.py` | 12,339 Harris County places from the Nov 28, 2026 OSM pull: OSM ID and link, name, TPI category and type, flags (`has_name`, `in_core`, `in_extended`, `access_private`, `multi_tag`), address tags, lon/lat, `geoid`, `cta_code`. ODbL: credit "© OpenStreetMap contributors" |
| `processed/tract_scores.csv` | `build_scores.py` | 1,115 tracts: CTA, urban/rural class, ACS 2022 demographics, land area, place counts by category and type, rates (blank below 500 residents, flagged `low_population`), `local_percentile`, `per_1k_percentile`, `national_percentile`, `tpi_percentile`, `desert`, TPI 1.1 count and change |
| `processed/cta_scores.csv` | `build_scores.py` | 143 CTAs: the same measures, with demographics summed from tracts. `median_income_est` is a population-weighted mean of tract medians. Includes a datahouston.org profile link |
| `processed/analysis/` | `analyze.py` | Phase 3 tables quoted in `docs/findings.md`: correlations, income quintiles, CTA rankings, deserts on both measures, count vs. per-resident rank gaps, missing place types, `headline_stats.json` |

## Other CTA layers found (not used)

| Layer | Why not used |
| --- | --- |
| https://services2.arcgis.com/LYMgRMwHfrWWEg3s/arcgis/rest/services/Kinder_Rice_Community_Tabulation_Areas_2020/FeatureServer (owner `harcuser`) | Same 143 CTAs, republished by HARC with extra area fields. Keep as a backup copy |
| https://services.arcgis.com/su8ic9KbA7PYVxPS/ArcGIS/rest/services/Kinder_Community_Tabulation_Area/FeatureServer (Harris County GIS) | Only 56 CTAs, clipped to Precinct 2 |

## Still to download

| Dataset | Year | Source URL | Notes |
| --- | --- | --- | --- |
| Official Kinder 2020 tract-to-CTA crosswalk | 2020 | Kinder UDP dataset above | Optional: to confirm `reference/tract_to_cta.csv`. The UDP may require sign-in |
