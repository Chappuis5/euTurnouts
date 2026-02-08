from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import (
    CONSTITUENCY_TO_REGION,
    COUNTRIES_SCOPE,
    COVARIATE_COLS,
    ELECTION_YEARS,
    FIGURES_DIR,
    GEO_FALLBACK,
    OUTCOME_COL,
    PROCESSED_DIR,
    RAW_FILES,
    REGION_COMPONENTS,
    REGION_LABELS,
    TABLES_DIR,
    Z_COVARIATE_COLS,
    ensure_directories,
)
from .utils import (
    build_lookup,
    choose_geo_value,
    melt_years,
    normalize_constituency,
    normalize_country,
    weighted_mean,
)


def _load_turnout_panel() -> pd.DataFrame:
    turnout_path = RAW_FILES["turnout"]
    if not turnout_path.exists():
        raise FileNotFoundError(
            f"Missing turnout raw file at {turnout_path}. Run pipeline with downloads enabled first."
        )

    turnout = pd.read_csv(turnout_path, encoding="utf-8-sig")
    turnout["country"] = turnout["country"].map(normalize_country)
    turnout["constituency_norm"] = turnout["constituency"].map(normalize_constituency)
    turnout["year"] = pd.to_numeric(turnout["year"], errors="coerce").astype("Int64")
    turnout["eligible"] = pd.to_numeric(turnout["eligible"], errors="coerce")
    turnout["votes_total"] = pd.to_numeric(turnout["votes_total"], errors="coerce")

    turnout = turnout[
        turnout["country"].isin(COUNTRIES_SCOPE) & turnout["year"].isin(ELECTION_YEARS)
    ].copy()

    grouped = (
        turnout.groupby(["country", "constituency_norm", "year"], as_index=False)
        .agg(eligible_voters=("eligible", "first"), votes_total=("votes_total", "first"))
        .copy()
    )

    grouped["region_id"] = grouped["constituency_norm"].map(CONSTITUENCY_TO_REGION)
    missing_regions = grouped[grouped["region_id"].isna()][["country", "constituency_norm"]]
    if not missing_regions.empty:
        missing_list = missing_regions.drop_duplicates().to_dict(orient="records")
        raise RuntimeError(
            "Unmapped constituencies detected. Add them to CONSTITUENCY_TO_REGION. "
            f"Missing: {missing_list}"
        )

    grouped["turnout"] = 100.0 * grouped["votes_total"] / grouped["eligible_voters"]
    grouped["region_label"] = grouped["region_id"].map(REGION_LABELS)
    grouped = grouped.rename(columns={"year": "election_year"})
    grouped["election_year"] = grouped["election_year"].astype(int)
    grouped["pre_election_year"] = grouped["election_year"] - 1

    duplicates = grouped.duplicated(["region_id", "election_year"]).sum()
    if duplicates > 0:
        raise RuntimeError("Turnout panel has duplicate (region_id, election_year) rows after harmonization.")

    grouped = grouped[
        [
            "region_id",
            "region_label",
            "country",
            "election_year",
            "pre_election_year",
            "eligible_voters",
            "votes_total",
            "turnout",
        ]
    ]
    return grouped.sort_values(["country", "region_id", "election_year"]).reset_index(drop=True)


def _filter_geo(df: pd.DataFrame) -> pd.DataFrame:
    keep = df.copy()
    keep["geo"] = keep["geo"].astype(str).str.strip()
    # Keep IT/PL country, NUTS1, and NUTS2 levels for fallback hierarchy.
    mask = keep["geo"].str.match(r"^(IT|PL)[A-Z0-9]{0,2}$")
    return keep[mask].copy()


def _load_unemployment() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["unemployment"])
    long_df = melt_years(df, "unemp_rate")
    long_df = long_df[
        (long_df["isced11"] == "TOTAL")
        & (long_df["sex"] == "T")
        & (long_df["age"] == "Y15-74")
        & (long_df["unit"] == "PC")
    ].copy()
    long_df = long_df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    return _filter_geo(long_df[["geo", "year", "unemp_rate"]])


def _load_gdp() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["gdp_pps"])
    long_df = melt_years(df, "gdp_pc_pps")
    long_df = long_df[long_df["unit"] == "PPS_HAB_EU27_2020"].copy()
    long_df = long_df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    return _filter_geo(long_df[["geo", "year", "gdp_pc_pps"]])


def _load_tertiary() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["tertiary"])
    long_df = melt_years(df, "tertiary_share")
    long_df = long_df[
        (long_df["isced11"] == "ED5-8")
        & (long_df["sex"] == "T")
        & (long_df["age"] == "Y25-64")
        & (long_df["unit"] == "PC")
    ].copy()
    long_df = long_df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    return _filter_geo(long_df[["geo", "year", "tertiary_share"]])


def _load_density() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["pop_density"])
    long_df = melt_years(df, "pop_density")
    long_df = long_df[long_df["unit"] == "PER_KM2"].copy()
    long_df = long_df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    return _filter_geo(long_df[["geo", "year", "pop_density"]])


