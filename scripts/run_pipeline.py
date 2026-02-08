from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import PROCESSED_DIR
from src.ingest import ensure_raw_data
from src.pipeline import build_master_panel
from src.utils import env_flag


def main() -> None:
    force_download = env_flag("FORCE_DOWNLOAD", default=False)
    ensure_raw_data(force_download=force_download)
    panel = build_master_panel()
    print(
        "Pipeline completed. "
        f"Rows: {len(panel)}, columns: {len(panel.columns)}, output: {PROCESSED_DIR / 'panel_master.parquet'}"
    )


if __name__ == "__main__":
    main()
