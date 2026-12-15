"""Financial invariants on small invented fixtures, never empirical bank observations."""
import pytest

from iran_liquidity.balance import BalanceSheet, SaleableAsset, from_disclosure
from iran_liquidity.engine import Scenario, simulate, sell_for_cash, reverse_runoff
from iran_liquidity.basel import lcr_proxy, nsfr_proxy
from iran_liquidity.analysis import monte_carlo, optimize_buffer


@pytest.fixture
def state():
    # Assets 10+20+70=100; liabilities 80+10+10=100.
    return BalanceSheet(10, 20, 60, 80, 10, 10,
                        [SaleableAsset("bond", 10, .10, 1)])


def case(rate=.25, haircut=0.):
    return Scenario("test", rate, 0., 0., haircut, 0.)


def test_rejects_unbalanced():
    with pytest.raises(ValueError, match="Assets differ"):
        BalanceSheet(1, 0, 0, 2, 0, 0, []).validate()


def test_disclosure_reconciles_without_inventing_total():
    row = {"assets": 100, "cash": 10, "deposits": 80, "equity": 10}
    s = from_disclosure(row, .10)
    assert s.assets == pytest.approx(100)
    assert s.liabilities_and_equity == pytest.approx(100)


def test_runoff_paid_once_and_accounting_balances(state):
    path = simulate(state, case(.10), 7)
    assert path.paid.sum() == pytest.approx(8)
    assert path.deposits.iloc[-1] == pytest.approx(72)
    assert path.balance_error.abs().max() < 1e-8
    assert path.unmet.sum() == 0


def test_zero_shock_preserves_cash_and_deposits(state):
    path = simulate(state, case(0.), 30)
    assert (path.cash == 10).all()
    assert (path.deposits == 80).all()


def test_sale_haircut_reduces_equity_and_inventory(state):
    cash, sold, loss = sell_for_cash(state, 4.5, case(.5))
    assert cash == pytest.approx(4.5)
    assert sold == pytest.approx(5.)
    assert loss == pytest.approx(.5)
    assert state.equity == pytest.approx(9.5)
    state.validate()


def test_sale_cannot_reuse_inventory(state):
    sell_for_cash(state, 100., case(.5))
    assert state.saleable[0].book == 0
    assert sell_for_cash(state, 100., case(.5))[0] == 0


def test_encumbrance_and_capacity_bound_sale(state):
    state.saleable[0].encumbered = 5
    state.saleable[0].daily_capacity = .2
    _, sold, _ = sell_for_cash(state, 100., case())
    assert sold == pytest.approx(2)
    assert state.saleable[0].book >= 5


def test_unmet_demand_ends_survival_without_overpaying(state):
    path = simulate(state, case(1.), 2, fire_sales=False)
    assert path.day.max() == 1
    assert path.unmet.iloc[-1] == pytest.approx(30)
    assert path.paid.sum() == 10
    assert path.deposits.iloc[-1] == pytest.approx(70)


def test_reverse_threshold_without_selling(state):
    state.saleable.clear()
    state.other_assets += 10
    threshold = reverse_runoff(state, case(), 7)
    assert threshold == pytest.approx(.125, abs=1e-4)


def test_monte_carlo_is_conditional_and_reproducible(state):
    a = monte_carlo(state, case(), 7, draws=5, seed=4)
    b = monte_carlo(state, case(), 7, draws=5, seed=4)
    assert a.equals(b)
    assert len(a) == 5


def test_optimization_feasible_and_infeasible(state):
    result = optimize_buffer(state, target_cash=15, max_reallocation=5)
    assert result["feasible"] and result["transferred"] == pytest.approx(5)
    assert result["illustrative_income_after"] < result["illustrative_income_before"]
    assert not optimize_buffer(state, target_cash=50, max_reallocation=5)["feasible"]


def test_simplified_basel_helpers_on_classified_fixture():
    assert lcr_proxy(100, 0, 0, 100, 100) == pytest.approx(4)
    assert nsfr_proxy({"equity": (100, 1.)}, {"long_loan": (100, .85)}) == pytest.approx(1/.85)
    with pytest.raises(ValueError):
        nsfr_proxy({}, {"long_loan": (100, .85)})