def _load_age_structure() -> pd.DataFrame:
    df = pd.read_csv(RAW_FILES["age_structure"])
    long_df = melt_years(df, "value")
    long_df = long_df[(long_df["sex"] == "T") & (long_df["unit"] == "NR")].copy()
    long_df = long_df.rename(columns={"geo\\TIME_PERIOD": "geo"})
    long_df = _filter_geo(long_df[["geo", "year", "age", "value"]])

    total = long_df[long_df["age"] == "TOTAL"].rename(columns={"value": "pop_total"})
    old = long_df[long_df["age"] == "Y_GE65"].rename(columns={"value": "pop_65"})

    merged = total[["geo", "year", "pop_total"]].merge(
        old[["geo", "year", "pop_65"]], on=["geo", "year"], how="outer"
    )
    merged["share_65plus"] = 100.0 * merged["pop_65"] / merged["pop_total"]
    return merged


def _available_nuts2_codes(*dfs: pd.DataFrame) -> List[str]:
    geos: set[str] = set()
    for df in dfs:
        geos.update([g for g in df["geo"].dropna().astype(str).unique() if len(g) == 4])
    return sorted(geos)


def _component_codes(region_id: str, nuts2_codes: List[str]) -> List[str]:
    spec = REGION_COMPONENTS[region_id]
    if spec["kind"] == "codes":
        return list(spec["values"])

    prefixes = spec["values"]
    selected: List[str] = []
    for prefix in prefixes:
        selected.extend([g for g in nuts2_codes if g.startswith(prefix)])
    return sorted(set(selected))


def _merge_covariates(turnout_panel: pd.DataFrame) -> pd.DataFrame:
    unemp = _load_unemployment()
    gdp = _load_gdp()
    tertiary = _load_tertiary()
    density = _load_density()
    age = _load_age_structure()

    nuts2_codes = _available_nuts2_codes(unemp, gdp, tertiary, density, age)

    unemp_lookup = build_lookup(unemp, "unemp_rate")
    gdp_lookup = build_lookup(gdp, "gdp_pc_pps")
    tertiary_lookup = build_lookup(tertiary, "tertiary_share")
    density_lookup = build_lookup(density, "pop_density")
    pop_total_lookup = build_lookup(age[["geo", "year", "pop_total"]], "pop_total")
    pop65_lookup = build_lookup(age[["geo", "year", "pop_65"]], "pop_65")

    cov_rows: List[Dict[str, float]] = []
    for row in turnout_panel.itertuples(index=False):
        region_id = row.region_id
        pre_year = int(row.pre_election_year)
        components = _component_codes(region_id, nuts2_codes)

        pop_weights: List[float] = []
        unemp_vals: List[float] = []
        gdp_vals: List[float] = []
        tertiary_vals: List[float] = []
        density_vals: List[float] = []
        pop_total_vals: List[float] = []
        pop65_vals: List[float] = []

        for geo in components:
            w, _ = choose_geo_value(pop_total_lookup, geo, pre_year, GEO_FALLBACK)
            u, _ = choose_geo_value(unemp_lookup, geo, pre_year, GEO_FALLBACK)
            g, _ = choose_geo_value(gdp_lookup, geo, pre_year, GEO_FALLBACK)
            t, _ = choose_geo_value(tertiary_lookup, geo, pre_year, GEO_FALLBACK)
            d, _ = choose_geo_value(density_lookup, geo, pre_year, GEO_FALLBACK)
            p65, _ = choose_geo_value(pop65_lookup, geo, pre_year, GEO_FALLBACK)

            pop_weights.append(w)
            unemp_vals.append(u)
            gdp_vals.append(g)
            tertiary_vals.append(t)
            density_vals.append(d)
            pop_total_vals.append(w)
            pop65_vals.append(p65)

        share_65plus = np.nan
        pop_total_sum = float(np.nansum(pop_total_vals)) if len(pop_total_vals) else np.nan
        pop65_sum = float(np.nansum(pop65_vals)) if len(pop65_vals) else np.nan
        if np.isfinite(pop_total_sum) and pop_total_sum > 0 and np.isfinite(pop65_sum):
            share_65plus = 100.0 * pop65_sum / pop_total_sum

        cov_rows.append(
            {
                "region_id": region_id,
                "election_year": int(row.election_year),
                "unemp_rate": weighted_mean(unemp_vals, pop_weights),
                "gdp_pc_pps": weighted_mean(gdp_vals, pop_weights),
                "tertiary_share": weighted_mean(tertiary_vals, pop_weights),
                "pop_density": weighted_mean(density_vals, pop_weights),
                "share_65plus": share_65plus,
            }
        )

    covariates = pd.DataFrame(cov_rows)
    panel = turnout_panel.merge(covariates, on=["region_id", "election_year"], how="left")

    for col in COVARIATE_COLS:
        mean = panel[col].mean(skipna=True)
        std = panel[col].std(skipna=True)
        panel[f"z_{col}"] = (panel[col] - mean) / std if std and np.isfinite(std) else np.nan

    panel = panel.sort_values(["country", "region_id", "election_year"]).reset_index(drop=True)
    return panel


