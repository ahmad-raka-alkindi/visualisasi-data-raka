"""Pengujian validasi akurasi data dan metrik (Bab VII.2) + fungsional filter."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import pytest

from src import config as C
from src import metrics as M


@pytest.fixture(scope="module")
def data():
    d = M.load_clean()
    fact, orders = M.build_fact(d)
    return d, fact, orders


def test_syarat_minimum_dataset(data):
    d, fact, orders = data
    assert len(d["orders"]) >= 500
    assert (d["orders"]["order_datetime"].max() - d["orders"]["order_datetime"].min()).days + 1 >= 7
    assert len(d) >= 3


def test_kunci_unik_dan_relasi(data):
    d, _, _ = data
    assert d["orders"]["order_id"].is_unique
    assert set(d["order_items"]["order_id"]) <= set(d["orders"]["order_id"])
    assert set(d["order_items"]["menu_id"]) <= set(d["menu"]["menu_id"])
    assert set(d["orders"]["branch_id"]) <= set(d["branches"]["branch_id"])


def test_total_amount_sama_dengan_item(data):
    d, _, _ = data
    calc = (d["order_items"].assign(v=lambda x: x.qty * x.unit_price)
            .groupby("order_id")["v"].sum())
    o = d["orders"].set_index("order_id")["total_amount"]
    assert (o == calc.reindex(o.index)).all()


def test_revenue_kpi_cocok_hitung_manual(data):
    d, fact, orders = data
    k = M.compute_kpis(fact, orders)
    done = d["orders"][d["orders"]["status"] == "Selesai"]
    assert k["total_revenue"] == done["total_amount"].sum()
    assert k["total_orders"] == done["order_id"].nunique()
    assert k["aov"] == pytest.approx(done["total_amount"].sum() / len(done))


def test_delayed_dan_prep(data):
    _, fact, orders = data
    k = M.compute_kpis(fact, orders)
    prep = orders["prep_min"].dropna()
    assert k["avg_prep"] == pytest.approx(prep.mean())
    assert k["delayed_pct"] == pytest.approx((prep > C.PREP_LIMIT_MIN).mean())
    assert prep.between(1, 90).all()


def test_filter_cabang_mengubah_kpi(data):
    _, fact, orders = data
    all_k = M.compute_kpis(fact, orders)
    one = fact[fact["branch_id"] == "BR001"]
    k1 = M.compute_kpis(one, orders)
    assert 0 < k1["total_revenue"] < all_k["total_revenue"]


def test_filter_tanggal(data):
    _, fact, orders = data
    sub = fact[fact["date"] <= fact["date"].min() + pd.Timedelta(days=6)]
    assert sub["date"].nunique() == 7


def test_margin_dan_alert_margin_rendah(data):
    d, fact, orders = data
    m = M.menu_margin(d)
    assert (m["margin"] == (m["price"] - m["food_cost"]) / m["price"]).all()
    titles = [i["title"] for i in M.generate_insights(d, fact, orders)]
    for name in m[m["margin"] < C.MARGIN_MIN]["menu_name"]:
        assert f"Low Margin Alert: {name}" in titles


def test_empat_aturan_insight_minimal(data):
    d, fact, orders = data
    kinds = {i["title"].split(":")[0] for i in M.generate_insights(d, fact, orders)}
    assert {"Low Margin Alert", "Low Stock Alert", "Kitchen Delay Alert"} <= kinds
    assert "High Occupancy Notice" in kinds or "Revenue Drop Alert" in kinds


def test_okupansi_dalam_rentang(data):
    d, _, orders = data
    occ = M.occupancy_by_hour(orders, d["branches"])
    assert occ["occupancy"].between(0, 1).all()
