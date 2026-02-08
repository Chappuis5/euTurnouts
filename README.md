# EP Turnout and Socio-economics (Reproducible Research Repo)

This repository builds a reproducible, cached pipeline to study the relationship between **local socio-economic conditions** and **turnout in European Parliament elections**.

## Problematic / Research Question
Main question: **How do local socio-economic conditions relate to turnout in European Parliament elections across regions and over time?**

## Research Design
- Unit of analysis: **EP electoral constituencies** (Italy and Poland), harmonized as stable `region_id` units.
- Time: election years **2004, 2009, 2014, 2019**.
- Outcome: turnout percentage (`turnout = votes_total / eligible_voters * 100`).
- Covariates: pre-election (`t-1`) regional socio-economic indicators, aggregated from Eurostat NUTS2.

### Identification strategy (observational)
- Cross-sectional regressions by election year.
- Panel FE with region FE + election FE.
- Panel FE with region FE + country×election FE.
- Standardized-coefficient model for relative magnitude comparison.
- Clustered SE by region; two-way clustering (region + country) is attempted and reported when feasible.

No causal claims are made; results are interpreted as conditional associations.

## Geographic Scope and Why
A fully harmonized EU-wide NUTS-level turnout panel is not available in one official source. This repo therefore uses a consistent subset with constituency-level EP turnout:
- **Italy** (5 constituencies)
- **Poland** (13 constituencies)

Total panel size after harmonization: **72 observations** (18 regions × 4 election years).

## Repository Structure

```
.
├── README.md
├── Makefile
├── requirements.txt
├── environment.yml
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
├── outputs/
│   ├── figures/
│   └── tables/
├── notebooks/
│   └── 01_report.ipynb
├── report/
│   ├── report.tex
│   ├── references.bib
│   ├── figures/
│   └── tables/
├── scripts/
│   ├── run_pipeline.py
│   ├── run_models.py
│   └── build_latex_tables.py
└── src/
    ├── __init__.py
    ├── config.py
    ├── ingest.py
    ├── pipeline.py
    ├── models.py
    ├── viz.py
    ├── report_html.py
    └── utils.py
```

## Data Sources (with links, codes, local raw filenames)

### Turnout
1. EP Election Results at Constituency Level, 1979–2019 (EUI EGPP)
- Provider: European University Institute (EGPP)
- Type: constituency-level EP election dataset (compiled from official national sources)
- Link: <https://europeangovernanceandpolitics.eui.eu/project/ep-election-results-at-constituency-level/>
- Local raw file: `data/raw/turnout_ep_subnational.csv`

### Eurostat covariates
2. Unemployment rates by educational attainment level and NUTS 2 region
- Provider: Eurostat
- Dataset code: `lfst_r_lfu3rt`
- Link: <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfst_r_lfu3rt>
- Local raw file: `data/raw/eurostat_unemployment_nuts2.csv`

3. Gross domestic product at current market prices by NUTS 2 region
- Provider: Eurostat
- Dataset code: `nama_10r_2gdp`
- Link: <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10r_2gdp>
- Local raw file: `data/raw/eurostat_gdp_pps_pc_nuts2.csv`

4. Population in private households by educational attainment level and NUTS 2 region
- Provider: Eurostat
- Dataset code: `edat_lfse_04`
- Link: <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/edat_lfse_04>
- Local raw file: `data/raw/eurostat_education_tertiary_nuts2.csv`

5. Population density by NUTS 3 region (used as density proxy with NUTS fallback)
- Provider: Eurostat
- Dataset code: `demo_r_d3dens`
- Link: <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_d3dens>
- Local raw file: `data/raw/eurostat_pop_density_nuts2.csv`

6. Population by broad age groups and NUTS geography
- Provider: Eurostat
- Dataset code: `demo_r_pjanaggr3`
- Link: <https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_r_pjanaggr3>
- Local raw file: `data/raw/eurostat_age_structure_nuts2.csv`

## Pipeline Methodology

### 1) Ingestion and caching
`src/ingest.py`:
- Downloads all required sources to `data/raw/`.
- Skips download if file exists.
- Honors `FORCE_DOWNLOAD=1` to refresh raw files.
- Fails loudly if raw file is missing and download cannot be completed.

