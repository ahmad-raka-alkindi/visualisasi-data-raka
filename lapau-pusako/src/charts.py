"""Fungsi visualisasi Plotly (Bab V.5 dan VI.3-VI.5).

Kode visualisasi:
  Kualitatif : V-01 word cloud ulasan, V-02 diagram alur proses pesanan
  Kuantitatif: V-03 histogram waktu persiapan, V-04 scatter nilai vs waktu,
               V-05 box plot per cabang, V-06 bar revenue/profit cabang,
               V-07 line tren harian, V-08 bar menu terlaris,
               V-09 donut kategori, V-10 donut layanan, V-11 bar stok,
               V-12 bar margin menu, V-13 histogram nilai transaksi,
               V-14 heatmap jam x hari, V-15 line okupansi, V-16 bar pemakaian bahan
  Geografis  : V-17 peta cabang + sebaran asal pelanggan
"""
import re
from collections import Counter

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from . import config as C

B = C.BRAND
FONT = "Inter, Segoe UI, Arial, sans-serif"


def _style(fig, title=None, height=360, legend=True):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=16, color=B["dark"])) if title else None,
        height=height, margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=B["dark"], size=12),
        colorway=C.COLORWAY, showlegend=legend,
        legend=dict(orientation="h", y=-0.2),
        hoverlabel=dict(bgcolor=B["cream"], font_color=B["dark"]),
    )
    fig.update_xaxes(showgrid=False, linecolor=B["neutral"])
    fig.update_yaxes(gridcolor="rgba(138,129,122,0.25)", zeroline=False)
    return fig


