"""Dashboard Lapau Pusako (Streamlit + Plotly).

Jalankan dari root proyek:  streamlit run app/main.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd
import streamlit as st

from src import charts as H
from src import config as C
from src import metrics as M

B = C.BRAND
st.set_page_config(page_title="Lapau Pusako Dashboard", page_icon="🍛", layout="wide")

# ----------------------------------------------------------------- tema brand
st.markdown(f"""
<style>
  .stApp {{ background:{B['cream']}; color:{B['dark']}; }}
  [data-testid="stSidebar"] {{ background:{B['primary']}; }}
  [data-testid="stSidebar"] * {{ color:{B['cream']} !important; }}
  h1,h2,h3 {{ color:{B['primary']}; }}
  .kpi {{ background:#fff; border-radius:12px; padding:14px 16px; border-left:6px solid {B['secondary']};
          box-shadow:0 1px 3px rgba(0,0,0,.08); }}
  .kpi .lbl {{ font-size:.80rem; color:{B['neutral']}; text-transform:uppercase; letter-spacing:.04em; }}
  .kpi .val {{ font-size:1.55rem; font-weight:700; color:{B['dark']}; }}
  .kpi .sub {{ font-size:.80rem; }}
  .ok {{ color:{B['success']}; }} .bad {{ color:{B['danger']}; }}
  .ins {{ background:#fff; border-radius:12px; padding:10px 14px; margin-bottom:8px; border-left:6px solid; }}
  .ins.danger {{ border-color:{B['danger']}; }} .ins.warning {{ border-color:{B['secondary']}; }}
  .ins.info {{ border-color:{B['primary']}; }}
  .ins b {{ color:{B['dark']}; }} .ins small {{ color:#4a4440; }}
  button[role="tab"] {{ font-weight:600; }}
</style>
""", unsafe_allow_html=True)


# ----------------------------------------------------------------- data
@st.cache_data(show_spinner="Memuat data...")
def load():
    if not (C.CLEAN_DIR / "orders.csv").exists():  # pertama kali: bangun data otomatis
        from src import cleaning, generate_data
        generate_data.main()
        cleaning.main()
    d = M.load_clean()
    fact, orders = M.build_fact(d)
    return d, fact, orders


d, FACT, ORDERS = load()
branches = d["branches"]

# ----------------------------------------------------------------- sidebar
logo = C.ASSETS_DIR / "logo.png"
if logo.exists():
    st.sidebar.image(str(logo), width="stretch")
else:
    st.sidebar.markdown("## 🍛 Lapau Pusako")
st.sidebar.caption("Urusan paruik jan salah piliah!")
st.sidebar.markdown("### Filter")

dmin, dmax = FACT["date"].min().date(), FACT["date"].max().date()
date_range = st.sidebar.date_input("Rentang tanggal", (dmin, dmax), min_value=dmin, max_value=dmax)
if isinstance(date_range, tuple) and len(date_range) == 2:
    d0, d1 = date_range
else:
    d0 = d1 = date_range[0] if isinstance(date_range, tuple) else date_range

branch_names = dict(zip(branches["branch_id"], branches["branch_name"]))
sel_branch = st.sidebar.multiselect("Cabang", list(branch_names), default=list(branch_names),
                                    format_func=lambda x: f"{x} - {branch_names[x]}")
cats = sorted(FACT["category"].unique())
sel_cat = st.sidebar.multiselect("Kategori menu", cats, default=cats)
svc = sorted(FACT["service_type"].unique())
sel_svc = st.sidebar.multiselect("Jenis layanan (opsional)", svc, default=svc)

f = FACT[(FACT["date"].dt.date >= d0) & (FACT["date"].dt.date <= d1)
         & FACT["branch_id"].isin(sel_branch) & FACT["category"].isin(sel_cat)
         & FACT["service_type"].isin(sel_svc)]
o = M.orders_with_items(f, ORDERS)

st.title("Lapau Pusako - Dashboard Operasional dan Profitabilitas")
st.caption(f"Data sintetis | {d0:%d %b %Y} sampai {d1:%d %b %Y} | "
           f"{len(sel_branch)} cabang | {len(f):,} baris item".replace(",", "."))

if f.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini. Ubah filter di panel kiri.")
    st.stop()

K = M.compute_kpis(f, ORDERS)


def kpi(col, label, value, sub="", good=None):
    cls = "" if good is None else ("ok" if good else "bad")
    icon = "" if good is None else ("✔ " if good else "▲ ")
    col.markdown(f'<div class="kpi"><div class="lbl">{label}</div><div class="val">{value}</div>'
                 f'<div class="sub {cls}">{icon}{sub}</div></div>', unsafe_allow_html=True)


# ----------------------------------------------------------------- KPI (6)
c = st.columns(6)
kpi(c[0], "Total Revenue", M.rupiah(K["total_revenue"]), "pendapatan kotor")
kpi(c[1], "Total Orders", f"{K['total_orders']:,}".replace(",", "."), "pesanan selesai")
kpi(c[2], "Avg. Order Value", M.rupiah(K["aov"]), "rata-rata per pesanan")
kpi(c[3], "Avg. Prep Time", f"{K['avg_prep']:.1f} mnt", f"target <= {C.PREP_TARGET_MIN} mnt",
    K["avg_prep"] <= C.PREP_TARGET_MIN)
kpi(c[4], "Delayed Orders", f"{K['delayed_pct']:.1%}", f"target < {C.DELAY_TARGET:.0%}",
    K["delayed_pct"] < C.DELAY_TARGET)
kpi(c[5], "Profit Margin", f"{K['profit_margin']:.1%}", f"target >= {C.PROFIT_MARGIN_TARGET:.0%}",
    K["profit_margin"] >= C.PROFIT_MARGIN_TARGET)
st.write("")

# ----------------------------------------------------------------- insight otomatis
insights = M.generate_insights(d, f, o, sel_branch)
with st.expander(f"💡 Insight Otomatis ({len(insights)} peringatan)", expanded=True):
    if not insights:
        st.success("Tidak ada peringatan. Semua indikator dalam batas aman.")
    cols = st.columns(2)
    for i, it in enumerate(insights):
        cols[i % 2].markdown(
            f'<div class="ins {it["level"]}"><b>{it["title"]}</b><br>{it["detail"]}<br>'
            f'<small>Tindakan: {it["action"]}</small></div>', unsafe_allow_html=True)


def show(fig, key):
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False})


tabs = st.tabs(["Overview", "Orders", "Tables", "Kitchen", "Inventory",
                "Sales & Reports", "Food Cost & Profit"])

# ----- 1 Overview
with tabs[0]:
    a, b = st.columns([3, 2])
    with a:
        show(H.line_daily(f), "ov_line")
    with b:
        show(H.bar_branch_revenue(f), "ov_branch")
    a, b = st.columns(2)
    with a:
        show(H.map_branches(f, o, branches[branches["branch_id"].isin(sel_branch)]), "ov_map")
    with b:
        show(H.bar_top_menu(f, 6), "ov_top")

# ----- 2 Orders
with tabs[1]:
    a, b = st.columns(2)
    with a:
        show(H.donut_service(o), "or_svc")
    with b:
        show(H.hist_order_value(o), "or_hist")
    show(H.heatmap_hour_day(o), "or_heat")
    st.subheader("Daftar pesanan terbaru")
    cols = ["order_id", "order_datetime", "branch_id", "service_type", "total_amount", "prep_min"]
    st.dataframe(o.sort_values("order_datetime", ascending=False)[cols].head(200),
                 width="stretch", hide_index=True)

# ----- 3 Tables
with tabs[2]:
    occ = M.occupancy_by_hour(o, branches[branches["branch_id"].isin(sel_branch)])
    if occ.empty:
        st.info("Tidak ada pesanan dine-in pada filter ini.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Okupansi rata-rata", f"{occ['occupancy'].mean():.1%}")
        m2.metric("Okupansi puncak", f"{occ['occupancy'].max():.1%}")
        m3.metric("Slot > ambang", int((occ["occupancy"] > C.OCC_THRESHOLD).sum()))
        show(H.line_occupancy(occ), "tb_occ")
        st.caption(f"Garis putus-putus: ambang {C.OCC_THRESHOLD:.0%}. Okupansi = jam-meja terpakai / jumlah meja.")

# ----- 4 Kitchen
with tabs[3]:
    a, b = st.columns(2)
    with a:
        show(H.hist_prep(o), "kt_hist")
    with b:
        show(H.box_prep(o), "kt_box")
    a, b = st.columns(2)
    with a:
        show(H.scatter_value_prep(o), "kt_sc")
    with b:
        show(H.process_flow_fig(o), "kt_flow")
        show(H.wordcloud_fig(d["feedback"][d["feedback"]["order_id"].isin(o["order_id"])]), "kt_wc")

# ----- 5 Inventory
with tabs[4]:
    inv = M.inventory_status(d, sel_branch)
    low = inv[inv["is_low"]]
    st.metric("Bahan di bawah batas minimum", len(low))
    a, b = st.columns(2)
    with a:
        show(H.bar_stock(inv), "iv_stock")
    with b:
        show(H.bar_usage(M.ingredient_usage(f, d)), "iv_use")
    st.subheader("Detail stok")
    t = inv[["branch_name", "ingredient_name", "unit", "stock_qty", "reorder_level", "is_low"]]
    st.dataframe(t.sort_values("is_low", ascending=False), width="stretch", hide_index=True)

# ----- 6 Sales & Reports
with tabs[5]:
    a, b = st.columns(2)
    with a:
        show(H.donut_category(f), "sr_cat")
    with b:
        show(H.bar_top_menu(f), "sr_top")
    st.subheader("Ringkasan per cabang")
    s = (f.groupby("branch_name").agg(revenue=("revenue", "sum"), profit=("profit", "sum"),
                                      orders=("order_id", "nunique")).reset_index())
    s["margin"] = s["profit"] / s["revenue"]
    st.dataframe(s, width="stretch", hide_index=True)
    st.download_button("⬇ Unduh data terfilter (CSV)", f.to_csv(index=False).encode(),
                       "lapau_pusako_terfilter.csv", "text/csv")

# ----- 7 Food cost & Profit
with tabs[6]:
    mm = M.menu_margin(d)
    mm = mm[mm["category"].isin(sel_cat)]
    a, b = st.columns(2)
    with a:
        show(H.bar_margin(mm), "fc_margin")
    with b:
        show(H.bar_branch_revenue(f), "fc_branch")
    g = f.groupby("menu_name").agg(qty=("qty", "sum"), revenue=("revenue", "sum"),
                                   cost=("cost", "sum"), profit=("profit", "sum")).reset_index()
    g["margin"] = g["profit"] / g["revenue"]
    st.subheader("Profit per menu")
    st.dataframe(g.sort_values("profit", ascending=False), width="stretch", hide_index=True)

st.caption("Proyek Akhir Visualisasi Data (DIF61143) | Data sintetis, bukan data restoran sungguhan.")
