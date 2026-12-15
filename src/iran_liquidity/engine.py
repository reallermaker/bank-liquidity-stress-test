"""Deterministic daily cash ledger and optional fire sales; no regulatory claims."""
from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy

import pandas as pd

from .balance import BalanceSheet


@dataclass(frozen=True)
class Scenario:
    name: str
    cumulative_runoff: float
    collection_fraction: float
    funding_fraction: float
    extra_haircut: float
    price_impact: float = .10

    def validate(self) -> None:
        if any(not 0 <= v <= 1 for v in (self.cumulative_runoff, self.collection_fraction,
                                           self.funding_fraction, self.extra_haircut, self.price_impact)):
            raise ValueError("Scenario fractions must lie in [0,1]")


def sell_for_cash(state: BalanceSheet, need: float, scenario: Scenario) -> tuple[float, float, float]:
    """Sell only unencumbered inventory, at most daily market capacity; return proceeds, book, loss."""
    proceeds = book_sold = loss = 0.0
    for asset in sorted(state.saleable, key=lambda x: (x.base_haircut, -x.daily_capacity)):
        if need - proceeds <= 1e-8:
            break
        sold_before = asset.initial_book - asset.book
        haircut = min(.99, asset.base_haircut + scenario.extra_haircut +
                      scenario.price_impact * sold_before / max(asset.initial_book, 1e-12))
        book = min(max(0., asset.book - asset.encumbered), asset.initial_book * asset.daily_capacity,
                   (need - proceeds) / (1 - haircut))
        asset.book -= book
        cash = book * (1 - haircut)
        state.cash += cash
        state.equity -= book - cash
        proceeds += cash
        book_sold += book
        loss += book - cash
    state.validate()
    return proceeds, book_sold, loss


def simulate(initial: BalanceSheet, scenario: Scenario, days: int, *, fire_sales: bool = True) -> pd.DataFrame:
    """Pay each day's demand once. Unmet demand remains a liability and ends survival."""
    scenario.validate()
    if days <= 0:
        raise ValueError("days must be positive")
    state = deepcopy(initial)
    state.validate()
    original_deposits, original_receivables = state.deposits, state.receivables
    funding_left = original_deposits * scenario.funding_fraction
    rows = []
    for day in range(1, days + 1):
        demand = min(state.deposits, original_deposits * scenario.cumulative_runoff / days)
        collection = min(state.receivables, original_receivables * scenario.collection_fraction / days)
        state.receivables -= collection
        state.cash += collection
        draw = min(funding_left, max(0., demand - state.cash))
        state.cash += draw
        state.other_liabilities += draw
        funding_left -= draw
        sale_cash = book_sold = sale_loss = 0.
        if fire_sales and state.cash < demand:
            sale_cash, book_sold, sale_loss = sell_for_cash(state, demand - state.cash, scenario)
        paid = min(demand, state.cash)
        state.cash -= paid
        state.deposits -= paid
        unmet = demand - paid
        state.validate()
        rows.append(dict(day=day, demand=demand, paid=paid, unmet=unmet,
                         collection=collection, funding_draw=draw, sale_proceeds=sale_cash,
                         book_sold=book_sold, sale_loss=sale_loss, cash=state.cash,
                         deposits=state.deposits, equity=state.equity,
                         assets=state.assets, balance_error=state.assets-state.liabilities_and_equity,
                         cumulative_gap=sum(r["collection"]+r["funding_draw"]+r["sale_proceeds"]-r["demand"] for r in rows)
                         + collection + draw + sale_cash - demand))
        if unmet > 1e-6:
            break
    return pd.DataFrame(rows)


def reverse_runoff(initial: BalanceSheet, template: Scenario, days: int, *, tol: float = 1e-5) -> float | None:
    """Smallest cumulative fraction triggering unpaid demand, by monotone bisection."""
    from dataclasses import replace

    def fails(rate: float) -> bool:
        run = simulate(initial, replace(template, cumulative_runoff=rate), days)
        return bool((run.unmet > 1e-6).any())

    if not fails(1.):
        return None
    low, high = 0., 1.
    while high - low > tol:
        middle = (low + high) / 2
        if fails(middle):
            high = middle
        else:
            low = middle
    return high
