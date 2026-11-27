"""Metrik turunan, KPI, dan insight otomatis berbasis aturan (Bab IV.5, I.7)."""
import numpy as np
import pandas as pd

from . import config as C

TABLES = ["branches", "tables", "menu", "menu_cost", "orders", "order_items",
          "ingredients", "inventory", "menu_ingredients", "feedback"]


# ------------------------------------------------------------------ loading
def load_clean(path=None):
    path = path or C.CLEAN_DIR
    d = {t: pd.read_csv(path / f"{t}.csv") for t in TABLES}
    for c in ("order_datetime", "prep_start", "prep_end", "served_at"):
        d["orders"][c] = pd.to_datetime(d["orders"][c])
    return d


def build_fact(d):
    """Tabel fakta level item: gabungan order_items + orders + menu + biaya."""
    o = d["orders"][d["orders"]["status"] == "Selesai"].copy()
    o["date"] = o["order_datetime"].dt.normalize()
    o["hour"] = o["order_datetime"].dt.hour
    o["is_delayed"] = o["prep_min"] > C.PREP_LIMIT_MIN
    f = (d["order_items"].merge(o, on="order_id")
         .merge(d["menu"], on="menu_id")
         .merge(d["menu_cost"], on="menu_id")
         .merge(d["branches"][["branch_id", "branch_name"]], on="branch_id"))
    f["revenue"] = f["qty"] * f["unit_price"]
    f["cost"] = f["qty"] * f["food_cost"]
    f["profit"] = f["revenue"] - f["cost"]
    return f, o


def menu_margin(d):
    m = d["menu"].merge(d["menu_cost"], on="menu_id")
    m["margin"] = (m["price"] - m["food_cost"]) / m["price"]
    return m


# ------------------------------------------------------------------ KPI
def compute_kpis(fact, orders):
    """KPI dihitung dari item terfilter (fact) dan pesanan terkait (orders)."""
    ids = fact["order_id"].unique()
    o = orders[orders["order_id"].isin(ids)]
    revenue = fact["revenue"].sum()
    n_orders = o["order_id"].nunique()
    prep = o["prep_min"].dropna()
    return {
        "total_revenue": float(revenue),
        "total_orders": int(n_orders),
        "aov": float(revenue / n_orders) if n_orders else 0.0,
        "avg_prep": float(prep.mean()) if len(prep) else 0.0,
        "delayed_pct": float((prep > C.PREP_LIMIT_MIN).mean()) if len(prep) else 0.0,
        "profit_margin": float(fact["profit"].sum() / revenue) if revenue else 0.0,
        "total_profit": float(fact["profit"].sum()),
    }


def orders_with_items(fact, orders):
    return orders[orders["order_id"].isin(fact["order_id"].unique())]


# ------------------------------------------------------------------ okupansi
def occupancy_by_hour(orders, branches):
    """Okupansi = jumlah meja terisi / total meja, per cabang per jam."""
    dine = orders[(orders["service_type"] == "Dine-in") & orders["seated_minutes"].notna()]
    rows = []
    for r in dine.itertuples():
        start = r.order_datetime
        end = start + pd.Timedelta(minutes=float(r.seated_minutes))
        t = start.floor("h")
        while t < end:
            overlap = (min(end, t + pd.Timedelta(hours=1)) - max(start, t)).total_seconds() / 3600
            rows.append((r.branch_id, t, overlap))
            t += pd.Timedelta(hours=1)
    occ = (pd.DataFrame(rows, columns=["branch_id", "slot", "table_hours"])
           .groupby(["branch_id", "slot"], as_index=False)["table_hours"].sum())
    occ = occ.merge(branches[["branch_id", "table_count"]], on="branch_id")
    occ["occupancy"] = (occ["table_hours"] / occ["table_count"]).clip(upper=1.0)
    occ["hour"] = occ["slot"].dt.hour
    occ["weekday"] = occ["slot"].dt.day_name()
    return occ


