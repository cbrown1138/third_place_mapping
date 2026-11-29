# Project Plan: Harris County Third Place Mapping

Map the availability of third places across Harris County, Texas, at two scales: 2020 Census tracts, and the Kinder Institute's Community Tabulation Areas (CTAs). Use the definitions and data sources of the national [Third Place Index](https://thirdplaceindex.org/methodology/) (TPI), and deliver the results as a React and MapLibre web map, the same stack the `neighborhood_mapping` project uses.

## Goals

1. Rebuild the TPI place inventory for Harris County from current OpenStreetMap data, using the TPI's tag list, so the results can be checked against the published national file.
2. Report third place counts, per-capita rates and percentile scores for every tract and every CTA in Harris County.
3. Publish an interactive web map that lets users compare CTAs and tracts, browse the places themselves, and read the scores alongside demographics.

## Questions the analysis should answer

- Which CTAs and tracts are third place deserts, and which have the most third places?
- Do third places follow income, education, or the share of children in the population?
- Which kinds of third place does each area have (food and drink, civic, parks, and so on), and which kinds is it missing?
- How do the Harris County results compare with the national TPI?

---

## 1. Definitions

### Third place

Ray Oldenburg's definition, as used by the TPI: informal public gathering places separate from home (the first place) and work (the second place). The TPI includes traditional places, such as cafes, barbershops and pubs, and modern ones, such as gyms, coworking spaces and game cafes.

### Place taxonomy (from the TPI methodology page)

Use these OSM tags exactly as the TPI lists them. The `TPI column` heading shows which tags have their own column in the published TPI 1.1 CSV.

| TPI category | OSM tags | TPI column |
| --- | --- | --- |
| Food and beverage | `amenity=cafe`, `shop=coffee`, `amenity=ice_cream`, `amenity=restaurant`, `amenity=food_court`, `amenity=bar`, `amenity=pub`, `amenity=biergarten` | All |
| Personal services | `shop=hairdresser`, `shop=beauty` | All |
| Traditional retail | `shop=convenience`, `shop=books`, `amenity=marketplace` | All |
| Civic and educational | `amenity=place_of_worship`, `amenity=library`, `amenity=social_facility`, `amenity=community_centre` | All |
| Public spaces | `leisure=park`, `leisure=garden`, `place=square`, `landuse=village_green`, `leisure=plaza`, `leisure=community_garden` | `leisure=plaza` and `leisure=community_garden` have none |
| Cultural and arts | `amenity=theatre`, `amenity=cinema`, `amenity=arts_centre` | All |
| Commercial retail | `shop=department_store`, `shop=mall` | All |
| Fitness and wellness | `leisure=fitness_centre`, `leisure=sports_centre`, `amenity=gym` | `amenity=gym` has none |
| Entertainment and gaming | `leisure=bowling_alley`, `leisure=amusement_arcade`, `leisure=escape_game`, `amenity=game_cafe` | `amenity=game_cafe` has none |
| Work and creation | `amenity=coworking_space`, `amenity=hackerspace`, `craft=workshop` | Only `amenity=coworking_space` has one |

The two TPI sources don't fully agree. `shop=convenience` has a column in the CSV but is missing from the methodology page's tag list, and the methodology page lists tags that have no CSV column. To keep both options open:

- Collect every tag in the table above.
- Flag each place `tpi_core = true` if its tag has a TPI 1.1 column. Use the core set to compare against the national file.
- Report a second "extended" total that includes the extra tags, and say in the About panel which one the map shows.
- **Phase 2 result:** none of the six extra tags has a Harris County place in the Nov 2026 pull, so the core and extended totals are identical. The map uses the core set.
- **Named places only.** The TPI's Harris County counts match this project's *named* places closely (parks 970 vs. 1,031 named but 1,935 in all; gardens 70 vs. 75 named but 560 in all). So every score counts named places only, and unnamed places are kept and flagged (`has_name`). See `docs/validation.md`.

### Geography

