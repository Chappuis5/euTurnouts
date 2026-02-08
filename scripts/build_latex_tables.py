from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import REPORT_TABLES_DIR, TABLES_DIR


def _to_latex(df: pd.DataFrame, path: Path, caption: str, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    latex = df.to_latex(
        index=False,
        escape=True,
        float_format=lambda x: f"{x:.3f}" if isinstance(x, (float, int)) else str(x),
        caption=caption,
        label=label,
        longtable=False,
    )
    path.write_text(latex, encoding="utf-8")


def main() -> None:
    panel_fe = pd.read_csv(TABLES_DIR / "panel_fe_results.csv")
    model_summary = pd.read_csv(TABLES_DIR / "model_comparison_summary.csv")
    hetero = pd.read_csv(TABLES_DIR / "heterogeneity_results.csv")
    cross = pd.read_csv(TABLES_DIR / "cross_section_results_by_year.csv")

    keep_terms = {
        "unemp_rate",
        "gdp_pc_pps",
        "tertiary_share",
        "pop_density",
        "share_65plus",
        "z_unemp_rate",
        "z_gdp_pc_pps",
        "z_tertiary_share",
        "z_pop_density",
        "z_share_65plus",
    }
    panel_view = panel_fe[panel_fe["term"].isin(keep_terms)].copy()
    panel_view = panel_view[
        [
            "model",
            "term",
            "coef",
            "std_err_region_cluster",
            "p_value_region_cluster",
        ]
    ]

    cross_view = cross[
        [
            "election_year",
            "term",
            "coef",
            "std_err",
            "p_value",
            "r_squared",
        ]
    ].copy()

    hetero_view = hetero[
        [
            "term",
            "coef",
            "std_err_region_cluster",
            "p_value_region_cluster",
            "r_squared",
        ]
    ].copy()

    _to_latex(
        panel_view,
        REPORT_TABLES_DIR / "panel_fe_results.tex",
        caption="Panel fixed-effects coefficients.",
        label="tab:panel_fe",
    )
    _to_latex(
        model_summary,
        REPORT_TABLES_DIR / "model_comparison_summary.tex",
        caption="Model fit summary.",
        label="tab:model_summary",
    )
    _to_latex(
        cross_view,
        REPORT_TABLES_DIR / "cross_section_results.tex",
        caption="Cross-sectional robustness by election year.",
        label="tab:cross_section",
    )
    _to_latex(
        hetero_view,
        REPORT_TABLES_DIR / "heterogeneity_results.tex",
        caption="Non-linearity robustness with GDP quadratic term.",
        label="tab:heterogeneity",
    )

    print(f"LaTeX tables written to {REPORT_TABLES_DIR}")


if __name__ == "__main__":
    main()
