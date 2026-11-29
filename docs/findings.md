# Findings: Third Places in Harris County

Based on 9,623 named third places from OpenStreetMap (pulled Nov 28, 2026), Harris County's 1,115 Census tracts and 143 Kinder Community Tabulation Areas (CTAs), and ACS 2022 5-year demographics. Methods are in [project-plan.md](project-plan.md), checks in [validation.md](validation.md). The numbers come from `scripts/analyze.py`, which writes its tables to `data/processed/analysis/` and the figures below to `docs/figures/`.

Correlations are Spearman rank correlations (ρ), because place counts are skewed. "Per resident" rates leave out the five tracts with fewer than 500 residents.

These sections are written to become the web map's story sections.

---

## 1. One in four residents lives in a third place desert

A desert is a unit in the bottom quarter of Harris County by number of third places, which is the TPI's "limited availability" band.

- **289 tracts are deserts, home to 1.11 million people (23.5% of the county).**
- **87 tracts have no third place at all.** About 315,000 people live in them.
- At the CTA level, 38 CTAs are deserts by count, home to 514,000 people (10.9%).

The CTA share is lower because CTAs vary a lot in size, and the count measure favors large ones (see section 2).

## 2. For CTAs, measure per resident, not by raw count

Tracts are drawn to hold similar populations: half of Harris County tracts have between 2,792 and 5,096 residents. So a raw count works for comparing tracts, which is how the TPI scores them.

CTAs are not built that way. They hold between 1 and 33 tracts and between about 2,000 and 144,000 residents. A CTA's place count tracks its size (ρ = 0.72 with the number of tracts), so ranking CTAs by count mostly ranks them by size.

![Scatter plot of CTA rank by total places against rank by places per 1,000 residents](figures/cta_count_vs_per_1k.png)

| CTA | Tracts | Residents | Places | Rank by count | Rank per 1,000 residents |
| --- | --- | --- | --- | --- | --- |
| Pasadena | 32 | 144,189 | 115 | 0.85 | 0.08 |
| Alief | 33 | 138,951 | 128 | 0.89 | 0.13 |
| Bear Creek | 18 | 119,933 | 121 | 0.88 | 0.15 |
| South Belt / Ellington | 20 | 95,700 | 73 | 0.67 | 0.06 |
| East Downtown | 1 | 2,057 | 21 | 0.18 | 0.99 |
| Clinton Park Tri-Community | 1 | 1,953 | 14 | 0.08 | 0.95 |
| Medical Center | 2 | 4,313 | 33 | 0.32 | 0.96 |

Pasadena, Alief and Bear Creek look well served by count, but each has about one third place per 1,000 residents, in the bottom sixth of CTAs.

**Recommendation for the map:** use places per 1,000 residents (`per_1k_percentile`) as the default CTA measure, and keep the TPI-style count for tracts.

### Where places per resident is highest and lowest

| Highest per 1,000 residents | Per 1k | | Lowest per 1,000 residents | Per 1k |
| --- | --- | --- | --- | --- |
| Downtown | 10.7 | | Galena Park North | 0.38 |
| IAH | 10.5 | | Edgebrook | 0.51 |
| East Downtown | 10.2 | | Eldridge North | 0.55 |
| Washington East | 9.6 | | Cinco Ranch: Harris | 0.57 |
| Midtown | 8.3 | | Mission Bend: Harris | 0.57 |
| Medical Center | 7.7 | | Katy Northeast | 0.58 |
| Webster | 7.6 | | Westwood | 0.61 |
| Clinton Park Tri-Community | 7.2 | | Lake Houston | 0.66 |
| Third Ward | 6.6 | | Gulfton | 0.67 |
| Settegast | 6.5 | | South Belt / Ellington | 0.76 |

The top of the list includes places that serve workers and visitors more than residents. The IAH CTA's count includes 85 places inside George Bush Intercontinental Airport, a tract with no residents. Downtown and the Medical Center are job centers. Their per-resident rates are real but overstate what nearby residents have.

### Deserts on both measures

18 CTAs, home to 355,000 people, are in the bottom quarter by count *and* by places per resident. That makes them the most robust list of underserved areas:

Galena Park North, Edgebrook, Eldridge North, Cinco Ranch (Harris part), Mission Bend (Harris part), Katy Northeast, Westwood, Lake Houston, Minnetex, Meadowbrook / Allendale, Humble South, Cloverleaf, El Lago, Braeburn, South Acres / Crestmont Park, Hobby, Magnolia Park and South Houston.

The list mixes lower-income areas in the east and southeast (Galena Park North, Cloverleaf, South Acres / Crestmont Park, Magnolia Park) with higher-income suburbs (Eldridge North, Lake Houston, Cinco Ranch). Income alone doesn't predict a desert (section 3).

## 3. Income matters less than expected, but it changes what kind of places there are

Across tracts, the number of third places per resident barely tracks median household income (ρ = 0.06). The relationship is U-shaped: the lowest-income and highest-income fifths of tracts have the most places per resident, and the middle three have the fewest.

