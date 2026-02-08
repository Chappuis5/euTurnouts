from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from .config import COVARIATE_COLS, OUTCOME_COL, TABLES_DIR, Z_COVARIATE_COLS


def _fit_region_cluster(formula: str, data: pd.DataFrame):
    model = smf.ols(formula=formula, data=data)
    return model.fit(cov_type="cluster", cov_kwds={"groups": data["region_id"]})


def _fit_two_way_cluster(formula: str, data: pd.DataFrame):
    model = smf.ols(formula=formula, data=data)
    groups = np.column_stack(
        [
            pd.Categorical(data["region_id"]).codes,
            pd.Categorical(data["country"]).codes,
        ]
    )
    return model.fit(cov_type="cluster", cov_kwds={"groups": groups})


def _coef_rows(
    model_name: str,
    formula: str,
    terms: List[str],
    fit_region,
    fit_two_way=None,
) -> List[Dict[str, float]]:
    rows: List[Dict[str, float]] = []
    for term in terms:
        coef = float(fit_region.params.get(term, np.nan))
        se = float(fit_region.bse.get(term, np.nan))
        pval = float(fit_region.pvalues.get(term, np.nan))
        ci_low = coef - 1.96 * se if np.isfinite(se) else np.nan
        ci_high = coef + 1.96 * se if np.isfinite(se) else np.nan

        se_two_way = np.nan
        pval_two_way = np.nan
        if fit_two_way is not None:
            se_two_way = float(fit_two_way.bse.get(term, np.nan))
            pval_two_way = float(fit_two_way.pvalues.get(term, np.nan))

        rows.append(
            {
                "model": model_name,
                "formula": formula,
                "term": term,
                "coef": coef,
                "std_err_region_cluster": se,
                "p_value_region_cluster": pval,
                "ci_low_region_cluster": ci_low,
                "ci_high_region_cluster": ci_high,
                "std_err_two_way_cluster": se_two_way,
                "p_value_two_way_cluster": pval_two_way,
            }
        )
    return rows


def run_models(panel: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    required = [OUTCOME_COL, "region_id", "country", "election_year"] + COVARIATE_COLS + Z_COVARIATE_COLS
    df = panel.copy()
    df = df.dropna(subset=required)
    if df.empty:
        raise RuntimeError("Model dataset is empty after dropping missing values.")

    df["country_election"] = df["country"] + "_" + df["election_year"].astype(str)

    model_specs = [
        (
            "Model A",
            "turnout ~ unemp_rate + gdp_pc_pps + tertiary_share + pop_density + share_65plus + C(region_id) + C(election_year)",
            COVARIATE_COLS,
        ),
        (
            "Model B",
            "turnout ~ unemp_rate + gdp_pc_pps + tertiary_share + pop_density + share_65plus + C(region_id) + C(country_election)",
            COVARIATE_COLS,
        ),
        (
            "Model C",
            "turnout ~ z_unemp_rate + z_gdp_pc_pps + z_tertiary_share + z_pop_density + z_share_65plus + C(region_id) + C(country_election)",
            Z_COVARIATE_COLS,
        ),
    ]

    coef_rows: List[Dict[str, float]] = []
    summary_rows: List[Dict[str, float]] = []

    for name, formula, terms in model_specs:
        fit_region = _fit_region_cluster(formula, df)

        fit_two_way = None
        two_way_status = "not_attempted"
        if name in {"Model B", "Model C"}:
            try:
                fit_two_way = _fit_two_way_cluster(formula, df)
                two_way_status = "available"
            except Exception:
                fit_two_way = None
                two_way_status = "failed"

        coef_rows.extend(_coef_rows(name, formula, terms, fit_region, fit_two_way))

        summary_rows.append(
            {
                "model": name,
                "formula": formula,
                "n_obs": int(fit_region.nobs),
                "r_squared": float(fit_region.rsquared),
                "adj_r_squared": float(fit_region.rsquared_adj),
                "aic": float(fit_region.aic),
                "bic": float(fit_region.bic),
                "two_way_cluster_status": two_way_status,
            }
        )

    panel_fe_results = pd.DataFrame(coef_rows)
    model_comparison_summary = pd.DataFrame(summary_rows)

    # Cross-sectional regressions by election year.
    cross_rows: List[Dict[str, float]] = []
    for year, sub in df.groupby("election_year"):
        sub = sub.copy()
        if sub["country"].nunique() > 1:
            formula = (
                "turnout ~ unemp_rate + gdp_pc_pps + tertiary_share + "
                "pop_density + share_65plus + C(country)"
            )
        else:
            formula = "turnout ~ unemp_rate + gdp_pc_pps + tertiary_share + pop_density + share_65plus"

        fit = smf.ols(formula=formula, data=sub).fit(cov_type="HC1")
        for term in COVARIATE_COLS:
            coef = float(fit.params.get(term, np.nan))
            se = float(fit.bse.get(term, np.nan))
            cross_rows.append(
                {
                    "election_year": int(year),
                    "term": term,
                    "coef": coef,
                    "std_err": se,
                    "p_value": float(fit.pvalues.get(term, np.nan)),
                    "ci_low": coef - 1.96 * se if np.isfinite(se) else np.nan,
                    "ci_high": coef + 1.96 * se if np.isfinite(se) else np.nan,
                    "n_obs": int(fit.nobs),
                    "r_squared": float(fit.rsquared),
                    "formula": formula,
                }
            )
    cross_section_results = pd.DataFrame(cross_rows)

    # Heterogeneity / non-linearity: quadratic GDP term in FE specification.
    hetero_formula = (
        "turnout ~ unemp_rate + gdp_pc_pps + I(gdp_pc_pps ** 2) + tertiary_share + "
        "pop_density + share_65plus + C(region_id) + C(country_election)"
    )
    hetero_fit = _fit_region_cluster(hetero_formula, df)
    hetero_rows: List[Dict[str, float]] = []
    for term in ["gdp_pc_pps", "I(gdp_pc_pps ** 2)"] + [
        "unemp_rate",
        "tertiary_share",
        "pop_density",
        "share_65plus",
    ]:
        coef = float(hetero_fit.params.get(term, np.nan))
        se = float(hetero_fit.bse.get(term, np.nan))
        hetero_rows.append(
            {
                "model": "Model B + GDP quadratic",
                "term": term,
                "coef": coef,
                "std_err_region_cluster": se,
                "p_value_region_cluster": float(hetero_fit.pvalues.get(term, np.nan)),
                "ci_low_region_cluster": coef - 1.96 * se if np.isfinite(se) else np.nan,
                "ci_high_region_cluster": coef + 1.96 * se if np.isfinite(se) else np.nan,
                "formula": hetero_formula,
                "n_obs": int(hetero_fit.nobs),
                "r_squared": float(hetero_fit.rsquared),
            }
        )
    heterogeneity_results = pd.DataFrame(hetero_rows)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    panel_fe_results.to_csv(TABLES_DIR / "panel_fe_results.csv", index=False)
    model_comparison_summary.to_csv(TABLES_DIR / "model_comparison_summary.csv", index=False)
    cross_section_results.to_csv(TABLES_DIR / "cross_section_results_by_year.csv", index=False)
    heterogeneity_results.to_csv(TABLES_DIR / "heterogeneity_results.csv", index=False)

    return {
        "panel_fe_results": panel_fe_results,
        "model_comparison_summary": model_comparison_summary,
        "cross_section_results_by_year": cross_section_results,
        "heterogeneity_results": heterogeneity_results,
        "model_data": df,
    }
