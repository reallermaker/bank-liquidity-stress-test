"""Accounting state. Amounts are million IRR; synthetic buckets are flagged upstream."""
from __future__ import annotations

from dataclasses import dataclass, field
from math import isfinite


@dataclass
class SaleableAsset:
    name: str
    book: float
    base_haircut: float
    daily_capacity: float
    encumbered: float = 0.0
    initial_book: float = field(init=False)

    def __post_init__(self) -> None:
        self.initial_book = self.book
        if any(not isfinite(v) for v in (self.book, self.base_haircut, self.daily_capacity, self.encumbered)):
            raise ValueError("Non-finite asset")
        if self.book < 0 or not 0 <= self.base_haircut < 1 or not 0 <= self.daily_capacity <= 1 or not 0 <= self.encumbered <= self.book:
            raise ValueError("Invalid asset or sale constraints")


@dataclass
class BalanceSheet:
    cash: float
    receivables: float
    other_assets: float
    deposits: float
    other_liabilities: float
    equity: float
    saleable: list[SaleableAsset]

    @property
    def assets(self) -> float:
        return self.cash + self.receivables + self.other_assets + sum(a.book for a in self.saleable)

    @property
    def liabilities_and_equity(self) -> float:
        return self.deposits + self.other_liabilities + self.equity

    def validate(self) -> None:
        values = [self.cash, self.receivables, self.other_assets, self.deposits, self.other_liabilities, self.equity]
        if any(not isfinite(v) for v in values) or any(v < -1e-5 for v in values[:5]):
            raise ValueError("Invalid balance sheet balance")
        if abs(self.assets - self.liabilities_and_equity) > max(1e-4, self.assets * 1e-10):
            raise ValueError("Assets differ from liabilities plus equity")
        for a in self.saleable:
            if a.book < -1e-5 or a.encumbered > a.book + 1e-5:
                raise ValueError("Invalid asset inventory")


def from_disclosure(row: dict, marketable_share: float, receivable_share: float = .02) -> BalanceSheet:
    """Carve explicitly hypothetical asset sleeves out of disclosed residual assets."""
    assets, cash, deposits, equity = (float(row[k]) for k in ("assets", "cash", "deposits", "equity"))
    residual = assets - cash
    if not 0 <= marketable_share <= .5 or not 0 <= receivable_share <= .5:
        raise ValueError("Invalid assumed asset shares")
    marketable, receivables = residual * marketable_share, residual * receivable_share
    state = BalanceSheet(cash, receivables, residual - marketable - receivables,
                         deposits, assets - deposits - equity, equity,
                         [SaleableAsset("assumed_government_sleeve", marketable * .7, .02, .20),
                          SaleableAsset("assumed_corporate_sleeve", marketable * .3, .10, .10)])
    state.validate()
    return state
