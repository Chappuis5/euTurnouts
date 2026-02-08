from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"

OUTPUTS_DIR = BASE_DIR / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"

REPORT_DIR = BASE_DIR / "report"
REPORT_FIGURES_DIR = REPORT_DIR / "figures"
REPORT_TABLES_DIR = REPORT_DIR / "tables"

NOTEBOOKS_DIR = BASE_DIR / "notebooks"

ELECTION_YEARS: List[int] = [2004, 2009, 2014, 2019]

TURNOUT_URL = "https://europeangovernanceandpolitics.eui.eu/wp-content/plugins/rscas-epep/inc/data.csv"

RAW_FILES = {
    "turnout": RAW_DIR / "turnout_ep_subnational.csv",
    "unemployment": RAW_DIR / "eurostat_unemployment_nuts2.csv",
    "gdp_pps": RAW_DIR / "eurostat_gdp_pps_pc_nuts2.csv",
    "tertiary": RAW_DIR / "eurostat_education_tertiary_nuts2.csv",
    "pop_density": RAW_DIR / "eurostat_pop_density_nuts2.csv",
    "age_structure": RAW_DIR / "eurostat_age_structure_nuts2.csv",
}

EUROSTAT_DATASETS = {
    "unemployment": "lfst_r_lfu3rt",
    "gdp_pps": "nama_10r_2gdp",
    "tertiary": "edat_lfse_04",
    "pop_density": "demo_r_d3dens",
    "age_structure": "demo_r_pjanaggr3",
}

COUNTRIES_SCOPE = ["Italy", "Poland"]

# Constituency mapping to harmonized region IDs.
CONSTITUENCY_TO_REGION: Dict[str, str] = {
    # Italy
    "north-west": "IT_NORTH_WEST",
    "north-east": "IT_NORTH_EAST",
    "north east": "IT_NORTH_EAST",
    "central": "IT_CENTRAL",
    "southern": "IT_SOUTHERN",
    "islands": "IT_ISLANDS",
    # Poland
    "1 gdańsk": "PL_1_GDANSK",
    "2 bydgoszcz": "PL_2_BYDGOSZCZ",
    "3 olsztyn": "PL_3_OLSZTYN",
    "4 warsaw i": "PL_4_WARSAW_I",
    "5 warsaw ii": "PL_5_WARSAW_II",
    "6 łódź": "PL_6_LODZ",
    "7 poznań": "PL_7_POZNAN",
    "8 lublin": "PL_8_LUBLIN",
    "9 rzeszów subcarpathian": "PL_9_RZESZOW",
    "10 krakow": "PL_10_KRAKOW",
    "11 katowice silesian": "PL_11_KATOWICE",
    "12 wroclaw": "PL_12_WROCLAW",
    "13 gorzów wielkopolski": "PL_13_GORZOW",
}

REGION_COMPONENTS = {
    "IT_NORTH_WEST": {"country": "Italy", "kind": "prefix", "values": ["ITC"]},
    "IT_NORTH_EAST": {"country": "Italy", "kind": "prefix", "values": ["ITH"]},
    "IT_CENTRAL": {"country": "Italy", "kind": "prefix", "values": ["ITI"]},
    "IT_SOUTHERN": {"country": "Italy", "kind": "prefix", "values": ["ITF"]},
    "IT_ISLANDS": {"country": "Italy", "kind": "prefix", "values": ["ITG"]},
    "PL_1_GDANSK": {"country": "Poland", "kind": "codes", "values": ["PL63"]},
    "PL_2_BYDGOSZCZ": {"country": "Poland", "kind": "codes", "values": ["PL61"]},
    "PL_3_OLSZTYN": {"country": "Poland", "kind": "codes", "values": ["PL62", "PL84"]},
    "PL_4_WARSAW_I": {"country": "Poland", "kind": "codes", "values": ["PL91"]},
    "PL_5_WARSAW_II": {"country": "Poland", "kind": "codes", "values": ["PL92"]},
    "PL_6_LODZ": {"country": "Poland", "kind": "codes", "values": ["PL71"]},
    "PL_7_POZNAN": {"country": "Poland", "kind": "codes", "values": ["PL41"]},
    "PL_8_LUBLIN": {"country": "Poland", "kind": "codes", "values": ["PL81"]},
    "PL_9_RZESZOW": {"country": "Poland", "kind": "codes", "values": ["PL82"]},
    "PL_10_KRAKOW": {"country": "Poland", "kind": "codes", "values": ["PL21", "PL72"]},
    "PL_11_KATOWICE": {"country": "Poland", "kind": "codes", "values": ["PL22"]},
    "PL_12_WROCLAW": {"country": "Poland", "kind": "codes", "values": ["PL51", "PL52"]},
    "PL_13_GORZOW": {"country": "Poland", "kind": "codes", "values": ["PL42", "PL43"]},
}

REGION_LABELS = {
    "IT_NORTH_WEST": "Italy - North-West",
    "IT_NORTH_EAST": "Italy - North-East",
    "IT_CENTRAL": "Italy - Central",
    "IT_SOUTHERN": "Italy - Southern",
    "IT_ISLANDS": "Italy - Islands",
    "PL_1_GDANSK": "Poland - District 1 (Gdansk)",
    "PL_2_BYDGOSZCZ": "Poland - District 2 (Bydgoszcz)",
    "PL_3_OLSZTYN": "Poland - District 3 (Olsztyn)",
    "PL_4_WARSAW_I": "Poland - District 4 (Warsaw I)",
    "PL_5_WARSAW_II": "Poland - District 5 (Warsaw II)",
    "PL_6_LODZ": "Poland - District 6 (Lodz)",
    "PL_7_POZNAN": "Poland - District 7 (Poznan)",
    "PL_8_LUBLIN": "Poland - District 8 (Lublin)",
    "PL_9_RZESZOW": "Poland - District 9 (Rzeszow)",
    "PL_10_KRAKOW": "Poland - District 10 (Krakow)",
    "PL_11_KATOWICE": "Poland - District 11 (Katowice)",
    "PL_12_WROCLAW": "Poland - District 12 (Wroclaw)",
    "PL_13_GORZOW": "Poland - District 13 (Gorzow)",
}

# Fallback used for historical NUTS vintages where PL91/PL92 are unavailable.
GEO_FALLBACK = {
    "PL91": "PL9",
    "PL92": "PL9",
}

OUTCOME_COL = "turnout"
COVARIATE_COLS = [
    "unemp_rate",
    "gdp_pc_pps",
    "tertiary_share",
    "pop_density",
    "share_65plus",
]

Z_COVARIATE_COLS = [f"z_{c}" for c in COVARIATE_COLS]


@dataclass(frozen=True)
class RunConfig:
    force_download: bool = False


def ensure_directories() -> None:
    for path in [
        RAW_DIR,
        INTERIM_DIR,
        PROCESSED_DIR,
        FIGURES_DIR,
        TABLES_DIR,
        REPORT_FIGURES_DIR,
        REPORT_TABLES_DIR,
        NOTEBOOKS_DIR,
    ]:
        path.mkdir(parents=True, exist_ok=True)
