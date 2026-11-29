"""Phase 3 analysis: summary tables, correlations and figures.

Reads data/processed/tract_scores.csv and cta_scores.csv. Writes:
  data/processed/analysis/*.csv   tables quoted in docs/findings.md
  docs/figures/*.png              figures for docs/findings.md
and prints the headline numbers.

Per-resident rates exclude units with fewer than 500 residents (left blank by
build_scores.py). Correlations are Spearman rank correlations, since place
counts are skewed.
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from common import PROCESSED, ROOT, TPI_CATEGORIES  # noqa: E402

OUT = PROCESSED / "analysis"
FIG = ROOT / "docs" / "figures"

# Reference palette (light mode): one series, recessive axes.
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e4e3df"
BLUE = "#2a78d6"
BLUE_LIGHT = "#86b6ef"

CATEGORY_LABELS = {
    "food_beverage": "Food and beverage",
    "personal_service": "Personal services",
    "traditional_retail": "Traditional retail",
    "civic_educational": "Civic and educational",
    "public_spaces": "Public spaces",
    "cultural_arts": "Cultural and arts",
    "commercial_retail": "Commercial retail",
    "fitness_wellness": "Fitness and wellness",
    "work_creation": "Work and creation",
    "entertainment_gaming": "Entertainment and gaming",
}
QUINTILES = ["Q1\nlowest", "Q2", "Q3", "Q4", "Q5\nhighest"]


def style(ax, xlabel="", ylabel=""):
    ax.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK_2, labelsize=9, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel, color=INK_2, fontsize=9)
    ax.set_ylabel(ylabel, color=INK_2, fontsize=9)


def new_fig(w=7.5, h=4.2, ncols=1):
    fig, axes = plt.subplots(1, ncols, figsize=(w, h), facecolor=SURFACE)
    return fig, axes


def save(fig, name, title, subtitle):
    h = fig.get_figheight()
    fig.suptitle(title, x=0.02, y=1 - 0.12 / h, ha="left", va="top", fontsize=12, color=INK,
                 fontweight="bold")
    fig.text(0.02, 1 - 0.42 / h, subtitle, ha="left", va="top", fontsize=9, color=INK_2)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.62 / h))
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / name, dpi=200, facecolor=SURFACE)
    plt.close(fig)


def bars(ax, labels, values, fmt="{:.2f}"):
    b = ax.bar(labels, values, color=BLUE, width=0.62)
    for rect, v in zip(b, values):
        ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height(), fmt.format(v),
                ha="center", va="bottom", fontsize=8, color=INK_2)


def main() -> None:
    t = pd.read_csv(PROCESSED / "tract_scores.csv", dtype={"geoid": str})
    c = pd.read_csv(PROCESSED / "cta_scores.csv")
    OUT.mkdir(parents=True, exist_ok=True)
    stats: dict = {}

    # ---- 1. Correlations ----
    measures = ["total_places", "places_per_1k", "places_per_sqmi"]
    rows = []
    for unit, df, inc in (("tract", t, "median_income"), ("cta", c, "median_income_est")):
        drivers = {"total_population": "Population", "land_sqmi": "Land area",
                   inc: "Median income", "pct_bachelors": "% bachelor's+",
                   "pct_under_18": "% under 18"}
        if unit == "cta":
            drivers = {"n_tracts": "Tracts in CTA", **drivers}
        corr = df[measures + list(drivers)].corr(method="spearman")
        for m in measures:
            for d, label in drivers.items():
                rows.append({"unit": unit, "measure": m, "driver": label,
                             "spearman": round(corr.loc[m, d], 3)})
    corr = pd.DataFrame(rows)
    corr.to_csv(OUT / "correlations.csv", index=False)

    # ---- 2. Deserts ----
    for unit, df in (("tract", t), ("cta", c)):
        pop = df["total_population"].sum()
        d = df[df["desert"]]
        stats[f"{unit}_deserts"] = int(len(d))
        stats[f"{unit}_desert_pop"] = int(d["total_population"].sum())
        stats[f"{unit}_desert_pop_share"] = round(d["total_population"].sum() / pop, 3)
    c["per_1k_desert"] = c["per_1k_percentile"] < 0.25
    both = c[c["desert"] & c["per_1k_desert"]]
    stats["cta_per_1k_deserts"] = int(c["per_1k_desert"].sum())
    stats["cta_both_deserts"] = int(len(both))
    stats["cta_both_desert_pop"] = int(both["total_population"].sum())
    cols = ["cta_code", "cta_name", "n_tracts", "total_population", "median_income_est",
            "total_places", "places_per_1k", "local_percentile", "per_1k_percentile"]
    both.sort_values("places_per_1k")[cols].to_csv(OUT / "cta_deserts_both_measures.csv", index=False)

    # ---- 3. Rankings ----
    c.sort_values("total_places", ascending=False)[cols].head(15).to_csv(OUT / "cta_top_count.csv", index=False)
    c.sort_values("places_per_1k", ascending=False)[cols].head(15).to_csv(OUT / "cta_top_per_1k.csv", index=False)
    c.sort_values("places_per_1k")[cols].head(15).to_csv(OUT / "cta_bottom_per_1k.csv", index=False)

    # ---- 4. CTA size bias: count percentile vs per-1k percentile ----
    c["rank_gap"] = c["local_percentile"] - c["per_1k_percentile"]
    gap_cols = cols + ["rank_gap"]
    gaps = pd.concat([
        c.sort_values("rank_gap", ascending=False).head(8),
        c.sort_values("rank_gap").head(8),
    ])[gap_cols]
    gaps.to_csv(OUT / "cta_count_vs_per_1k_gaps.csv", index=False)
    stats["cta_size_corr_count"] = round(c[["n_tracts", "total_places"]].corr("spearman").iloc[0, 1], 3)
    stats["cta_size_corr_per_1k"] = round(c[["n_tracts", "places_per_1k"]].corr("spearman").iloc[0, 1], 3)
    stats["tract_pop_iqr"] = [int(t["total_population"].quantile(q)) for q in (0.25, 0.5, 0.75)]

    fig, ax = new_fig(7.5, 5.2)
    style(ax, "Rank by total places (local percentile)", "Rank by places per 1,000 residents")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.plot([0, 1], [0, 1], color=GRID, linewidth=1.2, zorder=1)
    ax.scatter(c["local_percentile"], c["per_1k_percentile"], s=34, color=BLUE,
               edgecolors=SURFACE, linewidths=1.2, zorder=3)
    label = pd.concat([c.sort_values("rank_gap").head(3), c.sort_values("rank_gap").tail(3)])
    label = label.sort_values("per_1k_percentile")
    for i, r in enumerate(label.itertuples()):
        tracts = f"{r.n_tracts} tract" + ("" if r.n_tracts == 1 else "s")
        right = r.local_percentile > 0.6
        ax.annotate(f"{r.cta_name} ({tracts})", (r.local_percentile, r.per_1k_percentile),
                    xytext=(-7 if right else 7, 4 * (i % 3) - 6 if right else -3),
                    textcoords="offset points", fontsize=8, color=INK_2,
                    ha="right" if right else "left")
    ax.set_xlim(-0.03, 1.12)
    ax.set_ylim(-0.03, 1.03)
    save(fig, "cta_count_vs_per_1k.png",
         "Large CTAs rank high on raw counts, not per resident",
         "143 Kinder CTAs. Points below the line rank higher by count than by places per resident.")

    # ---- 5. Income quintiles (tracts) ----
    ti = t[t["median_income"].notna()].copy()
    ti["inc_q"] = pd.qcut(ti["median_income"], 5, labels=QUINTILES)
    g = ti.groupby("inc_q", observed=True)
    rate = ti[~ti["low_population"]].groupby("inc_q", observed=True)
    q = pd.DataFrame({
        "tracts": g.size(),
        "income_min": g["median_income"].min(),
        "income_max": g["median_income"].max(),
        "mean_places": g["total_places"].mean().round(2),
        "median_places": g["total_places"].median(),
        "places_per_1k": (rate["total_places"].sum() / rate["total_population"].sum() * 1000).round(2),
        "desert_share": g["desert"].mean().round(3),
        "unnamed_share": (g["places_unnamed"].sum() / g["places_all"].sum()).round(3),
    })
    for cat in TPI_CATEGORIES:
        q[f"{cat}_per_1k"] = (rate[f"{cat}_count"].sum() / rate["total_population"].sum() * 1000).round(3)
    q.index = [s.replace("\n", " ") for s in q.index.astype(str)]
    q.index.name = "income_quintile"
    q.to_csv(OUT / "tract_income_quintiles.csv")

    fig, axes = new_fig(7.5, 3.8, ncols=2)
    style(axes[0], "Tract median household income quintile", "Places per 1,000 residents")
    bars(axes[0], QUINTILES, q["places_per_1k"])
    style(axes[1], "Tract median household income quintile", "Share of tracts that are deserts")
    bars(axes[1], QUINTILES, q["desert_share"] * 100, fmt="{:.0f}%")
    save(fig, "income_quintiles.png",
         "Third places by neighborhood income",
         "1,104 Harris County tracts with income data, in five equal groups. Desert = bottom quarter by count.")

    show = ["food_beverage", "civic_educational", "public_spaces", "traditional_retail"]
    fig, grid = plt.subplots(2, 2, figsize=(7.5, 5.6), facecolor=SURFACE, sharex=True)
    for ax, cat in zip(grid.flat, show):
        style(ax, "", "Per 1,000 residents")
        bars(ax, QUINTILES, q[f"{cat}_per_1k"])
        ax.set_title(CATEGORY_LABELS[cat], fontsize=10, color=INK, loc="left")
        ax.set_ylim(0, q[f"{cat}_per_1k"].max() * 1.22)
    for ax in grid[1]:
        ax.set_xlabel("Tract median household income quintile", color=INK_2, fontsize=9)
    save(fig, "income_category_mix.png",
         "What kind of third places, by neighborhood income",
         "Places per 1,000 residents in each income quintile, for the four largest categories.")

    # ---- 6. Children ----
    cc = c[~c["low_population"]]
    fig, ax = new_fig(7.5, 4.6)
    style(ax, "Share of residents under 18 (%)", "Places per 1,000 residents")
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.scatter(cc["pct_under_18"], cc["places_per_1k"], s=34, color=BLUE,
               edgecolors=SURFACE, linewidths=1.2, zorder=3)
    for r in cc.sort_values("places_per_1k", ascending=False).head(4).itertuples():
        ax.annotate(r.cta_name, (r.pct_under_18, r.places_per_1k), xytext=(6, -3),
                    textcoords="offset points", fontsize=8, color=INK_2)
    rho = cc[["pct_under_18", "places_per_1k"]].corr("spearman").iloc[0, 1]
    stats["cta_children_rho"] = round(rho, 3)
    save(fig, "cta_children_per_1k.png",
         "CTAs with more children have fewer third places per resident",
         f"143 Kinder CTAs. Spearman rank correlation {rho:.2f}.")

    # ---- 7. Local vs national ----
    urban = t[t["urban_rural_class"] == "Urbanized Area"]
    stats["national_median_this_project"] = round(t["national_percentile"].median(), 3)
    stats["national_median_tpi"] = round(t["tpi_percentile"].median(), 3)
    stats["national_bottom_quarter_share"] = round((t["national_percentile"] < 0.25).mean(), 3)
    stats["tpi_bottom_quarter_share"] = round((t["tpi_percentile"] < 0.25).mean(), 3)
    stats["urban_tracts"] = int(len(urban))
    stats["rural_tracts"] = int((t["urban_rural_class"] == "Rural").sum())
    nat = t.assign(gap=t["local_percentile"] - t["national_percentile"])
    nat.reindex(nat["gap"].abs().sort_values(ascending=False).index).head(15)[
        ["geoid", "cta_name", "urban_rural_class", "total_places", "local_percentile",
         "national_percentile", "tpi_percentile", "gap"]
    ].to_csv(OUT / "tract_local_vs_national.csv", index=False)
    stats["rural_local_minus_national_mean"] = round(
        nat.loc[nat["urban_rural_class"] == "Rural", "gap"].mean(), 3)
    stats["urban_local_minus_national_mean"] = round(
        nat.loc[nat["urban_rural_class"] == "Urbanized Area", "gap"].mean(), 3)

    # ---- 8. Category gaps by CTA ----
    gaps = pd.DataFrame({
        "ctas_with_no_library": int((c["library_count"] == 0).sum()),
        "ctas_with_no_cafe_or_coffee": int(((c["cafe_count"] + c["coffee_count"]) == 0).sum()),
        "ctas_with_no_park": int((c["park_count"] == 0).sum()),
        "ctas_with_no_community_centre": int((c["community_centre_count"] == 0).sum()),
        "ctas_with_no_cultural_arts": int((c["cultural_arts_count"] == 0).sum()),
    }, index=[0])
    gaps.to_csv(OUT / "cta_missing_types.csv", index=False)
    stats.update(gaps.iloc[0].to_dict())
    share = c[[f"{k}_count" for k in TPI_CATEGORIES]].div(c["total_places"], axis=0)
    share.columns = TPI_CATEGORIES
    stats["median_cta_category_share"] = share.median().round(3).to_dict()

    stats = {k: (v.item() if hasattr(v, "item") else v) for k, v in stats.items()}
    (OUT / "headline_stats.json").write_text(json.dumps(stats, indent=2))
    print(json.dumps(stats, indent=2))
    print(f"Wrote {OUT.relative_to(ROOT)}/ and {FIG.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
