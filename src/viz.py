from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .config import FIGURES_DIR


def coefficient_plot(panel_fe_results: pd.DataFrame) -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    data = panel_fe_results[panel_fe_results["model"].isin(["Model B", "Model C"])].copy()
    if data.empty:
        return

    term_map = {
        "unemp_rate": "Unemployment rate",
        "gdp_pc_pps": "GDP per capita (PPS)",
        "tertiary_share": "Tertiary attainment",
        "pop_density": "Population density",
        "share_65plus": "Share 65+",
        "z_unemp_rate": "z(Unemployment rate)",
        "z_gdp_pc_pps": "z(GDP per capita)",
        "z_tertiary_share": "z(Tertiary attainment)",
        "z_pop_density": "z(Population density)",
        "z_share_65plus": "z(Share 65+)",
    }
    data["term_label"] = data["term"].map(term_map).fillna(data["term"])
    data = data.sort_values(["model", "term_label"])  # deterministic order

    plt.figure(figsize=(8.5, 5.8))
    sns.pointplot(
        data=data,
        x="coef",
        y="term_label",
        hue="model",
        dodge=0.5,
        palette=["#1f77b4", "#d62728"],
        linestyle="none",
    )

    # Manual CI overlays.
    for _, row in data.iterrows():
        plt.plot(
            [row["ci_low_region_cluster"], row["ci_high_region_cluster"]],
            [row["term_label"], row["term_label"]],
            color="#444444",
            linewidth=1.2,
            alpha=0.75,
        )

    plt.axvline(0, color="#222222", linestyle="--", linewidth=1)
    plt.title("Coefficient Plot: Model B and Model C (95% CI)")
    plt.xlabel("Estimated coefficient")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "coefficient_plot_model_bc.png", dpi=220)
    plt.close()


def _binned_scatter(df: pd.DataFrame, x_col: str, x_label: str, file_name: str) -> None:
    clean = df[[x_col, "turnout", "country", "election_year"]].dropna().copy()
    if clean.empty:
        return

    # Use quantile bins; fallback to equal bins when needed.
    try:
        clean["bin"] = pd.qcut(clean[x_col], q=min(8, clean[x_col].nunique()), duplicates="drop")
    except Exception:
        clean["bin"] = pd.cut(clean[x_col], bins=6)

    binned = (
        clean.groupby("bin", observed=True, as_index=False)
        .agg(x=(x_col, "mean"), turnout=("turnout", "mean"), n=("turnout", "size"))
        .dropna()
    )

    plt.figure(figsize=(7.2, 4.8))
    sns.scatterplot(data=clean, x=x_col, y="turnout", hue="country", alpha=0.45, s=55)
    sns.lineplot(data=binned, x="x", y="turnout", color="#111111", linewidth=2.0, marker="o")
    plt.title(f"Partial Relationship (Binned): {x_label}")
    plt.xlabel(x_label)
    plt.ylabel("Turnout (%)")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / file_name, dpi=220)
    plt.close()


def partial_relationship_plots(model_data: pd.DataFrame) -> None:
    _binned_scatter(
        model_data,
        x_col="unemp_rate",
        x_label="Unemployment rate (%)",
        file_name="partial_relationship_unemployment.png",
    )
    _binned_scatter(
        model_data,
        x_col="gdp_pc_pps",
        x_label="GDP per capita (PPS)",
        file_name="partial_relationship_gdp_pps.png",
    )
