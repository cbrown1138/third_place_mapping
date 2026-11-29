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
├── interim/      # Cleaned and joined tables (git-ignored)
├── processed/    # Final scored tables and web map inputs (committed)
└── reference/    # Crosswalks and lookups (committed)
```

## Download log

| Dataset | Year | Source URL | Folder | Downloaded | Contents | License / terms |
| --- | --- | --- | --- | --- | --- | --- |
| Third Place Index (TPI) 1.1, corrected | 2025 v1.1 (corrected October 2026) | https://thirdplaceindex.org/data/third_place_index-main.zip (linked from https://thirdplaceindex.org/methodology/) | `raw/tpi/` | Copied Nov 28, 2026 from a local download dated Oct 10, 2026 | `third_place_index_1.1.csv`, 84,414 tracts, 1,115 in Harris County (1,066 Urbanized Area, 49 Rural) holding 8,542 places; SHA-256 `d0056f32…9971f4b`. `README.md` is the data dictionary and changelog. Read `geoid`, `geoid_2022`, `state_fips` as text | OSM-derived counts under ODbL; Census fields public domain. Cite O'Neil, Evan (2025), "National Third Place Index" |
| Kinder Community Tabulation Areas 2020 | 2020 | ArcGIS FeatureServer https://services.arcgis.com/lqRTrQp2HrfnJt8U/arcgis/rest/services/CTA2020_boundary_Projected_new/FeatureServer/0 (owner `drwenski_ricegis`). Official dataset: Kinder UDP https://www.kinderudp.org/#/datasetCatalog/6ep1wpn43red, DOI https://doi.org/10.25612/837.6EP1WPN43RED | `raw/kinder/` | Nov 28, 2026 | `cta2020_boundaries.geojson`: 143 polygons, fields `cta_code` (`K001`–), `cta_name`; queried with `outSR=4326` from an EPSG:2278 layer. `cta2020_layer_metadata.json`: layer metadata | Cite Kinder Institute for Urban Research–Urban Data Platform Team (2022), Community Tabulation Areas 2020 (Version 1). No license stated on the layer |
| TIGER/Line 2020 census tracts, Texas | 2020 | https://www2.census.gov/geo/tiger/TIGER2020/TRACT/tl_2020_48_tract.zip | `raw/tiger/tl_2020_48_tract/` | Nov 28, 2026 | Shapefile of 6,896 Texas tracts with `GEOID`, `ALAND`, `AWATER`; EPSG:4269; zip SHA-256 `344ff6fc…bd012166a23ef`. 1,115 tracts have `COUNTYFP = 201` | Public domain |

## Derived reference files

| File | Built by | Contents |
| --- | --- | --- |
| `reference/tract_to_cta.csv` | `scripts/build_tract_cta_crosswalk.py` | 1,115 Harris County 2020 tracts → `cta_code`, `cta_name`, `ALAND`, `AWATER`, and `overlap_share` (share of tract area inside its CTA; min 0.9976). Every CTA has 1–33 tracts (median 6). Tract list matches TPI 1.1 exactly |

## Other CTA layers found (not used)

| Layer | Why not used |
| --- | --- |
| https://services2.arcgis.com/LYMgRMwHfrWWEg3s/arcgis/rest/services/Kinder_Rice_Community_Tabulation_Areas_2020/FeatureServer (owner `harcuser`) | Same 143 CTAs, republished by HARC with extra area fields. Keep as a backup copy |
| https://services.arcgis.com/su8ic9KbA7PYVxPS/ArcGIS/rest/services/Kinder_Community_Tabulation_Area/FeatureServer (Harris County GIS) | Only 56 CTAs, clipped to Precinct 2 |

## Still to download

| Dataset | Year | Source URL | Notes |
| --- | --- | --- | --- |
| OSM third places | Current | https://overpass-api.de/api/interpreter | Phase 1, `scripts/fetch_osm_places.py` |
| ACS 5-year tables B01003, B19013, B15003, B09001 | 2022 | https://api.census.gov/data/2022/acs/acs5 | Phase 1, `scripts/fetch_acs.py`. Census API key optional for this volume |
| Official Kinder 2020 tract-to-CTA crosswalk | 2020 | Kinder UDP dataset above | Optional: to confirm `reference/tract_to_cta.csv`. The UDP may require sign-in |