### 2) Harmonization and panel construction
`src/pipeline.py`:
- Computes constituency-year turnout from party-level raw turnout table.
- Harmonizes constituency names to stable `region_id`.
- Aggregates Eurostat NUTS2 indicators to constituency components using population weights.
- Uses deterministic geographic fallback hierarchy for historical NUTS-vintage gaps.
- Creates:
  - `data/processed/panel_master.parquet`
  - `data/processed/panel_master.csv`
  - `data/processed/cross_section_master.parquet`

### 3) QA artifacts
Tables in `outputs/tables/`:
- `data_quality_summary.csv`
- `missingness_by_variable_election_year.csv`
- `coverage_by_country_year.csv`

Figures in `outputs/figures/`:
- `missingness_heatmap.png`
- `turnout_distribution_by_year.png`
- `turnout_vs_key_covariates_scatter.png`
- `trend_turnout_by_country.png`

## Econometric Models
`src/models.py` implements:
- **Model A (panel FE)**
  - `turnout ~ covariates + region_FE + election_FE`
- **Model B (national shocks absorbed)**
  - `turnout ~ covariates + region_FE + country×election_FE`
- **Model C (standardized coefficients)**
  - `turnout ~ z(covariates) + region_FE + country×election_FE`

Robustness:
- Cross-sectional by election year: `turnout ~ covariates + country_FE`
- Nonlinearity: GDP quadratic term in FE specification

Output tables:
- `outputs/tables/panel_fe_results.csv`
- `outputs/tables/model_comparison_summary.csv`
- `outputs/tables/cross_section_results_by_year.csv`
- `outputs/tables/heterogeneity_results.csv`

Output figures include:
- `outputs/figures/coefficient_plot_model_bc.png`
- `outputs/figures/partial_relationship_unemployment.png`
- `outputs/figures/partial_relationship_gdp_pps.png`

## Standalone HTML report
`src/report_html.py` builds:
- `outputs/report.html` (single-file, no external assets)

Features:
- Tabbed UI: Overview | Data | Models | Robustness | Figures | Limitations | Reproduce
- Fixed header with UTC timestamp + git hash
- Interactive Plotly charts with inline JS
- Searchable and sortable tables (inline JS)
- Embedded input manifest:
  - `outputs/tables/report_inputs_manifest.json`

## LaTeX PDF report
`report/report.tex` + `report/references.bib` + `scripts/build_latex_tables.py` produce:
- `report/report.pdf` (current run: 7 pages)

LaTeX table sources are generated into `report/tables/`, and selected figures are copied into `report/figures/` during `make report-pdf`.

## How to Run
From repo root:

```bash
make pipeline
make models
make report      # alias of make models; generates outputs/report.html
make report-pdf  # builds report/report.pdf
```

## Determinism and Offline Behavior
- First successful run caches all required raw sources under `data/raw/`.
- Subsequent runs work offline from cached raw files.
- If cached raw files are absent and network download fails, scripts raise explicit errors.

## Key Results from Current Run
Using `outputs/tables/panel_fe_results.csv` and `outputs/tables/model_comparison_summary.csv`:

- Panel dimensions: **72 observations**, **18 regions**, **2 countries**, **4 election years**.
- Model fit:
  - Model A: `R^2 = 0.959`
  - Model B: `R^2 = 0.995`
  - Model C: `R^2 = 0.995`
- Model B (region-clustered SE) key coefficients:
  - `unemp_rate`: `0.158` (p = `0.411`)
  - `gdp_pc_pps`: `-0.132` (p = `0.341`)
  - `tertiary_share`: `0.112` (p = `0.507`)
  - `pop_density`: `0.0108` (p = `0.071`)
  - `share_65plus`: `-0.153` (p = `0.863`)
- GDP nonlinearity robustness (quadratic model):
  - `gdp_pc_pps`: `0.511` (p = `0.015`)
  - `I(gdp_pc_pps^2)`: `-0.00228` (p = `0.003`)

## Limitations
- Coverage restricted to Italy and Poland due consistent constituency-level turnout availability and harmonization feasibility.
- Constituency boundaries are not identical to administrative NUTS units.
- Historical regional coding requires fallback for some older cells.
- Observational design only: findings are conditional associations, not causal effects.
