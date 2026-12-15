import pandas as pd
import pytest

from iran_liquidity.stress import scenarios


def test_cash_shortfall_and_coverage():
    bank = pd.DataFrame([dict(bank_id="A", bank_name="A", report_date="2024-01-01", published_at="2024-02-01", source_url="https://example.org", cash=10, deposits=100)])
    result = scenarios(bank, (.05, .20))
    assert result.cash_coverage.tolist() == [2, .5]
    assert result.cash_shortfall.tolist() == [0, 10]


def test_invalid_rate_is_rejected():
    bank = pd.DataFrame([dict(bank_id="A", bank_name="A", report_date="2024-01-01", published_at="2024-02-01", source_url="https://example.org", cash=10, deposits=100)])
    with pytest.raises(ValueError):
        scenarios(bank, (1.2,))
