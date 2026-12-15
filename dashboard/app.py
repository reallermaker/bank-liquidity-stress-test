"""Research dashboard; every daily path is conditional on editable assumptions."""
from __future__ import annotations

import json
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from iran_liquidity.balance import from_disclosure  # noqa: E402
from iran_liquidity.engine import Scenario, simulate, reverse_runoff  # noqa: E402
from iran_liquidity.analysis import monte_carlo, optimize_buffer  # noqa: E402
from iran_liquidity.data_loader import load_disclosures  # noqa: E402

st.set_page_config(page_title="Iranian Bank Liquidity Lab", layout="wide")
st.title("آزمایشگاه سناریوی نقدینگی بانک‌های ایران")
st.caption("Mohsen Jalili · University of Tehran · مبالغ: میلیون ریال")
config = json.loads((ROOT / "configs/scenarios.json").read_text())
data = load_disclosures(ROOT / "data/iran_bank_statements.csv", "2026-12-15")
selected = st.selectbox("بانک", data.bank_name.tolist())
row = data.loc[data.bank_name == selected].iloc[0].to_dict()
st.markdown(f"[صورت مالی اصلی کدال]({row['source_url']}) · پایان دوره {row['report_date']} · انتشار {row['published_at']}")

with st.sidebar:
    st.header("فرض‌های سناریو")
    preset = st.selectbox("سناریو", [s["name"] for s in config["scenarios"]])
    values = next(s for s in config["scenarios"] if s["name"] == preset)
    days = st.selectbox("افق، روز", [7, 30, 90], index=1)
    runoff = st.slider("خروج تجمعی سپرده در کل افق", 0., 1., float(values["cumulative_runoff"]), .01)
    haircut = st.slider("Haircut اضافی فروش", 0., .9, float(values["extra_haircut"]), .01)
    funding = st.slider("سقف تأمین مالی / سپرده اولیه", 0., .2, float(values["funding_fraction"]), .005)
    collection = st.slider("وصول مطالبات فرضی در افق", 0., 1., float(values["collection_fraction"]), .01)
    marketable = st.slider("سهم دارایی قابل فروش فرضی / غیرنقد", 0., .20,
                           float(config["marketable_share_of_noncash_assets"]), .01)

state = from_disclosure(row, marketable, config["receivable_share_of_noncash_assets"])
case = Scenario(preset, runoff, collection, funding, haircut, values["price_impact"])
path = simulate(state, case, days)
first = path.loc[path.unmet > 1e-6, "day"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("وجه نقد گزارش‌شده", f"{state.cash:,.0f}")
c2.metric("اولین تقاضای پرداخت‌نشده", f"روز {int(first.iloc[0])}" if len(first) else "در افق ندارد")
c3.metric("تقاضای پرداخت‌نشده", f"{path.unmet.sum():,.0f}")
c4.metric("زیان فروش فرضی", f"{path.sale_loss.sum():,.0f}")
st.plotly_chart(px.line(path, x="day", y=["cash", "cumulative_gap"],
                         title="وجه نقد و شکاف تجمعی جریان‌های فرضی"), width="stretch")
st.plotly_chart(px.bar(path, x="day", y=["demand", "paid", "sale_proceeds"],
                        barmode="group", title="تقاضای روزانه، پرداخت و فروش دارایی"), width="stretch")
with st.expander("ترازنامه و فرض‌های پنهان در داده عمومی"):
    st.write({"reported_assets": state.assets, "reported_deposits": state.deposits,
              "reported_equity": state.equity, "reported_cash": state.cash,
              "assumed_marketable": sum(a.book for a in state.saleable),
              "assumed_receivables": state.receivables, "residual_unclassified_assets": state.other_assets})
    st.dataframe(path)
with st.expander("آزمون فشار معکوس و مبادلهٔ سودآوری"):
    threshold = reverse_runoff(state, case, days)
    st.write("کمترین خروج تجمعی برای ایجاد تقاضای پرداخت‌نشده:",
             f"{threshold:.2%}" if threshold is not None else "تا ۱۰۰٪ در این فروض رخ نداد")
    optimum = optimize_buffer(state, target_cash=.1*state.deposits,
                              max_reallocation=.02*state.assets)
    st.write("جابه‌جایی ایستای فرضی از دارایی با بازده ۱۲٪ به نقد بدون بازده:", optimum)
with st.expander("عدم‌قطعیت صرفاً مشروط به توزیع‌های فرضی"):
    sample = monte_carlo(state, case, days, draws=100, seed=1405)
    st.write("سهم مسیرهای دارای تقاضای پرداخت‌نشده، تنها در این توزیع فرضی:",
             float(sample.first_unmet_day.notna().mean()))
    st.plotly_chart(px.histogram(sample, x="sale_loss", title="توزیع زیان فروش در ۱۰۰ مسیر فرضی"),
                    width="stretch")
st.warning("این مدل LCR/NSFR رسمی، پیش‌بینی بحران، یا توصیه دربارهٔ بانک نیست. طبقه‌بندی سپرده، HQLA، وثیقه، تعهدات و سررسید واقعی در دادهٔ عمومی کافی نیست؛ بخش دارایی قابل فروش و وصول‌ها فرضی‌اند.")