![Bar charts of places per 1,000 residents and desert share by tract income quintile](figures/income_quintiles.png)

| Tract income quintile | Median income range | Places per 1,000 | Share that are deserts |
| --- | --- | --- | --- |
| Q1 (lowest) | $11,936 – $42,729 | 2.12 | 31% |
| Q2 | $42,740 – $58,333 | 1.84 | 24% |
| Q3 | $58,427 – $75,078 | 1.82 | 30% |
| Q4 | $75,216 – $105,667 | 1.74 | 27% |
| Q5 (highest) | $105,677 – $250,001 | 2.50 | 17% |

The highest-income tracts are the least likely to be deserts (17%). The lowest-income tracts are the most likely (31%), even though their average rate per resident is second highest. They also have the largest share of tracts with no third place at all: 11%, vs. 5% in the highest-income fifth.

The bigger difference is in the *kind* of third place:

![Bar charts of places per 1,000 residents by income quintile for four categories](figures/income_category_mix.png)

- **Civic places fall with income:** 0.78 per 1,000 residents in the lowest-income fifth, 0.30–0.35 in the top two. Places of worship are 1,956 of the county's 2,314 civic places, so in lower-income neighborhoods the church is often the main third place.
- **Convenience stores and other traditional retail fall with income:** 0.28 vs. 0.16.
- **Food and drink, and public spaces, rise steeply in the top fifth:** restaurants, cafes and bars at 1.13 per 1,000 (vs. 0.48–0.71 elsewhere), and parks, gardens and squares at 0.38 (vs. 0.16–0.21).

## 4. Family neighborhoods have the fewest third places per resident

The strongest pattern in the data is with children. CTAs with a larger share of residents under 18 have fewer third places per resident (ρ = −0.49). The pattern is weaker for tracts (ρ = −0.28) but runs the same way.

![Scatter plot of CTA share of residents under 18 against places per 1,000 residents](figures/cta_children_per_1k.png)

The high-rate CTAs are the dense, adult-heavy core: Downtown, Midtown, Washington East, East Downtown and Montrose. Of the 81 CTAs where more than a quarter of residents are children, 56 have fewer than two third places per 1,000 residents. Many are newer suburbs whose land use is mostly residential subdivisions. IAH is the outlier because of its airport tract.

Education follows the same direction more weakly (ρ = 0.21 between percent with a bachelor's degree and places per resident, for CTAs).

## 5. What CTAs are missing

| Missing entirely | CTAs (of 143) |
| --- | --- |
| Any cultural or arts venue (theatre, cinema, arts centre) | 98 |
| A library | 76 |
| A community centre | 53 |
| A cafe or coffee shop | 46 |
| A park | 4 |

In the median CTA, food and drink make up 31% of third places and civic places 25%. Public spaces are 11%, traditional retail 9% and personal services 5%. Cultural, commercial and entertainment venues are rare everywhere.

Some of these gaps may reflect OpenStreetMap coverage rather than real absences: a library or community centre counts only if it is mapped and tagged as one. Check the library and community-centre gaps against the Harris County Public Library and Houston Public Library branch lists before reporting them as service gaps.

## 6. Harris County compared with the nation

- On the published TPI 1.1 (November 2024 OSM), the median Harris County tract ranks at the **36th percentile** nationally within its urban/rural class. **39% of Harris County tracts** fall in the national bottom quarter.
- Harris County is overwhelmingly urban by the TPI's classes: 1,066 tracts are in an Urbanized Area and 49 are Rural.
- `national_percentile` ranks this project's 2026 counts against the TPI's 2024 national distribution. It raises the median Harris County tract to the 43rd percentile, but most of that rise is OSM growth since 2024, which happened elsewhere too. **For national comparisons, use the published TPI score (`tpi_percentile`)**. Use this project's local percentiles for comparisons within Harris County.

## 7. How far to trust it

- **Mapping effort varies.** Between the TPI's pull and this one, counts grew most in Atascocita (+144 places), La Porte / Shoreacres (+78) and Spring Southwest (+50). A spot check of the tract with the largest gain, in Atascocita, found the increase was new mapping (see validation.md). Areas that haven't had that attention will look emptier than they are.
- **The named-only rule doesn't fall evenly.** 24–26% of places in the top two income quintiles have no name, vs. 17% in the lowest, so leaving out unnamed places removes more from higher-income areas.
- **Named places only.** Scores leave out the 2,716 places without a name. 70% are parks, sports grounds and gardens, and about 400 are convenience stores. This matches the TPI, but undercounts public space.
- **Presence, not quality or access.** A count says nothing about cost, hours, welcome or how easy a place is to reach on foot. The TPI's own limitations apply.
- **Boundaries cut through neighborhoods.** A resident near a tract or CTA edge may be well served by places just across the line. A walking-distance measure (in the plan's "Later" list) would fix this.

---

## Decision

**Default map measures (decided Nov 29, 2026):** CTAs use places per 1,000 residents (`per_1k_percentile`), because counts favor large CTAs (section 2). Tracts use the TPI-style count (`local_percentile`). Both measures stay available in the map's measure picker.
