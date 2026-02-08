from __future__ import annotations

import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd


def env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def download_file(url: str, destination: Path, force: bool = False) -> None:
    if destination.exists() and not force:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["curl", "-L", "--fail", "--silent", "--show-error", "-o", str(destination), url]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Download failed for {url}: {result.stderr.strip()}")


def get_git_hash() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    )
    if result.returncode != 0:
        return "unknown"
    return result.stdout.strip()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def year_columns(df: pd.DataFrame) -> List[str]:
    return [c for c in df.columns if re.fullmatch(r"\d{4}", str(c))]


def melt_years(df: pd.DataFrame, value_name: str) -> pd.DataFrame:
    y_cols = year_columns(df)
    id_cols = [c for c in df.columns if c not in y_cols]
    long_df = df.melt(id_vars=id_cols, value_vars=y_cols, var_name="year", value_name=value_name)
    long_df["year"] = long_df["year"].astype(int)
    long_df[value_name] = pd.to_numeric(long_df[value_name], errors="coerce")
    return long_df


def normalize_constituency(name: str) -> str:
    cleaned = str(name).replace("\xa0", " ").strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def normalize_country(name: str) -> str:
    return re.sub(r"\s+", " ", str(name).strip())


def weighted_mean(values: Iterable[float], weights: Iterable[float]) -> float:
    v = np.array(list(values), dtype=float)
    w = np.array(list(weights), dtype=float)
    mask = np.isfinite(v)
    if mask.sum() == 0:
        return np.nan
    v = v[mask]
    w = w[mask]
    valid_w = np.isfinite(w) & (w > 0)
    if valid_w.sum() == 0:
        return float(np.nanmean(v))
    return float(np.average(v[valid_w], weights=w[valid_w]))


def build_lookup(df: pd.DataFrame, value_col: str) -> Dict[Tuple[str, int], float]:
    keep = df[["geo", "year", value_col]].copy()
    keep[value_col] = pd.to_numeric(keep[value_col], errors="coerce")
    keep = keep.dropna(subset=[value_col])
    agg = keep.groupby(["geo", "year"], as_index=False)[value_col].mean()
    return {
        (row.geo, int(row.year)): float(getattr(row, value_col))
        for row in agg.itertuples(index=False)
    }


def choose_geo_value(
    lookup: Dict[Tuple[str, int], float],
    geo: str,
    year: int,
    fallback_map: Optional[Dict[str, str]] = None,
) -> Tuple[float, str]:
    fallback_map = fallback_map or {}
    candidates: List[str] = [geo]
    if geo in fallback_map:
        candidates.append(fallback_map[geo])
    if len(geo) >= 3:
        candidates.append(geo[:3])
    candidates.append(geo[:2])

    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        value = lookup.get((candidate, int(year)))
        if value is not None and np.isfinite(value):
            return float(value), candidate
    return np.nan, ""


def make_parent_geo(code: str) -> str:
    if len(code) <= 2:
        return code
    if len(code) == 3:
        return code[:2]
    return code[:3]
