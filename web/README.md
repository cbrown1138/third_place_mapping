# Third Places in Harris County: Web Map

React + Vite map of third places across Harris County, using [MapLibre GL JS](https://maplibre.org/) and the OpenFreeMap Positron basemap. Built on the same setup as the `neighborhood_mapping` web app. If the basemap can't load, the data draws on a plain background.

Live: https://cbrown1138.github.io/urban-third-place-mapping/

## Run

```bash
npm install
npm run dev
```

Then open http://localhost:5173 (or the port Vite prints). Other scripts: `npm run lint` (oxlint), `npm run build`, `npm run preview`.

## Data

`public/data/` is written by `../scripts/export_web.py` from `../data/processed/`. Re-run it after rebuilding the scores:

```bash
../.venv/bin/python ../scripts/export_web.py
```

| File | Contents |
| --- | --- |
| `ctas.geojson` | 143 Kinder CTAs with scores, category counts and demographics |
| `tracts.geojson` | 1,115 Census tracts with the same, plus the published TPI 1.1 score |
| `places.geojson` | 12,339 places (named and unnamed) with type, category and address |
| `county.geojson` | Harris County outline |
| `meta.json` | OSM pull date and totals for the About panel |

Polygons are simplified as a coverage, so neighbors keep shared edges.

## Structure

```
src/
├── config.js              # Basemap, colors, categories, measures, data paths
├── App.jsx                # Data loading, shared state, URL hash (#geo=…&m=…&sel=…)
├── index.css              # All styles
├── lib/measures.js        # Measure values, map classes, ranks, bounds, labels
└── components/
    ├── Header.jsx         # Title, neighborhood search, Reset view, About
    ├── MapView.jsx        # MapLibre map: choropleth, county outline, place clusters and points
    ├── ControlsPanel.jsx  # Geography toggle, measure picker, legend, place category toggles
    ├── ProfilePanel.jsx   # Selected CTA or tract: counts, ranks, category bars, demographics
    └── AboutPanel.jsx     # Definitions, method, sources, limitations
```

## Design notes

- **Default measures:** CTAs are colored by places per 1,000 residents, and tracts by number of places (see `../docs/findings.md`, section 2).
- **Choropleth:** one blue ramp in four classes. Percentile measures use the Third Place Index's bands (quarters). Category measures give "none" its own class and split the rest into thirds.
- **Place points:** colored by three groups (food and drink, civic and public, shops and services). Three colors is the most that stay distinguishable for colorblind readers when every pair can sit side by side on a map. The category is always named in the legend and the popup. Points appear from zoom 11 as clusters and from zoom 13 one by one.
- **Sharing:** the URL hash keeps the geography, the measure and the selected area.
- **Deploy:** every push to `main` builds this folder and publishes it to GitHub Pages (see `../.github/workflows/pages.yml`).
- **Testing:** add `?debug` to the URL to expose the map object as `window.__map`.