# ------------------------------------------------------------------ inventori
def inventory_status(d, branch_ids=None):
    inv = (d["inventory"].merge(d["ingredients"], on="ingredient_id")
           .merge(d["branches"][["branch_id", "branch_name"]], on="branch_id"))
    if branch_ids:
        inv = inv[inv["branch_id"].isin(branch_ids)]
    inv["is_low"] = inv["stock_qty"] <= inv["reorder_level"]
    return inv


def ingredient_usage(fact, d):
    rec = d["menu_ingredients"].merge(d["ingredients"], on="ingredient_id")
    u = fact.merge(rec, on="menu_id")
    u["used"] = u["qty"] * u["qty_per_portion"]
    return (u.groupby(["ingredient_name", "unit"], as_index=False)["used"].sum()
            .sort_values("used", ascending=False))


# ------------------------------------------------------------------ insight
def generate_insights(d, fact, orders, branch_ids=None):
    """5 aturan bisnis -> daftar insight {level, title, detail, action}."""
    out = []

    # R1 Low Margin Alert
    m = menu_margin(d)
    low = m[m["margin"] < C.MARGIN_MIN]
    for r in low.itertuples():
        out.append(dict(level="danger", title=f"Low Margin Alert: {r.menu_name}",
                        detail=f"Margin {r.margin:.1%} < {C.MARGIN_MIN:.0%} "
                               f"(harga {rupiah(r.price)}, food cost {rupiah(r.food_cost)})",
                        action="Naikkan harga, kurangi porsi bahan, atau ganti bahan."))

    # R2 Low Stock Alert
    inv = inventory_status(d, branch_ids)
    for r in inv[inv["is_low"]].itertuples():
        out.append(dict(level="warning", title=f"Low Stock Alert: {r.ingredient_name} ({r.branch_name})",
                        detail=f"Stok {r.stock_qty:g} {r.unit} <= batas minimum {r.reorder_level:g} {r.unit}",
                        action="Buat pesanan pembelian ke pemasok."))

    # R3 Kitchen Delay Alert (per cabang)
    if len(orders):
        g = orders.groupby("branch_id")["prep_min"].apply(
            lambda s: (s.dropna() > C.PREP_LIMIT_MIN).mean())
        names = d["branches"].set_index("branch_id")["branch_name"]
        for b, pct in g.items():
            if pct > C.DELAY_TARGET:
                out.append(dict(level="warning", title=f"Kitchen Delay Alert: {names[b]}",
                                detail=f"Pesanan terlambat {pct:.1%} (target < {C.DELAY_TARGET:.0%})",
                                action="Tambah staf pada jam puncak dan periksa station yang lambat."))

    # R4 Revenue Drop Alert (hari terakhir vs rata-rata 7 hari sebelumnya)
    daily = fact.groupby("date")["revenue"].sum().sort_index()
    if len(daily) >= 8:
        last, prev = daily.iloc[-1], daily.iloc[-8:-1].mean()
        if prev > 0 and last < prev * (1 - C.REVENUE_DROP_PCT):
            drop = 1 - last / prev
            out.append(dict(level="danger", title="Revenue Drop Alert",
                            detail=f"Revenue {daily.index[-1]:%d %b} turun {drop:.1%} dari rata-rata 7 hari sebelumnya.",
                            action="Periksa cabang/jam yang turun dan jalankan promosi."))

    # R5 High Occupancy Notice
    occ = occupancy_by_hour(orders, d["branches"]) if len(orders) else pd.DataFrame()
    if len(occ):
        hi = occ[occ["occupancy"] > C.OCC_THRESHOLD]
        if len(hi):
            names = d["branches"].set_index("branch_id")["branch_name"]
            top = hi.groupby("branch_id").size().sort_values(ascending=False)
            for b, k in top.items():
                out.append(dict(level="info", title=f"High Occupancy Notice: {names[b]}",
                                detail=f"{k} slot jam melebihi okupansi {C.OCC_THRESHOLD:.0%}.",
                                action="Siapkan antrean dan staf tambahan pada jam tersebut."))
    return out


def rupiah(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")