| Unit | Count | Source | Use |
| --- | --- | --- | --- |
| Harris County | 1 | Census TIGER/Line 2020, county FIPS `48201` | Study area boundary and clip |
| 2020 Census tracts | 1,115 (TPI file: 1,066 Urbanized Area, 49 Rural) | Census TIGER/Line 2020 | Fine-grained map layer, and the TPI comparison |
| Kinder Community Tabulation Areas (CTAs) | 143 | Kinder Institute, [datahouston.org](https://www.datahouston.org) | Main map layer and neighborhood profiles |

### Scores

Follow the TPI method, then add measures for local comparison.

| Measure | Definition |
| --- | --- |
| `total_places` | Count of third places in the unit |
| `places_per_1k` | `total_places` ÷ population × 1,000. Left blank for units with fewer than 500 residents (`low_population`) |
| `places_per_sqmi` | `total_places` ÷ Census land area (`ALAND`). Do not use the TPI's `area_sq_miles`, which its README says overstates area about 2.35× |
| `tpi_percentile` (tracts) | The published TPI 1.1 score: the national percentile within the tract's urban/rural class |
| `local_percentile` | Same formula as the TPI, (units with fewer places) ÷ (units − 1), ranked within Harris County only, among CTAs or among tracts |
| Category counts | One count per TPI category, so the map can show what kind of places each area has |
| `per_1k_percentile` | The same formula applied to `places_per_1k` |
| `national_percentile` (tracts) | This project's count ranked against the TPI 1.1 national distribution in the tract's class. It overstates Harris County, because the national file is from 2024 (see `docs/findings.md`, section 6) |
| Desert flag | `local_percentile < 0.25`, matching the TPI's "limited availability" band. The map flags CTAs by `per_1k_percentile < 0.25` instead, since CTA sizes vary |

TPI scores are national and ranked within urban/rural class. CTA scores are a local ranking, so the map and About panel must label which is which.

---

## 2. Data Sources

| Dataset | Source | Notes |
| --- | --- | --- |
| Third places | OpenStreetMap via the [Overpass API](https://overpass-api.de/api/interpreter) | Same source as the TPI, but current data rather than its November 2024 pull. ODbL; credit "© OpenStreetMap contributors" |
| National TPI 1.1 (corrected October 2026) | `third_place_index_1.1.csv`, from thirdplaceindex.org | 84,414 tracts; 1,115 in Harris County, holding 8,542 places. Read `geoid`, `geoid_2022` and `state_fips` as text |
| Tract boundaries and land area | Census TIGER/Line 2020 tracts for Texas, including land area (`ALAND`) | Same vintage as the TPI's `geoid` |
| Demographics | ACS 2022 5-year: B01003 (population), B19013 (median household income), B15003 (education), B09001 (under 18) | The TPI's variables. Pulled from the Census Bureau's keyless table-based summary files (the Census API now requires a key). Optional: also pull ACS 2023 5-year for current figures |
| CTA boundaries | Kinder Institute | See CTA sourcing below |
| Basemap | [OpenFreeMap](https://openfreemap.org/) Positron | Same as `neighborhood_mapping` |

### CTA sourcing

**Resolved in Phase 0 (Nov 28, 2026).** A public ArcGIS layer of all 143 2020 CTAs, published by Rice GIS, is saved in `data/raw/kinder/` (see `data/SOURCES.md`). Its metadata says each CTA is made of whole Census tracts. `scripts/build_tract_cta_crosswalk.py` confirmed this for 2020 tracts: every one of Harris County's 1,115 tracts lies at least 99.7% inside a single CTA. The result is `data/reference/tract_to_cta.csv`. So tract demographics roll up to CTAs by summing (step 3, first case). The official dataset is Kinder UDP `6ep1wpn43red` (DOI 10.25612/837.6EP1WPN43RED).

The notes below record what was checked first:

- datahouston.org is a JavaScript app that loads its data from a private API, so it offers no file to download. Each CTA has a profile page at `https://www.datahouston.org/neighborhood/K###.html`.
- A public ArcGIS layer, [Kinder_Community_Tabulation_Area](https://services.arcgis.com/su8ic9KbA7PYVxPS/ArcGIS/rest/services/Kinder_Community_Tabulation_Area/FeatureServer/0), has the fields `kcta_id` (for example `K042`), `kcta_name`, `region`, `cen_lat`, `cen_lng` and `profile`. It holds only **56 CTAs**, clipped to Harris County Precinct 2 (layer name `kinder_cta_pct2_clip`), in EPSG:2278. It confirms the ID format but is not the full set.

Steps:

1. Look for the full CTA boundary file and a tract-to-CTA crosswalk in the Kinder Urban Data Platform catalog (https://www.kinderudp.org).
2. If neither is there, ask the Kinder Institute for the CTA shapefile and the tract-to-CTA definition.
3. Check whether CTAs are built from whole 2020 tracts:
   - If they are, build `data/reference/tract_to_cta.csv` and roll tract demographics up to CTAs by summing (medians come from population-weighted averages of tract medians, labeled as estimates).
   - If they are not, use areal or block-population weighting from 2020 Census blocks (P1 table) to apportion tract demographics.
4. Either way, assign places to CTAs directly by point-in-polygon, not through tracts.

---

## 3. Phases

### Phase 0: Setup and sourcing

- Set up the repo with the same layout as `neighborhood_mapping` (see Project Structure below), with a `.gitignore` for `data/raw/`, `data/interim/` and `web/node_modules/`.
- Create `data/SOURCES.md`, one row per download: dataset, year, URL, folder, download date, contents and license. Same format as `neighborhood_mapping`.
- Copy `third_place_index_1.1.csv` and its README into `data/raw/tpi/`.
- Obtain the full CTA boundaries and, if there is one, the crosswalk (see CTA sourcing).
- Python environment: `scripts/requirements.txt` with `geopandas>=1.2`, `pyogrio`, `shapely>=2` (as in `neighborhood_mapping`), plus `requests` and `pandas`.

**Done when:** every raw input is on disk and logged in `SOURCES.md`, and CTA coverage is confirmed.

### Phase 1: Data collection

**1.1 Boundaries** (`scripts/fetch_boundaries.py`)
- Download TIGER/Line 2020 Texas tracts, keep `COUNTYFP = 201`, and keep the Census land area.
- Dissolve the tracts to get the Harris County outline.
- Load the CTA boundaries and reproject them from EPSG:2278 as needed.

**1.2 OSM third places** (`scripts/fetch_osm_places.py`)
- Query every tag in `data/reference/osm_tag_taxonomy.csv` for nodes, ways and relations, with `out center tags;` so polygon features come back as a center point. One query per TPI category.
- Query the bounding box of the TIGER county outline plus about 1 km, not the OSM county boundary (relation 1560395, Wikidata Q26676), and clip to the TIGER outline in Phase 2. That way places are clipped by the same boundary as the tracts.
- Split the query by category if it times out, and pause between calls to stay within Overpass rate limits.
- Save the raw responses unchanged to `data/raw/osm/third_places_<YYYY-MM-DD>.json` and record the query date. The TPI used November 1–5, 2024, so the counts are expected to be higher.

**1.3 Demographics** (`scripts/fetch_acs.py`)
- Pull the ACS 2022 5-year tables listed in Data Sources for every Harris County tract.
- Check them against the TPI columns (`total_population`, `median_income`, `pct_bachelors`, `pct_under_18`). The TPI README says they match ACS 2022 exactly, so any mismatch is a bug in the pull.
- **Result (Nov 28, 2026):** all five TPI demographic fields match exactly for all 1,115 tracts. This confirms the TPI used B15003 (bachelor's or higher, age 25+) and B09001 (under 18 in households).

**Done when:** raw OSM, boundary and ACS files are saved and logged.

### Phase 2: Data cleaning and processing

**2.1 Normalize the places** (`scripts/clean_places.py`)
- Make one row per OSM element: `osm_type`, `osm_id`, `name`, `tag_key`, `tag_value`, `tpi_category`, `tpi_type`, `tpi_core`, `lon`, `lat`, and the address tags if present.
- Classify each place with a single lookup table, `data/reference/osm_tag_taxonomy.csv`, so the taxonomy lives in one file.
- Handle features with more than one matching tag (for example a cafe that is also tagged `shop=coffee`) by assigning one primary type through a fixed priority order, and record the rule.
- Remove duplicates: the same place mapped as both a node and a building outline. Treat points within about 25 m that share a name and type as one place.
- Keep places that have no name, but flag them (`has_name`) and leave them out of the scores. The TPI appears to have done the same (see Definitions).
- Check for oddities: points outside the county, and very large parks given a single center point.

**2.2 Spatial joins** (`scripts/assign_places.py`)
- Do the point-in-polygon joins in a projected CRS (EPSG:2278 or a UTM zone), and assign each place a `geoid` and a `cta_code`.
- Places on a boundary go to the unit that contains the point.

**2.3 Aggregate and score** (`scripts/build_scores.py`)
- Count places by category and type for each tract and each CTA.
- Join the ACS data to the tracts, and roll it up to the CTAs (see CTA sourcing).
- Compute the scores defined in Definitions → Scores.
- Join the published TPI 1.1 fields to the tracts on `geoid`.

**2.4 Validate** (`scripts/validate.py`, results written to `docs/validation.md`)
- 1,115 tracts, with no GEOIDs missing or extra.
- Every place falls in exactly one tract and one CTA.
- The CTAs cover the county with no gaps or overlaps, or any gaps are documented.
- The core-set tract counts are compared against TPI 1.1: report correlation, the overall difference, and the 20 tracts with the largest changes. Then spot-check them in OSM, since an OSM change and a pipeline bug look the same here.
- Reproduce the TPI percentile for a sample of tracts by ranking against the national file, to confirm the formula is understood.
- Category totals add up to `total_places` for every unit.

**Done when:** `validate.py` passes and `docs/validation.md` explains every remaining difference from the TPI.

**Phase 2 result (Nov 28, 2026):** all 13 checks pass, and the TPI formula reproduces the published scores to within 5e-10. After clipping and de-duplication there are 12,339 places, 9,623 of them named (core). The TPI has 8,542. Tract counts correlate with the TPI at Pearson r = 0.966; 681 tracts have the same count and 984 are within ±2. The largest gains are in Atascocita, La Porte, Deer Park and Spring Southwest. A spot check of the top tract found 48 of its 51 places edited after the TPI's pull, so the gains are new OSM mapping. Outputs are `data/processed/places.csv`, `tract_scores.csv` and `cta_scores.csv`.

### Phase 3: Analysis

- Make summary tables: top and bottom CTAs, desert CTAs and tracts, and category mix by CTA.
- Compare scores with income, education and the share of children (scatter plots and correlations), at both tract and CTA level.
- Show where the local and national rankings disagree, for example tracts that rank low nationally but high within Harris County.
- Write up the findings in `docs/findings.md`. This text becomes the web map's story sections.

**Phase 3 result (Nov 29, 2026):** `scripts/analyze.py` writes tables to `data/processed/analysis/` and four figures to `docs/figures/`; the write-up is `docs/findings.md`. Main findings:
- 289 tracts (1.11 million people) are deserts, and 87 tracts have no third place at all.
- Ranking CTAs by count mostly ranks them by size (ρ = 0.72 with tract count). Decided: places per 1,000 residents is the default CTA map measure.
- Places per resident barely track income (ρ = 0.06), but the mix changes. Lower-income areas have more places of worship and convenience stores; higher-income areas have more restaurants and parks.
- Share of children is the strongest correlate (ρ = −0.49 for CTAs).
- `national_percentile` overstates Harris County against the 2024 national file; national comparisons use `tpi_percentile`.
- Tracts with fewer than 500 residents get no per-resident rate (`low_population`).

### Phase 4: Web map

**Stack** (same as `neighborhood_mapping/web`):

| Piece | Choice |
| --- | --- |
| Build | Vite |
| UI | React 19 |
| Map | MapLibre GL JS |
| Basemap | OpenFreeMap Positron (`https://tiles.openfreemap.org/styles/positron`) |
| Lint | oxlint |
| Data | GeoJSON in `web/public/data/`, simplified as a coverage with shapely (`coverage_simplify`) so neighbors keep shared edges |
| Charts | The profile panel's category bars are plain HTML and CSS. Phase 3 figures use matplotlib (static PNGs in `docs/figures/`) |
| Story sections | Scrollama, for the later story map |
| Hosting | GitHub Pages |

Start by copying the `neighborhood_mapping/web` setup (`config.js`, `MapView.jsx`, `Legend.jsx`, `Header.jsx`, `AboutPanel.jsx`), then adapt it.

**Data files for the web map** (`scripts/export_web.py`)

| File | Contents | Approx. size target |
| --- | --- | --- |
| `ctas.geojson` | CTA polygons with scores, category counts and demographics | < 1 MB (actual: 0.5 MB) |
| `tracts.geojson` | Tract polygons with local and TPI scores | < 3 MB (actual: 1.9 MB) |
| `places.geojson` | Points: name, category, type, address, OSM ID | 12,339 points, 3.2 MB (well under 1 MB gzipped); switch to PMTiles if it gets too slow |
| `county.geojson` | Harris County outline | Small |

Round coordinates (5 decimal places for polygons, 6 for points) and drop fields the map doesn't use.

**Must have (first release)**

- Choropleth of CTAs colored by the selected score. **Default (decided Nov 29, 2026):** places per 1,000 residents (`per_1k_percentile`) for CTAs and the TPI-style count (`local_percentile`) for tracts. See `docs/findings.md` section 2. Built with a four-class blue ramp (the TPI's four bands) plus a gray no-data class, each labeled in words.
- A geography toggle between CTAs and tracts.
- A measure picker: local percentile, places per 1,000 residents, total places, and one map per category.
- A place-points layer that appears when zoomed in, colored by category, with clustering when zoomed out.
- Click a CTA or tract to open a profile panel: name, score, rank, category breakdown, demographics, and a link to the datahouston.org profile.
- A legend with counts, and toggles to show or hide categories.
- Search by CTA name.
- About panel: the third place definition, methodology, data sources and dates, the core and extended tag sets, the area caveat, OSM coverage limits, and attribution for OSM, the Census, the Kinder Institute and the TPI (O'Neil 2025).
- Mobile layout and keyboard access, following the accessibility checks in `neighborhood_mapping/docs/web-map-plan.md`.

**Should have**

- A comparison view: two CTAs side by side.
- Scatter plot of score against median income, linked to the map so selecting a point highlights the area.
- Shareable URLs that save the view, the geography and the measure.
- A national TPI view: tracts colored by their published `third_place_percentile`.

**Later**

- Story map sections built from `docs/findings.md`.
- Change over time: re-run the OSM pull each year and compare snapshots.
- Walking distance (for example, places within a 10-minute walk of each block group) to address the TPI's boundary-effect limitation.
- A two-CTA comparison view, and a scatter plot of score against income linked to the map (moved here from "Should have" in Phase 4).

**Phase 4 result (Nov 29, 2026):** the map is in `web/` (see `web/README.md`), and `scripts/export_web.py` writes its data to `web/public/data/`.
- **Done (must have):** the CTA/tract toggle with its defaults; a measure picker for per resident, total, national TPI (tracts only) and nine categories; a legend with class counts; place clusters and points with category toggles and an unnamed-places option; a profile panel; CTA search; the About panel; the phone layout; keyboard-usable controls.
- **Done (should have):** shareable URLs, and the national TPI view.
- **Not done:** the two-CTA comparison view and the linked income scatter plot. They are deferred to "Later".
- **Tested in a headless browser** at 1280×800 and 375×740: the layers render after repeated reloads; hover, click and select work; the place popup, clusters and category filtering work; the tract toggle and the URL hash work; nothing overflows on a phone.
- **Point colors:** orange, aqua and violet for the three place groups, checked with the colorblind-safety validator. A choropleth bug was found and fixed: when the data arrived while the basemap's tiles were still loading, the layers were never added.

### Phase 5: QA and deploy

- Check that the map's numbers match `data/processed/` for 10 random CTAs and 10 random tracts.
- Test in Chrome, Safari, Firefox, and on a phone at 375 px.
- Run a color-blindness simulation on the palette.
- Deploy `web/dist` to GitHub Pages with a GitHub Actions workflow, and set the Vite `base` to `/third_place_mapping/`.
- Add the live link and a short methods summary to `README.md`.

**Phase 5 QA (Nov 29, 2026):**
- **Data:** `scripts/check_web_data.py` compares every field of all 143 CTAs and 1,115 tracts in `web/public/data/` with `data/processed/`, and every place with `places.csv`. All pass.
- **On screen:** profiles for 10 random CTAs and 10 random tracts match the tables (places, per 1,000 residents, residents, food and beverage count).
- **Browsers:** tested in headless Chromium at 1280×800 and 375×740. Firefox, Safari and a real phone are still to check by hand; no Playwright Firefox or WebKit engine is installed.
- **Colors:** the choropleth ramp moved to the reference blue steps 250/350/500/650, so the lightest class clears 2:1 against the page. It passes the ordinal checks (one hue, steps that read light to dark, visible gaps). The point colors passed the all-pairs colorblind checks in Phase 4.
- **Keyboard:** Tab reaches search, Reset view, About and then the controls panel (moved before the map in the DOM). Arrow keys change the area type and the measure, Enter in search opens a profile, and Escape closes the profile and the About panel. Tracts can only be selected by mouse or touch, or from a CTA profile.
- **Deploy workflow:** `.github/workflows/pages.yml` runs `npm ci`, lint and build, then deploys `web/dist`, the same as `neighborhood_mapping`. Those build steps pass locally.
- **Not published (decided Nov 29, 2026):** the repo stays private for now. GitHub's free plan serves Pages only from public repos (`HTTP 422: Your current plan does not support GitHub Pages for this repository`), so the workflow is set to run only by hand. To publish later: make the repo public, or upgrade to GitHub Pro, or host on another static host. Then turn on Pages with GitHub Actions as the source, restore the `push` trigger, and add the live link to `README.md`. The site URL will be https://cbrown1138.github.io/third_place_mapping/.

---

## 4. Project Structure

```
third_place_mapping/
├── README.md
├── docs/
│   ├── project-plan.md        # This file
│   ├── validation.md          # Phase 2 results
│   └── findings.md            # Phase 3 write-up
├── data/
│   ├── SOURCES.md             # Download log
│   ├── raw/                   # git-ignored: osm/, tiger/, acs/, tpi/, kinder/
│   ├── interim/               # git-ignored: cleaned places, joined tables
│   ├── processed/             # Scored tracts and CTAs (committed)
│   └── reference/             # osm_tag_taxonomy.csv, tract_to_cta.csv (committed)
├── scripts/
│   ├── requirements.txt
│   ├── fetch_boundaries.py
│   ├── fetch_osm_places.py
│   ├── fetch_acs.py
│   ├── clean_places.py
│   ├── assign_places.py
│   ├── build_scores.py
│   ├── validate.py
│   ├── analyze.py
│   ├── export_web.py
│   └── check_web_data.py
└── web/                       # Vite + React + MapLibre, as in neighborhood_mapping
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── public/data/           # Output of export_web.py
    └── src/
        ├── App.jsx
        ├── config.js          # Basemap, palette, measures, data URLs
        └── components/
            ├── MapView.jsx
            ├── Legend.jsx
            ├── ControlsPanel.jsx  # Geography, measure picker, legend, place toggles
            ├── ProfilePanel.jsx
            ├── Header.jsx
            └── AboutPanel.jsx
```

Each script reads from the folder before it and writes to the next one, so the whole pipeline can be re-run from `data/raw/`.

---

## 5. Milestones

| # | Milestone | Output |
| --- | --- | --- |
| 1 | Sources confirmed | Full CTA boundaries in hand, `SOURCES.md` started |
| 2 | Raw data collected | OSM, TIGER, ACS and TPI files in `data/raw/` |
| 3 | Clean and scored | `data/processed/` tables for tracts and CTAs |
| 4 | Validated | `docs/validation.md`, comparison with TPI 1.1 |
| 5 | Map MVP | Choropleth, toggles, profile panel, running locally |
| 6 | Analysis | `docs/findings.md` |
| 7 | Launch | Live on GitHub Pages, README updated |

## 6. Risks and Open Questions

| Item | Impact | Plan |
| --- | --- | --- |
| Full CTA boundary file isn't public | Blocks the main map layer | Resolved: public Rice GIS layer of all 143 CTAs (see `data/SOURCES.md`) |
| CTAs may not nest within 2020 tracts | Demographic roll-up is harder | Resolved: all 1,115 tracts nest (`data/reference/tract_to_cta.csv`) |
| OSM coverage varies (better in central Houston than in the suburbs and rural east) | Scores reflect mapping effort, not only real places | State it in the About panel. Optional check against another source, such as HCAD business accounts or Overture Places |
| Current OSM data differs from the TPI's November 2024 pull | Counts won't exactly match the TPI | Expected. The validation report explains the differences |
| Core or extended tag set as the default score | Changes the headline numbers | Resolved: the extra tags have no Harris County places, so the two sets are identical |
| Overpass rate limits and timeouts | Slows collection | Split queries by category, cache raw responses |
| Resolved in Phase 2: the TPI counted named places only. Our raw pull has far more parks (2,458 vs. 970) and gardens (843 vs. 70) than the TPI in Harris County. Restaurants are closer (3,153 vs. 2,226). The raw bbox is larger than the county and includes duplicates, but that may not explain the whole gap. The TPI may have counted only some element types, or private `leisure=garden` features may be inflating ours | Distorts the TPI comparison in Phase 2 | In Phase 2, break counts down by node, way and relation and by `garden:type`, and compare with the TPI after clipping and de-duplication |
| Large parks counted as one point | Undercounts large public spaces relative to their size | Same as the TPI. Note in the About panel |
