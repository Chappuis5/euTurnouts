from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Dict, List

import pandas as pd
import plotly.express as px
from plotly.offline import plot

from .config import FIGURES_DIR, OUTPUTS_DIR, PROCESSED_DIR, TABLES_DIR
from .utils import get_git_hash, utc_now_iso


TAB_ORDER = [
    "Overview",
    "Data",
    "Models",
    "Robustness",
    "Figures",
    "Limitations",
    "Reproduce",
]


def _table_html(df: pd.DataFrame, table_id: str) -> str:
    table = df.to_html(index=False, classes="report-table", table_id=table_id, border=0)
    return f"<div class='table-wrap'>{table}</div>"


def _img_to_data_uri(path: Path) -> str:
    binary = path.read_bytes()
    encoded = base64.b64encode(binary).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def _build_plotly_blocks(panel: pd.DataFrame, panel_results: pd.DataFrame) -> Dict[str, str]:
    blocks: Dict[str, str] = {}

    fig1 = px.line(
        panel.groupby(["country", "election_year"], as_index=False)["turnout"].mean(),
        x="election_year",
        y="turnout",
        color="country",
        markers=True,
        title="Average Turnout by Country and Election Year",
    )
    blocks["overview_plot"] = plot(fig1, output_type="div", include_plotlyjs="inline")

    fig2 = px.scatter(
        panel,
        x="unemp_rate",
        y="turnout",
        color="country",
        symbol="election_year",
        trendline="ols",
        title="Turnout and Unemployment (Pre-election)",
    )
    blocks["data_plot"] = plot(fig2, output_type="div", include_plotlyjs=False)

    model_b = panel_results[panel_results["model"] == "Model B"].copy()
    if model_b.empty:
        blocks["models_plot"] = "<p>No Model B coefficients available.</p>"
    else:
        fig3 = px.bar(
            model_b,
            x="term",
            y="coef",
            error_y=(model_b["ci_high_region_cluster"] - model_b["coef"]),
            error_y_minus=(model_b["coef"] - model_b["ci_low_region_cluster"]),
            title="Model B Coefficients with 95% CI",
        )
        blocks["models_plot"] = plot(fig3, output_type="div", include_plotlyjs=False)

    return blocks


