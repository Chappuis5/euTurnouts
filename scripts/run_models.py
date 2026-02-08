from __future__ import annotations

import sys
from pathlib import Path

import nbformat
import pandas as pd
from nbclient import NotebookClient
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import NOTEBOOKS_DIR, PROCESSED_DIR
from src.models import run_models
from src.report_html import build_html_report
from src.viz import coefficient_plot, partial_relationship_plots


def _build_notebook() -> Path:
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    nb_path = NOTEBOOKS_DIR / "01_report.ipynb"

    nb = new_notebook(
        cells=[
            new_markdown_cell(
                "# EP Turnout and Socio-economic Conditions\n"
                "This notebook is auto-generated and executed by `scripts/run_models.py`."
            ),
            new_code_cell(
                "import pandas as pd\n"
                "panel = pd.read_parquet('data/processed/panel_master.parquet')\n"
                "panel.head()"
            ),
            new_code_cell(
                "panel[['turnout','unemp_rate','gdp_pc_pps','tertiary_share','pop_density','share_65plus']].describe()"
            ),
            new_code_cell(
                "panel_fe = pd.read_csv('outputs/tables/panel_fe_results.csv')\n"
                "panel_fe"
            ),
            new_code_cell(
                "model_summary = pd.read_csv('outputs/tables/model_comparison_summary.csv')\n"
                "model_summary"
            ),
        ]
    )

    client = NotebookClient(
        nb,
        timeout=900,
        kernel_name="python3",
        resources={"metadata": {"path": str(ROOT)}},
    )
    client.execute()

    nb_path.write_text(nbformat.writes(nb), encoding="utf-8")
    return nb_path


def main() -> None:
    panel_path = PROCESSED_DIR / "panel_master.parquet"
    if not panel_path.exists():
        raise FileNotFoundError(
            f"Missing {panel_path}. Run `make pipeline` before `make models`."
        )

    panel = pd.read_parquet(panel_path)
    outputs = run_models(panel)

    coefficient_plot(outputs["panel_fe_results"])
    partial_relationship_plots(outputs["model_data"])
    report_path = build_html_report()
    notebook_path = _build_notebook()

    print(f"Models completed. HTML report: {report_path}")
    print(f"Executed notebook: {notebook_path}")


if __name__ == "__main__":
    main()