def _data_quality_tables(panel: pd.DataFrame) -> None:
    numeric_cols = [OUTCOME_COL] + COVARIATE_COLS + Z_COVARIATE_COLS

    summary_rows = []
    for col in numeric_cols:
        series = pd.to_numeric(panel[col], errors="coerce")
        summary_rows.append(
            {
                "variable": col,
                "n_obs": int(series.notna().sum()),
                "missing_count": int(series.isna().sum()),
                "missing_pct": float(series.isna().mean() * 100.0),
                "mean": float(series.mean(skipna=True)),
                "std": float(series.std(skipna=True)),
                "min": float(series.min(skipna=True)),
                "max": float(series.max(skipna=True)),
            }
        )
    pd.DataFrame(summary_rows).to_csv(TABLES_DIR / "data_quality_summary.csv", index=False)

    miss = panel[["election_year"] + [OUTCOME_COL] + COVARIATE_COLS].melt(
        id_vars=["election_year"], var_name="variable", value_name="value"
    )
    missing_table = (
        miss.assign(is_missing=miss["value"].isna().astype(int))
        .groupby(["election_year", "variable"], as_index=False)
        .agg(missing_count=("is_missing", "sum"), missing_pct=("is_missing", "mean"))
    )
    missing_table["missing_pct"] *= 100.0
    missing_table.to_csv(TABLES_DIR / "missingness_by_variable_election_year.csv", index=False)

    coverage = (
        panel.groupby(["country", "election_year"], as_index=False)
        .agg(n_regions=("region_id", "nunique"), mean_turnout=("turnout", "mean"))
        .sort_values(["country", "election_year"])
    )
    coverage.to_csv(TABLES_DIR / "coverage_by_country_year.csv", index=False)


def _data_quality_figures(panel: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid")

    # Missingness heatmap
    missing = panel[["election_year"] + [OUTCOME_COL] + COVARIATE_COLS].melt(
        id_vars=["election_year"], var_name="variable", value_name="value"
    )
    missing = (
        missing.assign(missing=missing["value"].isna().astype(int))
        .groupby(["variable", "election_year"], as_index=False)["missing"]
        .mean()
    )
    heat = missing.pivot(index="variable", columns="election_year", values="missing") * 100.0

    plt.figure(figsize=(9, 4.5))
    sns.heatmap(heat, annot=True, fmt=".1f", cmap="YlOrBr", cbar_kws={"label": "% missing"})
    plt.title("Missingness by Variable and Election Year")
    plt.xlabel("Election year")
    plt.ylabel("Variable")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "missingness_heatmap.png", dpi=200)
    plt.close()

    # Turnout distribution by year
    plt.figure(figsize=(8, 4.8))
    sns.boxplot(data=panel, x="election_year", y="turnout", color="#4C78A8")
    sns.stripplot(data=panel, x="election_year", y="turnout", hue="country", dodge=False, alpha=0.5)
    plt.title("Turnout Distribution by Election Year")
    plt.xlabel("Election year")
    plt.ylabel("Turnout (%)")
    plt.legend(title="Country", frameon=False)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "turnout_distribution_by_year.png", dpi=200)
    plt.close()

    # Required scatter (single figure, no subplot)
    plt.figure(figsize=(7.5, 5.0))
    sns.scatterplot(data=panel, x="unemp_rate", y="turnout", hue="country", style="election_year", s=75)
    sns.regplot(
        data=panel,
        x="unemp_rate",
        y="turnout",
        scatter=False,
        color="#333333",
        line_kws={"linewidth": 1.5},
    )
    plt.title("Turnout vs Unemployment (Pre-election)")
    plt.xlabel("Unemployment rate (%)")
    plt.ylabel("Turnout (%)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "turnout_vs_key_covariates_scatter.png", dpi=200)
    plt.close()

    # Trend turnout by country
    trend = (
        panel.groupby(["country", "election_year"], as_index=False)["turnout"]
        .mean()
        .sort_values(["country", "election_year"])
    )
    plt.figure(figsize=(7.5, 4.6))
    sns.lineplot(data=trend, x="election_year", y="turnout", hue="country", marker="o")
    plt.title("Average Turnout Trend by Country")
    plt.xlabel("Election year")
    plt.ylabel("Average turnout (%)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "trend_turnout_by_country.png", dpi=200)
    plt.close()


def build_master_panel() -> pd.DataFrame:
    ensure_directories()

    turnout_panel = _load_turnout_panel()
    panel = _merge_covariates(turnout_panel)

    panel.to_parquet(PROCESSED_DIR / "panel_master.parquet", index=False)
    panel.to_csv(PROCESSED_DIR / "panel_master.csv", index=False)
    panel.to_parquet(PROCESSED_DIR / "cross_section_master.parquet", index=False)

    _data_quality_tables(panel)
    _data_quality_figures(panel)

    return panel