def build_html_report() -> Path:
    output_path = OUTPUTS_DIR / "report.html"
    manifest_path = TABLES_DIR / "report_inputs_manifest.json"

    panel = pd.read_parquet(PROCESSED_DIR / "panel_master.parquet")
    panel_fe = pd.read_csv(TABLES_DIR / "panel_fe_results.csv")
    model_summary = pd.read_csv(TABLES_DIR / "model_comparison_summary.csv")
    cross = pd.read_csv(TABLES_DIR / "cross_section_results_by_year.csv")
    hetero = pd.read_csv(TABLES_DIR / "heterogeneity_results.csv")
    dq = pd.read_csv(TABLES_DIR / "data_quality_summary.csv")
    miss = pd.read_csv(TABLES_DIR / "missingness_by_variable_election_year.csv")
    coverage = pd.read_csv(TABLES_DIR / "coverage_by_country_year.csv")

    plotly_blocks = _build_plotly_blocks(panel, panel_fe)

    fig_paths = {
        "missingness": FIGURES_DIR / "missingness_heatmap.png",
        "distribution": FIGURES_DIR / "turnout_distribution_by_year.png",
        "scatter": FIGURES_DIR / "turnout_vs_key_covariates_scatter.png",
        "trend": FIGURES_DIR / "trend_turnout_by_country.png",
        "coef": FIGURES_DIR / "coefficient_plot_model_bc.png",
        "partial_unemp": FIGURES_DIR / "partial_relationship_unemployment.png",
        "partial_gdp": FIGURES_DIR / "partial_relationship_gdp_pps.png",
    }

    embedded_figures = {
        name: _img_to_data_uri(path) for name, path in fig_paths.items() if path.exists()
    }

    manifest = {
        "generated_at_utc": utc_now_iso(),
        "git_hash": get_git_hash(),
        "embedded_tables": [
            str(TABLES_DIR / "data_quality_summary.csv"),
            str(TABLES_DIR / "missingness_by_variable_election_year.csv"),
            str(TABLES_DIR / "coverage_by_country_year.csv"),
            str(TABLES_DIR / "panel_fe_results.csv"),
            str(TABLES_DIR / "model_comparison_summary.csv"),
            str(TABLES_DIR / "cross_section_results_by_year.csv"),
            str(TABLES_DIR / "heterogeneity_results.csv"),
        ],
        "embedded_figures": [str(v) for v in fig_paths.values() if v.exists()],
        "embedded_data": [str(PROCESSED_DIR / "panel_master.parquet")],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    tab_buttons_html = "".join(
        [
            (
                f'<button class="tab-btn {"active" if i == 0 else ""}" '
                f'data-tab="tab{i}">{name}</button>'
            )
            for i, name in enumerate(TAB_ORDER)
        ]
    )
    figure_grid_html = "".join([f'<img alt="{k}" src="{v}" />' for k, v in embedded_figures.items()])

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>EP Turnout and Socio-economics Report</title>
<style>
:root {{
  --ink: #1c1b22;
  --muted: #5c5968;
  --bg: #f6f4ef;
  --card: #ffffff;
  --accent: #0f6e8f;
  --accent-soft: #d9ecf2;
  --line: #d8d4c7;
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: linear-gradient(160deg, #f6f4ef 0%, #f0efe8 48%, #e8efe9 100%); color: var(--ink); font-family: 'Avenir Next', 'Gill Sans', 'Trebuchet MS', sans-serif; }}
header {{ position: fixed; top: 0; left: 0; right: 0; z-index: 20; background: rgba(255,255,255,0.92); backdrop-filter: blur(6px); border-bottom: 1px solid var(--line); padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; }}
header h1 {{ margin: 0; font-size: 18px; letter-spacing: 0.3px; }}
header .meta {{ color: var(--muted); font-size: 12px; text-align: right; }}
main {{ margin-top: 66px; height: calc(100vh - 66px); display: grid; grid-template-rows: auto 1fr; }}
.tab-buttons {{ display: flex; gap: 8px; padding: 10px 16px; border-bottom: 1px solid var(--line); background: #faf9f4; overflow-x: auto; }}
.tab-btn {{ border: 1px solid var(--line); background: #fff; color: var(--ink); padding: 7px 12px; border-radius: 999px; cursor: pointer; white-space: nowrap; font-weight: 600; }}
.tab-btn.active {{ background: var(--accent); color: white; border-color: var(--accent); }}
.tab-content {{ display: none; height: 100%; overflow: auto; padding: 18px; }}
.tab-content.active {{ display: block; }}
.panel {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(0,0,0,0.03); }}
.panel h2 {{ margin-top: 0; font-size: 18px; }}
.panel h3 {{ margin-bottom: 8px; }}
.table-wrap {{ overflow: auto; max-height: 480px; border: 1px solid var(--line); border-radius: 8px; }}
.report-table {{ border-collapse: collapse; width: 100%; font-size: 13px; }}
.report-table th, .report-table td {{ border-bottom: 1px solid #ebe8dd; padding: 7px 8px; text-align: left; }}
.report-table th {{ position: sticky; top: 0; background: #f7f5ef; cursor: pointer; }}
.search-box {{ width: 280px; max-width: 100%; margin-bottom: 8px; padding: 7px 9px; border: 1px solid var(--line); border-radius: 6px; }}
.img-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 12px; }}
.img-grid img {{ width: 100%; border: 1px solid var(--line); border-radius: 10px; background: white; }}
.callout {{ font-size: 14px; color: var(--muted); }}
code {{ background: #f0ede3; padding: 2px 4px; border-radius: 4px; }}
</style>
</head>
<body>
<header>
  <h1>EP Turnout and Local Socio-economic Conditions</h1>
  <div class="meta">
    <div>Run timestamp (UTC): {manifest['generated_at_utc']}</div>
    <div>Git hash: {manifest['git_hash']}</div>
  </div>
</header>
<main>
  <div class="tab-buttons">
    {tab_buttons_html}
  </div>

  <section id="tab0" class="tab-content active">
    <div class="panel">
      <h2>Overview</h2>
      <p class="callout">Scope: Italy and Poland EP constituencies, elections 2004/2009/2014/2019, with pre-election socio-economic covariates from Eurostat and region harmonization with documented fallback rules.</p>
      {plotly_blocks['overview_plot']}
    </div>
  </section>

  <section id="tab1" class="tab-content">
    <div class="panel"><h2>Data QA Summary</h2>{_table_html(dq, 'table_dq')}</div>
    <div class="panel"><h2>Missingness by Variable-Year</h2>{_table_html(miss, 'table_miss')}</div>
    <div class="panel"><h2>Coverage by Country-Year</h2>{_table_html(coverage, 'table_cov')}</div>
    <div class="panel"><h2>Interactive Data View</h2>{plotly_blocks['data_plot']}</div>
  </section>

  <section id="tab2" class="tab-content">
    <div class="panel"><h2>Panel FE Coefficients</h2>{_table_html(panel_fe, 'table_panel_fe')}</div>
    <div class="panel"><h2>Model Comparison</h2>{_table_html(model_summary, 'table_model_summary')}</div>
    <div class="panel"><h2>Interactive Coefficients</h2>{plotly_blocks['models_plot']}</div>
  </section>

  <section id="tab3" class="tab-content">
    <div class="panel"><h2>Cross-sectional Robustness by Election Year</h2>{_table_html(cross, 'table_cross')}</div>
    <div class="panel"><h2>Non-linearity: GDP Quadratic</h2>{_table_html(hetero, 'table_hetero')}</div>
  </section>

  <section id="tab4" class="tab-content">
    <div class="panel">
      <h2>Figures</h2>
      <div class="img-grid">
        {figure_grid_html}
      </div>
    </div>
  </section>

  <section id="tab5" class="tab-content">
    <div class="panel">
      <h2>Limitations</h2>
      <ul>
        <li>Observational design: coefficients are conditional associations, not causal effects.</li>
        <li>Constituency-to-NUTS harmonization requires fallback to higher-level geographies for some historical Poland cells.</li>
        <li>EP constituency boundaries are not identical to administrative NUTS units; covariates are aggregated approximations.</li>
        <li>Country coverage is limited to Italy and Poland due consistent constituency-level turnout availability and harmonizable regional covariates.</li>
      </ul>
    </div>
  </section>

  <section id="tab6" class="tab-content">
    <div class="panel">
      <h2>Reproduce</h2>
      <p>Run from repository root:</p>
      <pre><code>make pipeline
make models
make report
make report-pdf</code></pre>
      <p>Offline reruns are supported after first successful download because all raw sources are cached in <code>data/raw/</code>.</p>
      <p>Embedded inputs manifest: <code>outputs/tables/report_inputs_manifest.json</code>.</p>
    </div>
  </section>
</main>

<script>
const buttons = document.querySelectorAll('.tab-btn');
const tabs = document.querySelectorAll('.tab-content');
buttons.forEach(btn => {{
  btn.addEventListener('click', () => {{
    buttons.forEach(b => b.classList.remove('active'));
    tabs.forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(btn.dataset.tab).classList.add('active');
  }});
}});

function setupTable(table) {{
  const wrap = table.closest('.panel');
  const input = document.createElement('input');
  input.className = 'search-box';
  input.placeholder = 'Search table...';
  wrap.insertBefore(input, wrap.querySelector('.table-wrap'));

  input.addEventListener('input', () => {{
    const q = input.value.toLowerCase();
    table.querySelectorAll('tbody tr').forEach(row => {{
      const text = row.innerText.toLowerCase();
      row.style.display = text.includes(q) ? '' : 'none';
    }});
  }});

  table.querySelectorAll('th').forEach((th, idx) => {{
    let asc = true;
    th.addEventListener('click', () => {{
      const rows = Array.from(table.querySelectorAll('tbody tr'));
      rows.sort((a, b) => {{
        const av = a.children[idx]?.innerText ?? '';
        const bv = b.children[idx]?.innerText ?? '';
        const an = parseFloat(av.replace(/,/g, ''));
        const bn = parseFloat(bv.replace(/,/g, ''));
        if (!isNaN(an) && !isNaN(bn)) return asc ? an - bn : bn - an;
        return asc ? av.localeCompare(bv) : bv.localeCompare(av);
      }});
      const tbody = table.querySelector('tbody');
      rows.forEach(r => tbody.appendChild(r));
      asc = !asc;
    }});
  }});
}}

document.querySelectorAll('table.report-table').forEach(setupTable);
</script>
</body>
</html>
"""

    output_path.write_text(html, encoding="utf-8")
    return output_path
