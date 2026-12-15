"""Calculate cash-only scenarios from cited Iranian bank statements."""
from pathlib import Path
import argparse
import json
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from iran_liquidity.stress import scenarios
from iran_liquidity.balance import from_disclosure
from iran_liquidity.engine import Scenario, simulate, reverse_runoff
from iran_liquidity.analysis import monte_carlo, optimize_buffer
from iran_liquidity.data_loader import load_disclosures

ROOT = Path(__file__).resolve().parent


def main() -> None:
    parser = argparse.ArgumentParser(description="Iranian bank liquidity research scenarios")
    parser.add_argument("command", nargs="?", choices=["cash-only", "engine"], default="cash-only")
    parser.add_argument("--observed-through", default=date.today().isoformat())
    args = parser.parse_args()
    data = load_disclosures(ROOT / "data/iran_bank_statements.csv", args.observed_through)
    if args.command == "engine":
        run_engine(data)
        return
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


def run_engine(data: pd.DataFrame) -> None:
    """Run explicitly assumed daily scenarios against real aggregate balance sheets."""
    config = json.loads((ROOT / "configs/scenarios.json").read_text(encoding="utf-8"))
    paths, summaries, reverses, sims, optimizations = [], [], [], [], []
    for row in data.to_dict("records"):
        state = from_disclosure(row, config["marketable_share_of_noncash_assets"],
                                config["receivable_share_of_noncash_assets"])
        for parameters in config["scenarios"]:
            case = Scenario(**parameters)
            for days in config["horizons_days"]:
                path = simulate(state, case, days)
                path.insert(0, "bank_id", row["bank_id"])
                path.insert(1, "scenario", case.name)
                path.insert(2, "horizon_days", days)
                paths.append(path)
                summaries.append(dict(bank_id=row["bank_id"], scenario=case.name, horizon_days=days,
                                      first_unmet_day=int(path.loc[path.unmet > 1e-6, "day"].iloc[0])
                                      if (path.unmet > 1e-6).any() else None,
                                      cash_final=float(path.cash.iloc[-1]),
                                      unpaid_demand=float(path.unmet.sum()),
                                      fire_sale_loss=float(path.sale_loss.sum()),
                                      book_sold=float(path.book_sold.sum())))
        severe = Scenario(**next(c for c in config["scenarios"] if c["name"] == "severe"))
        reverses.append(dict(bank_id=row["bank_id"], horizon_days=30,
                             first_runoff_causing_unpaid_demand=reverse_runoff(state, severe, 30)))
        mc = config["monte_carlo"]
        sample = monte_carlo(state, severe, 30, draws=mc["draws"], seed=mc["seed"],
                             runoff_multiplier=tuple(mc["runoff_multiplier"]),
                             haircut_delta=tuple(mc["haircut_delta"]))
        sample.insert(0, "bank_id", row["bank_id"])
        sims.append(sample)
        opt = config["optimization"]
        optimization = optimize_buffer(state, target_cash=.1 * state.deposits,
                                       max_reallocation=state.assets * opt["max_reallocation_fraction_assets"],
                                       cash_yield=opt["cash_yield"], loan_yield=opt["loan_yield"],
                                       minimum_yield=opt["minimum_yield"])
        optimizations.append(dict(bank_id=row["bank_id"], **optimization))
    out = ROOT / "reports"
    (out / "figures").mkdir(parents=True, exist_ok=True)
    pd.concat(paths, ignore_index=True).to_csv(out / "daily_paths.csv", index=False)
    summary = pd.DataFrame(summaries)
    summary.to_csv(out / "engine_summary.csv", index=False)
    pd.DataFrame(reverses).to_csv(out / "reverse_stress.csv", index=False)
    pd.concat(sims, ignore_index=True).to_csv(out / "conditional_monte_carlo.csv", index=False)
    pd.DataFrame(optimizations).to_csv(out / "optimization.csv", index=False)
    subset = summary[(summary.scenario == "severe") & (summary.horizon_days == 30)]
    fig, ax = plt.subplots(figsize=(7, 3.5), dpi=160)
    ax.bar(subset.bank_id, subset.fire_sale_loss / 1e6, color="#264e70")
    ax.set(xlabel="Bank symbol", ylabel="Illustrative fire-sale loss (trillion IRR)",
           title="30-day severe scenario; assumed marketable sleeve")
    fig.tight_layout()
    fig.savefig(out / "figures/severe_sale_loss.svg", format="svg")
    plt.close(fig)
    print(subset.to_string(index=False))


if __name__ == "__main__":
    main()
