from __future__ import annotations

from pathlib import Path

import eurostat

from .config import EUROSTAT_DATASETS, RAW_FILES, TURNOUT_URL, ensure_directories
from .utils import download_file


def _ensure_turnout_raw(force_download: bool) -> Path:
    destination = RAW_FILES["turnout"]
    if destination.exists() and not force_download:
        return destination
    try:
        download_file(TURNOUT_URL, destination, force=force_download)
    except Exception as exc:
        if destination.exists():
            return destination
        raise RuntimeError(
            "Unable to obtain turnout source file. "
            f"Expected cache at {destination}. Error: {exc}"
        ) from exc
    return destination


def _ensure_eurostat_raw(dataset_key: str, force_download: bool) -> Path:
    destination = RAW_FILES[dataset_key]
    code = EUROSTAT_DATASETS[dataset_key]
    if destination.exists() and not force_download:
        return destination

    try:
        df = eurostat.get_data_df(code)
        destination.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(destination, index=False)
    except Exception as exc:
        if destination.exists():
            return destination
        raise RuntimeError(
            "Unable to download Eurostat dataset "
            f"{code}. Expected cache at {destination}. Error: {exc}"
        ) from exc

    return destination


def ensure_raw_data(force_download: bool = False) -> dict[str, Path]:
    ensure_directories()
    paths: dict[str, Path] = {}

    paths["turnout"] = _ensure_turnout_raw(force_download)
    for key in ["unemployment", "gdp_pps", "tertiary", "pop_density", "age_structure"]:
        paths[key] = _ensure_eurostat_raw(key, force_download)

    return paths
