"""Interactive sales dashboard for an online store (Streamlit + Plotly).

Run:  streamlit run app.py
Upload your own orders CSV in the sidebar, or use the demo data in data/orders.csv.
Required columns: order_date, city, channel, category, product, qty, revenue, payment, status
"""
from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

PINK, RED, INK = "#ff2d6f", "#e63946", "#1f2330"
PALETTE = [PINK, "#ff7aa2", RED, "#ffb3c8", "#8a1c46", "#c9184a", "#ffd6e2", "#590d22"]
DEMO = Path(__file__).parent / "data" / "orders.csv"
REQUIRED = {"order_date", "city", "channel", "category", "product", "qty", "revenue", "payment", "status"}

st.set_page_config(page_title="Sales Dashboard", page_icon="📊", layout="wide")
st.markdown(f"""<style>
  .block-container {{ padding-top: 1.6rem; }}
  [data-testid="stMetric"] {{ background: #fff; border-radius: 14px; padding: 14px 16px; box-shadow: 0 4px 18px rgba(255,45,111,.10);
                              border-top: 4px solid {PINK}; }}
  h1 span {{ background: linear-gradient(90deg, {PINK}, {RED}); -webkit-background-clip: text; color: transparent; }}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load(file) -> pd.DataFrame:
    df = pd.read_csv(file)
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    df["order_date"] = pd.to_datetime(df["order_date"])
    return df


# ---------- sidebar ----------
st.sidebar.header("Data")
upload = st.sidebar.file_uploader("Upload your orders CSV", type="csv")
try:
    df = load(upload) if upload else load(DEMO)
except ValueError as e:
    st.error(str(e))
    st.stop()
st.sidebar.caption("Using your file" if upload else "Using demo data (fictional store, 12 months)")

st.sidebar.header("Filters")
dmin, dmax = df.order_date.min().date(), df.order_date.max().date()
period = st.sidebar.date_input("Date range", (dmax - timedelta(days=89), dmax), min_value=dmin, max_value=dmax)
start, end = (period if isinstance(period, tuple) and len(period) == 2 else (dmin, dmax))
cities = st.sidebar.multiselect("City", sorted(df.city.unique()))
channels = st.sidebar.multiselect("Sales channel", sorted(df.channel.unique()))
cats = st.sidebar.multiselect("Category", sorted(df.category.unique()))


def apply(d: pd.DataFrame, s, e) -> pd.DataFrame:
    d = d[(d.order_date.dt.date >= s) & (d.order_date.dt.date <= e)]
    for col, sel in (("city", cities), ("channel", channels), ("category", cats)):
        if sel:
            d = d[d[col].isin(sel)]
    return d


cur = apply(df, start, end)
days = (end - start).days + 1
prev = apply(df, start - timedelta(days=days), start - timedelta(days=1))


def kpis(d: pd.DataFrame) -> dict:
    delivered = d[d.status == "Delivered"]
    n = len(d)
    return {"revenue": delivered.revenue.sum(), "orders": n,
            "aov": delivered.revenue.mean() if len(delivered) else 0,
            "returns": (d.status == "Returned").mean() if n else 0,
            "cod": (d.payment == "COD").mean() if n else 0}


k, kp = kpis(cur), kpis(prev)


def delta(key, pct=False):
    if not kp[key]:
        return None
    if pct:
        return f"{(k[key] - kp[key]) * 100:+.1f} pts"
    return f"{(k[key] - kp[key]) / kp[key] * 100:+.1f}%"


# ---------- header + KPIs ----------
st.markdown("# <span>Sales Dashboard</span>", unsafe_allow_html=True)
st.caption(f"{start:%d %b %Y} – {end:%d %b %Y} · compared with the previous {days} days · revenue = delivered orders only")
c = st.columns(5)
c[0].metric("Net revenue", f"Rs {k['revenue'] / 1e6:,.2f}M", delta("revenue"))
c[1].metric("Orders", f"{k['orders']:,}", delta("orders"))
c[2].metric("Avg order value", f"Rs {k['aov']:,.0f}", delta("aov"))
c[3].metric("Return rate", f"{k['returns']:.1%}", delta("returns", pct=True), delta_color="inverse")
c[4].metric("COD share", f"{k['cod']:.0%}", delta("cod", pct=True), delta_color="off")

if cur.empty:
    st.warning("No orders match these filters.")
    st.stop()

delivered = cur[cur.status == "Delivered"]
layout = dict(margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white", font=dict(color=INK), colorway=PALETTE)

# ---------- charts ----------
left, right = st.columns([3, 2])
weekly = delivered.set_index("order_date").resample("W").revenue.sum().reset_index()
# Keep only full weeks, so a half-finished week doesn't look like a sales crash.
weekly = weekly[(weekly.order_date - pd.Timedelta(days=6) >= pd.Timestamp(start)) & (weekly.order_date <= pd.Timestamp(end))]
fig = px.area(weekly, x="order_date", y="revenue", title="Weekly net revenue", labels={"order_date": "", "revenue": "Rs"})
fig.update_traces(line_color=PINK, fillcolor="rgba(255,45,111,.15)")
left.plotly_chart(fig.update_layout(**layout), use_container_width=True)

by_cat = delivered.groupby("category").revenue.sum().sort_values().reset_index()
fig = px.bar(by_cat, x="revenue", y="category", orientation="h", title="Revenue by category", labels={"revenue": "Rs", "category": ""})
right.plotly_chart(fig.update_traces(marker_color=PINK).update_layout(**layout), use_container_width=True)

a, b, c3 = st.columns(3)
by_city = delivered.groupby("city").revenue.sum().sort_values(ascending=False).head(8).reset_index()
fig = px.bar(by_city, x="city", y="revenue", title="Top cities", labels={"revenue": "Rs", "city": ""})
a.plotly_chart(fig.update_traces(marker_color=RED).update_layout(**layout), use_container_width=True)

by_ch = cur.groupby("channel").size().reset_index(name="orders")
fig = px.pie(by_ch, names="channel", values="orders", hole=.55, title="Orders by channel")
b.plotly_chart(fig.update_layout(**layout), use_container_width=True)

ret = cur.groupby("payment").status.apply(lambda s: (s == "Returned").mean()).reset_index(name="return_rate")
fig = px.bar(ret, x="payment", y="return_rate", title="Return rate by payment method", labels={"payment": "", "return_rate": ""})
fig.update_yaxes(tickformat=".0%")
c3.plotly_chart(fig.update_traces(marker_color="#8a1c46").update_layout(**layout), use_container_width=True)

# ---------- tables ----------
st.subheader("Top products")
top = (delivered.groupby(["product", "category"]).agg(units=("qty", "sum"), revenue=("revenue", "sum"), orders=("revenue", "size"))
       .sort_values("revenue", ascending=False).head(10).reset_index())
st.dataframe(top, hide_index=True, use_container_width=True,
             column_config={"revenue": st.column_config.ProgressColumn("Revenue (Rs)", format="%d", max_value=int(top.revenue.max()))})

# ---------- AI summary (optional, local LLM) ----------
st.subheader("AI summary")
if st.button("✨ Summarise this period with AI"):
    # All maths is done here and passed as ready-made text, so the AI only explains numbers and never calculates them.
    rs = lambda v: f"Rs {v:,.0f}"  # noqa: E731
    facts = {
        "period": f"{start:%d %b %Y} to {end:%d %b %Y} ({days} days), compared with the previous {days} days",
        "net_revenue_total_this_period": rs(k["revenue"]),
        "net_revenue_change_vs_previous_period": delta("revenue") or "n/a",
        "orders_total_this_period": f"{k['orders']:,}",
        "orders_change_vs_previous_period": delta("orders") or "n/a",
        "average_order_value_this_period": rs(k["aov"]),
        "average_order_value_change": delta("aov") or "n/a",
        "return_rate_this_period": f"{k['returns']:.1%}",
        "return_rate_change": delta("returns", pct=True) or "n/a",
        "cod_share_of_orders": f"{k['cod']:.0%}",
        "revenue_by_category": {r.category: rs(r.revenue) for r in by_cat.sort_values("revenue", ascending=False).itertuples()},
        "top_cities": {r.city: rs(r.revenue) for r in by_city.itertuples()},
        "return_rate_by_payment": {r.payment: f"{r.return_rate:.1%}" for r in ret.itertuples()},
        "top_products": {r.product: rs(r.revenue) for r in top.head(5).itertuples()},
    }
    schema = {"type": "object", "properties": {"insights": {"type": "array", "items": {"type": "string"}},
                                               "actions": {"type": "array", "items": {"type": "string"}}},
              "required": ["insights", "actions"]}
    try:
        with st.spinner("Asking the local AI…"):
            r = requests.post("http://127.0.0.1:11434/api/chat", timeout=120, json={
                "model": "gemma3:4b", "stream": False, "format": schema, "options": {"temperature": 0.2},
                "messages": [{"role": "system", "content": "You are a retail analyst for a Pakistani clothing store. Using ONLY the "
                              "facts given, write 3 short insights and 2 practical actions. Quote numbers exactly as written; never calculate, "
                              "convert or invent numbers. Answer only with JSON."},
                             {"role": "user", "content": json.dumps(facts, default=str)}]})
            out = json.loads(r.json()["message"]["content"])
        st.markdown("**Insights**\n" + "\n".join(f"- {i}" for i in out["insights"]))
        st.markdown("**Suggested actions**\n" + "\n".join(f"- {a}" for a in out["actions"]))
    except Exception:  # noqa: BLE001
        st.info("The AI summary runs on a local model (Ollama + gemma3:4b), so it is switched off in the online demo. See the README screenshot for an example.")

st.download_button("⬇ Download filtered orders (CSV)", cur.to_csv(index=False).encode(), "orders-filtered.csv", "text/csv")
