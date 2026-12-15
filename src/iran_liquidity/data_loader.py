"""Read cited CODAL transcription or user-supplied spreadsheet; no silent imputation."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


REQUIRED = {"bank_id", "bank_name", "report_date", "published_at", "source_url",
            "assets", "equity", "deposits", "cash"}


def load_disclosures(path: str | Path, observed_through: str) -> pd.DataFrame:
    source = Path(path)
    if source.suffix.lower() == ".csv":
        data = pd.read_csv(source)
    elif source.suffix.lower() in {".xlsx", ".xlsm"}:
        data = pd.read_excel(source)
    else:
        raise ValueError("Use CSV or XLSX with the documented schema")
    if not REQUIRED.issubset(data):
        raise ValueError(f"Missing disclosure columns: {sorted(REQUIRED - set(data))}")
    if data[list(REQUIRED)].isna().any().any() or data.duplicated(["bank_id", "report_date"]).any():
        raise ValueError("Missing source values or duplicate bank-period")
    report, publication, cut = (pd.to_datetime(v, errors="raise") for v in
                                (data.report_date, data.published_at, observed_through))
    if (report > publication).any() or (publication > cut).any():
        raise ValueError("Report is not available as of the selected observation date")
    for field in ("assets", "equity", "deposits", "cash"):
        data[field] = pd.to_numeric(data[field], errors="raise")
    if (data[["assets", "deposits", "cash"]] < 0).any().any() or (data.cash > data.assets).any():
        raise ValueError("Invalid reported accounting amounts")
    return data
