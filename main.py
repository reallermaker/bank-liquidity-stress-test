"""Calculate cash-only scenarios from cited Iranian bank statements."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from iran_liquidity.stress import scenarios

ROOT = Path(__file__).resolve().parent


def main() -> None:
    data = pd.read_csv(ROOT / "data/iran_bank_statements.csv")
    result = scenarios(data)
    out = ROOT / "reports"
    (out / "figures").mkdir(parents=True, exist_ok=True)
    result.to_csv(out / "scenario_results.csv", index=False)
    subset = result.pivot(index="bank_id", columns="runoff_fraction", values="cash_coverage")
    fig, ax = plt.subplots(figsize=(7.5, 3.5), dpi=160)
    subset.plot.bar(ax=ax, color=["#264e70", "#488b85", "#d79546"])
    ax.axhline(1, color="black", linestyle="--", linewidth=1, label="Cash equals outflow")
    ax.set(xlabel="Bank symbol", ylabel="Cash / hypothetical outflow", title="Iranian banks: illustrative cash-only deposit stress")
    ax.legend(title="Withdrawal fraction", fontsize=8)
    fig.tight_layout(); fig.savefig(out / "figures/cash_coverage.svg", format="svg"); plt.close(fig)
    print(result[["bank_id", "runoff_fraction", "cash_coverage", "cash_shortfall"]].to_string(index=False))


if __name__ == "__main__":
    main()
