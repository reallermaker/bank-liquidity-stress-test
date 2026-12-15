"""Hypothetical depositor outflows, without claiming a regulatory LCR."""
from __future__ import annotations

import pandas as pd


def scenarios(bank: pd.DataFrame, runoff_rates: tuple[float, ...] = (.05, .10, .20)) -> pd.DataFrame:
    needed = {"bank_id", "bank_name", "report_date", "published_at", "source_url", "cash", "deposits"}
    if not needed.issubset(bank):
        raise ValueError(f"Missing fields: {sorted(needed - set(bank))}")
    data = bank.copy()
    if data[list(needed)].isna().any().any() or (data[["cash", "deposits"]] < 0).any().any() or (data.deposits == 0).any():
        raise ValueError("Cash and customer deposits must be nonnegative; deposits must be positive")
    if data.duplicated(["bank_id", "report_date"]).any():
        raise ValueError("Duplicate bank-period observations")
    if not runoff_rates or any(not (0 < rate <= 1) for rate in runoff_rates):
        raise ValueError("Scenario outflow rates must be in (0,1]")
    result = []
    for rate in runoff_rates:
        p = data[["bank_id", "bank_name", "report_date", "published_at", "source_url"]].copy()
        p["runoff_fraction"] = rate
        p["cash"] = data.cash
        p["customer_deposits"] = data.deposits
        p["hypothetical_outflow"] = rate * data.deposits
        p["cash_after_outflow"] = data.cash - p.hypothetical_outflow
        p["cash_shortfall"] = (-p.cash_after_outflow).clip(lower=0)
        p["cash_coverage"] = data.cash / p.hypothetical_outflow
        result.append(p)
    return pd.concat(result, ignore_index=True)