def _rp(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


# ======================================================== KUALITATIF
STOPWORDS = set("""dan yang di ke dari untuk dengan ini itu agak tapi tidak ada pas
atau pada juga saya kami sudah masih lagi bisa mungkin padahal karena terlalu""".split())


def wordcloud_fig(feedback: pd.DataFrame):
    """V-01. Word cloud ulasan pelanggan (pustaka wordcloud -> plotly imshow)."""
    from wordcloud import WordCloud
    text = " ".join(feedback["review_text"].astype(str)).lower()
    words = [w for w in re.findall(r"[a-zA-Z\-]+", text) if w not in STOPWORDS and len(w) > 2]
    freq = Counter(words)
    if not freq:
        return _style(go.Figure(), "V-01 Word cloud ulasan (tidak ada data)")
    wc = WordCloud(width=900, height=420, background_color=B["cream"],
                   colormap="copper", prefer_horizontal=0.9, random_state=C.SEED
                   ).generate_from_frequencies(freq)
    fig = px.imshow(wc.to_array())
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_traces(hovertemplate=None, hoverinfo="skip")
    return _style(fig, "V-01 Kata yang sering muncul pada ulasan pelanggan", legend=False)


def process_flow_fig(orders: pd.DataFrame):
    """V-02. Diagram alur proses pesanan dengan rata-rata durasi tiap tahap."""
    w = orders["wait_min"].mean()
    p = orders["prep_min"].mean()
    h = orders["handover_min"].mean()
    stages = [
        ("Pesanan\nmasuk", None), ("Konfirmasi\ndapur", f"tunggu {w:.1f} mnt"),
        ("Persiapan\ndi station", f"masak {p:.1f} mnt"),
        ("Siap &\ndisajikan", f"serah {h:.1f} mnt"), ("Pembayaran", None),
    ]
    longest = int(np.argmax([w, p, h])) + 1
    fig = go.Figure()
    xs = np.linspace(0.1, 0.9, len(stages))
    for i, ((label, sub), x) in enumerate(zip(stages, xs)):
        hot = i == longest
        fig.add_shape(type="rect", x0=x - 0.07, x1=x + 0.07, y0=0.35, y1=0.65,
                      fillcolor=B["primary"] if hot else B["cream"],
                      line=dict(color=B["primary"], width=2), xref="x", yref="y")
        fig.add_annotation(x=x, y=0.5, text=label.replace("\n", "<br>"), showarrow=False,
                           font=dict(color=B["cream"] if hot else B["dark"], size=12))
        if i < len(stages) - 1:
            fig.add_annotation(x=xs[i + 1] - 0.075, y=0.5, ax=x + 0.075, ay=0.5,
                               xref="x", yref="y", axref="x", ayref="y",
                               showarrow=True, arrowhead=2, arrowwidth=2, arrowcolor=B["neutral"])
            if stages[i + 1][1]:
                fig.add_annotation(x=(x + xs[i + 1]) / 2, y=0.72, text=stages[i + 1][1],
                                   showarrow=False, font=dict(size=11, color=B["primary"]))
    fig.update_xaxes(visible=False, range=[0, 1])
    fig.update_yaxes(visible=False, range=[0.2, 0.9])
    return _style(fig, "V-02 Alur proses pesanan (tahap terlama disorot)", height=240, legend=False)


# ======================================================== KUANTITATIF
def hist_prep(orders):
    """V-03 Histogram waktu persiapan + garis batas terlambat."""
    df = orders.dropna(subset=["prep_min"])
    fig = px.histogram(df, x="prep_min", nbins=40, marginal="rug",
                       labels={"prep_min": "Waktu persiapan (menit)"},
                       color_discrete_sequence=[B["primary"]])
    fig.add_vline(x=C.PREP_LIMIT_MIN, line_dash="dash", line_color=B["danger"],
                  annotation_text=f"Batas {C.PREP_LIMIT_MIN} mnt", annotation_position="top")
    fig.update_yaxes(title="Jumlah pesanan")
    return _style(fig, "V-03 Distribusi waktu persiapan pesanan", legend=False)


def scatter_value_prep(orders):
    """V-04 Scatter nilai pesanan vs waktu persiapan."""
    df = orders.dropna(subset=["prep_min"]).copy()
    df["Cabang"] = df["branch_id"]
    df = df.sample(min(len(df), 1500), random_state=C.SEED)
    fig = px.scatter(df, x="total_amount", y="prep_min", color="Cabang", opacity=0.55,
                     labels={"total_amount": "Nilai pesanan (Rp)", "prep_min": "Waktu persiapan (menit)"},
                     hover_data={"order_id": True})
    fig.add_hline(y=C.PREP_LIMIT_MIN, line_dash="dash", line_color=B["danger"])
    return _style(fig, "V-04 Hubungan nilai pesanan dan waktu persiapan")


def box_prep(orders):
    """V-05 Box plot waktu persiapan per cabang dan jenis layanan."""
    df = orders.dropna(subset=["prep_min"])
    fig = px.box(df, x="branch_id", y="prep_min", color="service_type",
                 labels={"branch_id": "Cabang", "prep_min": "Waktu persiapan (menit)",
                         "service_type": "Layanan"})
    fig.add_hline(y=C.PREP_LIMIT_MIN, line_dash="dash", line_color=B["danger"])
    return _style(fig, "V-05 Sebaran waktu persiapan per cabang dan layanan")


def bar_branch_revenue(fact):
    """V-06 Bar revenue dan profit per cabang."""
    g = fact.groupby("branch_name", as_index=False)[["revenue", "profit"]].sum()
    g = g.sort_values("revenue", ascending=False)
    fig = go.Figure()
    fig.add_bar(x=g["branch_name"], y=g["revenue"], name="Revenue", marker_color=B["primary"],
                hovertemplate="%{x}<br>Revenue: Rp%{y:,.0f}<extra></extra>")
    fig.add_bar(x=g["branch_name"], y=g["profit"], name="Profit", marker_color=B["secondary"],
                hovertemplate="%{x}<br>Profit: Rp%{y:,.0f}<extra></extra>")
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Rupiah")
    return _style(fig, "V-06 Revenue dan profit per cabang")


def line_daily(fact):
    """V-07 Tren revenue harian + rata-rata bergerak 7 hari."""
    g = fact.groupby("date", as_index=False)["revenue"].sum().sort_values("date")
    g["ma7"] = g["revenue"].rolling(7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_scatter(x=g["date"], y=g["revenue"], name="Revenue harian", mode="lines+markers",
                    line=dict(color=B["primary"], width=2),
                    hovertemplate="%{x|%d %b}<br>Rp%{y:,.0f}<extra></extra>")
    fig.add_scatter(x=g["date"], y=g["ma7"], name="Rata-rata 7 hari",
                    line=dict(color=B["secondary"], width=3, dash="dot"))
    fig.update_yaxes(title="Rupiah")
    return _style(fig, "V-07 Tren revenue harian")


def bar_top_menu(fact, top=11):
    """V-08 Bar horizontal menu terlaris (qty)."""
    g = fact.groupby("menu_name", as_index=False)["qty"].sum().sort_values("qty").tail(top)
    fig = px.bar(g, x="qty", y="menu_name", orientation="h",
                 labels={"qty": "Porsi terjual", "menu_name": ""},
                 color_discrete_sequence=[B["primary"]], text="qty")
    return _style(fig, "V-08 Menu terlaris (porsi terjual)", legend=False)


def donut_category(fact):
    """V-09 Donut penjualan per kategori (3 kategori, aman untuk pie)."""
    g = fact.groupby("category", as_index=False)["revenue"].sum()
    fig = px.pie(g, names="category", values="revenue", hole=0.55)
    fig.update_traces(textinfo="label+percent", hovertemplate="%{label}<br>Rp%{value:,.0f}<extra></extra>")
    return _style(fig, "V-09 Kontribusi revenue per kategori menu", legend=False)


def donut_service(orders):
    """V-10 Donut jenis layanan."""
    g = orders.groupby("service_type", as_index=False)["order_id"].nunique()
    fig = px.pie(g, names="service_type", values="order_id", hole=0.55)
    fig.update_traces(textinfo="label+percent")
    return _style(fig, "V-10 Porsi jenis layanan", legend=False)


def bar_stock(inv):
    """V-11 Stok vs batas minimum (stok rendah berwarna merah)."""
    df = inv.copy()
    df["label"] = df["ingredient_name"] + " (" + df["branch_id"] + ")"
    df["ratio"] = df["stock_qty"] / df["reorder_level"].replace(0, np.nan)
    df = df.sort_values("ratio").head(15)
    df["Status"] = np.where(df["is_low"], "Stok rendah", "Aman")
    fig = px.bar(df, x="ratio", y="label", orientation="h", color="Status",
                 color_discrete_map={"Stok rendah": B["danger"], "Aman": B["success"]},
                 labels={"ratio": "Stok / batas minimum", "label": ""})
    fig.add_vline(x=1, line_dash="dash", line_color=B["dark"], annotation_text="Batas minimum")
    return _style(fig, "V-11 15 bahan dengan rasio stok terendah", height=420)


def bar_margin(menu_m):
    """V-12 Margin tiap menu dengan garis ambang 25%."""
    df = menu_m.sort_values("margin")
    df["Status"] = np.where(df["margin"] < C.MARGIN_MIN, "Di bawah 25%", "Sehat")
    fig = px.bar(df, x="margin", y="menu_name", orientation="h", color="Status",
                 color_discrete_map={"Di bawah 25%": B["danger"], "Sehat": B["success"]},
                 labels={"margin": "Margin", "menu_name": ""}, text=df["margin"].map("{:.0%}".format))
    fig.add_vline(x=C.MARGIN_MIN, line_dash="dash", line_color=B["dark"])
    fig.update_xaxes(tickformat=".0%")
    return _style(fig, "V-12 Margin keuntungan per menu", height=400)


def hist_order_value(orders):
    """V-13 Histogram distribusi nilai transaksi."""
    fig = px.histogram(orders, x="total_amount", nbins=30,
                       labels={"total_amount": "Nilai transaksi (Rp)"},
                       color_discrete_sequence=[B["secondary"]])
    fig.add_vline(x=orders["total_amount"].median(), line_dash="dash", line_color=B["primary"],
                  annotation_text="Median")
    fig.update_yaxes(title="Jumlah pesanan")
    return _style(fig, "V-13 Distribusi nilai transaksi", legend=False)


def heatmap_hour_day(orders):
    """V-14 Heatmap jumlah pesanan per jam x hari."""
    df = orders.copy()
    df["Hari"] = df["order_datetime"].dt.dayofweek
    names = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
    p = (df.groupby(["Hari", "hour"])["order_id"].nunique().unstack(fill_value=0)
         .reindex(range(7), fill_value=0))
    fig = go.Figure(go.Heatmap(z=p.values, x=[f"{h}:00" for h in p.columns], y=names,
                               colorscale=[[0, B["cream"]], [1, B["primary"]]],
                               hovertemplate="%{y} %{x}<br>%{z} pesanan<extra></extra>"))
    return _style(fig, "V-14 Jam dan hari tersibuk (jumlah pesanan)", legend=False)


def line_occupancy(occ):
    """V-15 Okupansi rata-rata per jam per cabang."""
    g = occ.groupby(["branch_id", "hour"], as_index=False)["occupancy"].mean()
    fig = px.line(g, x="hour", y="occupancy", color="branch_id", markers=True,
                  labels={"hour": "Jam", "occupancy": "Okupansi", "branch_id": "Cabang"})
    fig.add_hline(y=C.OCC_THRESHOLD, line_dash="dash", line_color=B["danger"])
    fig.update_yaxes(tickformat=".0%")
    return _style(fig, "V-15 Okupansi meja rata-rata per jam")


def bar_usage(usage):
    """V-16 Pemakaian bahan baku (satuan berbeda -> ditampilkan per bahan)."""
    df = usage.head(10).copy()
    df["label"] = df["ingredient_name"] + " (" + df["unit"] + ")"
    fig = px.bar(df.sort_values("used"), x="used", y="label", orientation="h",
                 labels={"used": "Total pemakaian", "label": ""},
                 color_discrete_sequence=[B["primary"]])
    return _style(fig, "V-16 10 bahan baku paling banyak dipakai", legend=False, height=380)


# ======================================================== GEOGRAFIS
def map_branches(fact, orders, branches):
    """V-17 Peta: ukuran titik = revenue cabang, titik kecil = asal pelanggan."""
    from .generate_data import DISTRICTS
    rev = fact.groupby("branch_id")["revenue"].sum().rename("revenue")
    b = branches.merge(rev, on="branch_id", how="left").fillna({"revenue": 0})
    cust = orders.groupby("customer_district").size().rename("n").reset_index()
    cust["lat"] = cust["customer_district"].map(lambda k: DISTRICTS[k][0])
    cust["lon"] = cust["customer_district"].map(lambda k: DISTRICTS[k][1])

    fig = go.Figure()
    mk = getattr(go, "Scattermap", None) or go.Scattermapbox
    fig.add_trace(mk(lat=cust["lat"], lon=cust["lon"], mode="markers",
                     marker=dict(size=np.sqrt(cust["n"]) * 1.6, color=B["secondary"], opacity=0.55),
                     text=cust["customer_district"] + ": " + cust["n"].astype(str) + " pesanan",
                     hoverinfo="text", name="Asal pelanggan"))
    fig.add_trace(mk(lat=b["latitude"], lon=b["longitude"], mode="markers+text",
                     marker=dict(size=14 + b["revenue"] / b["revenue"].max() * 26, color=B["primary"]),
                     text=b["branch_name"], textposition="top center",
                     customdata=b["revenue"].map(_rp),
                     hovertemplate="%{text}<br>Revenue: %{customdata}<extra></extra>",
                     name="Cabang (ukuran = revenue)"))
    layout = dict(center=dict(lat=-0.94, lon=100.40), zoom=10.3)
    if mk is getattr(go, "Scattermap", None):
        fig.update_layout(map=dict(style="open-street-map", **layout))
    else:
        fig.update_layout(mapbox=dict(style="open-street-map", **layout))
    return _style(fig, "V-17 Lokasi cabang dan sebaran asal pelanggan", height=480)
