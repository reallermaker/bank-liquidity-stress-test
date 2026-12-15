"""Conditional scenario uncertainty and constrained asset reallocation."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from .balance import BalanceSheet
from .engine import Scenario, simulate


def monte_carlo(initial: BalanceSheet, template: Scenario, days: int, *, draws: int = 200,
                seed: int = 1405, runoff_multiplier: tuple[float, float] = (.8, 1.2),
                haircut_delta: tuple[float, float] = (0., .05)) -> pd.DataFrame:
    """Uniform parameter uncertainty, not estimated probabilities of real bank crises."""
    if draws < 1 or not 0 <= runoff_multiplier[0] <= runoff_multiplier[1] or not 0 <= haircut_delta[0] <= haircut_delta[1]:
        raise ValueError("Invalid simulation bounds")
    rng = np.random.default_rng(seed)
    rows = []
    for run_id in range(draws):
        rate = min(1., template.cumulative_runoff * rng.uniform(*runoff_multiplier))
        haircut = min(1., template.extra_haircut + rng.uniform(*haircut_delta))
        path = simulate(initial, replace(template, cumulative_runoff=rate, extra_haircut=haircut), days)
        failed = path.loc[path.unmet > 1e-6, "day"]
        rows.append(dict(run_id=run_id, runoff=rate, haircut=haircut,
                         first_unmet_day=int(failed.iloc[0]) if len(failed) else np.nan,
                         unmet_total=float(path.unmet.sum()), sale_loss=float(path.sale_loss.sum()),
                         survival_days=int(path.day.max()) if len(failed) else days))
    return pd.DataFrame(rows)


def optimize_buffer(initial: BalanceSheet, *, target_cash: float,
                    max_reallocation: float, cash_yield: float = 0.,
                    loan_yield: float = .12, minimum_yield: float = .05) -> dict:
    """Move a restricted quantity of residual assets to cash at minimum yield sacrifice.

    One-period static linear program; no claimed optimizer of a real bank's ALM.
    """
    initial.validate()
    if min(target_cash, max_reallocation, cash_yield, loan_yield, minimum_yield) < 0:
        raise ValueError("Negative optimization assumption")
    # x is asset transfer from the unclassified residual to cash.
    available = min(initial.other_assets, max_reallocation)
    # Feasibility of a stylized weighted yield: cash and residual assets only.
    base_income = cash_yield * initial.cash + loan_yield * initial.other_assets
    required = minimum_yield * (initial.cash + initial.other_assets)
    if max(0., target_cash - initial.cash) > available:
        return {"feasible": False, "reason": "Required transfer exceeds eligible residual assets or limit"}
    result = linprog([loan_yield - cash_yield], A_ub=[[loan_yield - cash_yield]],
                     b_ub=[base_income - required], bounds=[(max(0., target_cash - initial.cash), available)],
                     method="highs")
    if not result.success:
        return {"feasible": False, "reason": result.message}
    moved = float(result.x[0])
    return {"feasible": True, "transferred": moved, "cash_after": initial.cash + moved,
            "illustrative_income_before": base_income,
            "illustrative_income_after": base_income - (loan_yield - cash_yield) * moved}
