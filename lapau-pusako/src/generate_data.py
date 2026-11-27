"""Generator dataset sintetis Lapau Pusako (Bab IV.1).

Menghasilkan 10 tabel relasional ke data/raw/ dengan seed tetap.
Data sengaja "dikotori" (nilai kosong, duplikat, tipe salah, outlier,
format tidak konsisten) agar tahap Data Cleaning (4.4) bermakna.

Jalankan:  python -m src.generate_data
"""
import numpy as np
import pandas as pd

from .config import (N_DAYS, N_ORDERS_TARGET, OPEN_HOUR, RAW_DIR, SEED,
                     START_DATE)

# ------------------------------------------------------------------ master
BRANCHES = pd.DataFrame([
    ("BR001", "Lapau Pusako", "Padang Barat", -0.9492, 100.3543, 15),
    ("BR002", "Lapau Pusako Duo", "Padang Timur", -0.9470, 100.3680, 12),
    ("BR003", "Lapau Pusako Tigo", "Limau Manis", -0.9150, 100.4600, 10),
], columns=["branch_id", "branch_name", "area", "latitude", "longitude", "table_count"])

BRANCH_WEIGHT = {"BR001": 0.45, "BR002": 0.33, "BR003": 0.22}
# BR002 dibuat sedikit lebih lambat agar alert keterlambatan bermakna
BRANCH_SLOW = {"BR001": 1.00, "BR002": 1.18, "BR003": 1.05}

# menu_id, nama, kategori, harga, station, waktu dasar (menit), bobot pilih, food_cost
MENU_ROWS = [
    ("M01", "Rendang Daging", "Makanan Utama", 28000, "Kuah", 9, 18, 12500),
    ("M02", "Ayam Pop", "Makanan Utama", 25000, "Goreng", 10, 16, 11000),
    ("M03", "Dendeng Balado", "Makanan Utama", 27000, "Grill", 11, 9, 21000),   # margin rendah
    ("M04", "Gulai Tunjang", "Makanan Utama", 30000, "Kuah", 12, 7, 23500),     # margin rendah
    ("M05", "Ikan Asam Padeh", "Makanan Utama", 25000, "Goreng", 10, 8, 12000),
    ("M06", "Ayam Gulai", "Makanan Utama", 23000, "Kuah", 8, 11, 10500),
    ("M07", "Telur Dadar Padang", "Lauk Pendamping", 12000, "Goreng", 6, 9, 4500),
    ("M08", "Perkedel Kentang", "Lauk Pendamping", 8000, "Goreng", 5, 7, 3000),
    ("M09", "Teh Talua", "Minuman", 15000, "Bar", 3, 6, 5500),
    ("M10", "Es Teh Manis", "Minuman", 6000, "Bar", 3, 22, 1500),
    ("M11", "Kopi Talua", "Minuman", 15000, "Bar", 3, 5, 5500),
]
MENU = pd.DataFrame(MENU_ROWS, columns=[
    "menu_id", "menu_name", "category", "price", "station", "base_prep_min",
    "pick_weight", "food_cost"])

# ingredient_id, nama, satuan, harga satuan
INGREDIENTS = pd.DataFrame([
    ("ING01", "Daging Sapi", "kg", 135000), ("ING02", "Ayam", "kg", 38000),
    ("ING03", "Tunjang", "kg", 70000), ("ING04", "Ikan", "kg", 45000),
    ("ING05", "Telur", "butir", 2200), ("ING06", "Kentang", "kg", 16000),
    ("ING07", "Cabai Merah", "kg", 55000), ("ING08", "Santan", "liter", 22000),
    ("ING09", "Beras", "kg", 14000), ("ING10", "Bumbu Dasar", "kg", 40000),
    ("ING11", "Teh", "kg", 60000), ("ING12", "Kopi", "kg", 90000),
    ("ING13", "Gula", "kg", 17000), ("ING14", "Minyak Goreng", "liter", 18000),
    ("ING15", "Jeruk Nipis", "kg", 25000),
], columns=["ingredient_id", "ingredient_name", "unit", "unit_cost"])

# menu_id -> {ingredient_id: qty per porsi}
RECIPE = {
    "M01": {"ING01": .12, "ING08": .05, "ING10": .03, "ING07": .02, "ING09": .15},
    "M02": {"ING02": .15, "ING10": .02, "ING14": .03, "ING09": .15},
    "M03": {"ING01": .10, "ING07": .04, "ING14": .03, "ING09": .15},
    "M04": {"ING03": .15, "ING08": .06, "ING10": .03, "ING07": .02, "ING09": .15},
    "M05": {"ING04": .15, "ING07": .03, "ING10": .02, "ING15": .01, "ING09": .15},
    "M06": {"ING02": .15, "ING08": .05, "ING10": .03, "ING09": .15},
    "M07": {"ING05": 2, "ING14": .02},
    "M08": {"ING06": .10, "ING05": .5, "ING14": .03},
    "M09": {"ING11": .005, "ING05": 1, "ING13": .02},
    "M10": {"ING11": .005, "ING13": .02, "ING15": .005},
    "M11": {"ING12": .01, "ING05": 1, "ING13": .02},
}

DISTRICTS = {  # kecamatan: (lat, lon, bobot per cabang BR001/BR002/BR003)
    "Padang Barat": (-0.9500, 100.3500, (.30, .08, .02)),
    "Padang Timur": (-0.9490, 100.3650, (.20, .30, .04)),
    "Padang Utara": (-0.9230, 100.3500, (.14, .10, .06)),
    "Padang Selatan": (-0.9800, 100.3700, (.10, .06, .03)),
    "Nanggalo": (-0.9100, 100.3700, (.06, .16, .08)),
    "Kuranji": (-0.9300, 100.3900, (.06, .14, .10)),
    "Lubuk Begalung": (-0.9700, 100.3900, (.05, .08, .05)),
    "Pauh": (-0.9300, 100.4400, (.03, .05, .28)),
    "Koto Tangah": (-0.8700, 100.3600, (.03, .02, .12)),
    "Lubuk Kilangan": (-1.0000, 100.4200, (.03, .01, .22)),
}

REVIEW_POS = [
    "Rendangnya empuk dan bumbunya meresap", "Rasanya otentik, mirip masakan rumah",
    "Pelayanan ramah dan tempatnya nyaman", "Porsi pas dan harga terjangkau",
    "Ayam pop-nya gurih dan sambalnya mantap", "Kopi talua enak dan hangat",
    "Suasana tradisional yang bersih dan nyaman", "Makanan datang cepat dan masih panas",
    "Gulai tunjang kental dan lezat", "Teh talua favorit, wajib coba",
]
REVIEW_NEG = [
    "Pesanan datang terlalu lama", "Menunggu lama padahal tidak terlalu ramai",
    "Dendeng balado agak keras dan lambat disajikan", "Antrean panjang saat jam makan siang",
    "Gulai kurang panas karena lama disajikan", "Pelayanan lambat, perlu ditingkatkan",
    "Harga agak mahal untuk porsinya", "Menu yang dipesan sempat habis",
]
REVIEW_NEU = [
    "Lumayan, rasanya standar", "Cukup enak tapi tempat agak ramai",
    "Rasa oke, pelayanan biasa saja", "Tidak buruk, mungkin kembali lagi",
]

PREP_SCALE = 0.74  # kalibrasi agar keterlambatan realistis (10-18%)

HOUR_WEIGHT = {  # profil jam: puncak makan siang dan makan malam
    10: 3, 11: 8, 12: 18, 13: 16, 14: 8, 15: 4, 16: 4, 17: 7,
    18: 13, 19: 15, 20: 11, 21: 5,
}


def _tables():
    rows = []
    for b in BRANCHES.itertuples():
        for i in range(1, b.table_count + 1):
            cap = [2, 4, 4, 6][i % 4]
            area = "Outdoor" if i % 5 == 0 else "Indoor"
            rows.append((f"T-{b.branch_id}-{i:02d}", b.branch_id, cap, area))
    return pd.DataFrame(rows, columns=["table_id", "branch_id", "capacity", "area"])


def _day_weights(dates):
    w = []
    for d in dates:
        base = 1.0
        if d.weekday() >= 5:      # Sabtu/Minggu lebih ramai
            base *= 1.30
        elif d.weekday() == 4:    # Jumat sedikit naik
            base *= 1.10
        w.append(base)
    w = np.array(w)
    return w / w.sum()


def generate(seed=SEED):
    rng = np.random.default_rng(seed)
    dates = pd.date_range(START_DATE, periods=N_DAYS, freq="D")
    tables = _tables()

    # ---------------- orders ----------------
    day_w = _day_weights(dates)
    n = N_ORDERS_TARGET
    branch_ids = rng.choice(list(BRANCH_WEIGHT), size=n, p=list(BRANCH_WEIGHT.values()))
    day_idx = rng.choice(N_DAYS, size=n, p=day_w)
    hours = rng.choice(list(HOUR_WEIGHT), size=n,
                       p=np.array(list(HOUR_WEIGHT.values())) / sum(HOUR_WEIGHT.values()))
    minutes = rng.integers(0, 60, size=n)
    seconds = rng.integers(0, 60, size=n)
    order_dt = (dates[day_idx] + pd.to_timedelta(hours, unit="h")
                + pd.to_timedelta(minutes, unit="m") + pd.to_timedelta(seconds, unit="s"))
    service = rng.choice(["Dine-in", "Takeaway", "Delivery"], size=n, p=[.55, .25, .20])
    status = rng.choice(["Selesai", "Dibatalkan"], size=n, p=[.965, .035])

    orders = pd.DataFrame({
        "branch_id": branch_ids, "order_datetime": order_dt,
        "service_type": service, "status": status,
    }).sort_values("order_datetime").reset_index(drop=True)
    orders.insert(0, "order_id", [f"ORD{i:05d}" for i in range(1, n + 1)])

    # asal pelanggan (kecamatan) bergantung cabang
    names = list(DISTRICTS)
    bidx = {"BR001": 0, "BR002": 1, "BR003": 2}
    orders["customer_district"] = [
        rng.choice(names, p=np.array([DISTRICTS[k][2][bidx[b]] for k in names])
                   / sum(DISTRICTS[k][2][bidx[b]] for k in names))
        for b in orders["branch_id"]]

    # ---------------- order_items ----------------
    menu_p = MENU["pick_weight"] / MENU["pick_weight"].sum()
    price = MENU.set_index("menu_id")["price"]
    base = MENU.set_index("menu_id")["base_prep_min"]
    item_rows, prep_info = [], {}
    k = 0
    for o in orders.itertuples():
        n_items = int(rng.choice([1, 2, 3, 4, 5], p=[.15, .32, .30, .15, .08]))
        chosen = list(dict.fromkeys(rng.choice(MENU["menu_id"], size=n_items, p=menu_p)))
        base_prep = 0
        for m in chosen:
            k += 1
            qty = int(rng.choice([1, 2, 3], p=[.70, .24, .06]))
            item_rows.append((f"OI{k:06d}", o.order_id, m, qty, int(price[m])))
            base_prep = max(base_prep, base[m])
        prep_info[o.order_id] = base_prep + 0.6 * len(chosen)
    items = pd.DataFrame(item_rows, columns=[
        "order_item_id", "order_id", "menu_id", "qty", "unit_price"])
    totals = (items.assign(v=items.qty * items.unit_price).groupby("order_id")["v"].sum())
    orders["total_amount"] = orders["order_id"].map(totals).astype(int)

    # ---------------- waktu persiapan ----------------
    peak = orders["order_datetime"].dt.hour.map(
        lambda h: 1.35 if h in (12, 13) else (1.25 if h in (19, 20) else 1.0))
    wk = (orders["order_datetime"].dt.weekday >= 5).map({True: 1.08, False: 1.0})
    mult = peak * wk * orders["branch_id"].map(BRANCH_SLOW)
    noise = rng.lognormal(mean=0.0, sigma=0.22, size=n)
    prep = orders["order_id"].map(prep_info) * mult * noise * PREP_SCALE
    wait = rng.uniform(0.5, 3.0, size=n) * peak
    orders["prep_start"] = orders["order_datetime"] + pd.to_timedelta(wait, unit="m")
    orders["prep_end"] = orders["prep_start"] + pd.to_timedelta(prep, unit="m")
    handover = np.where(orders["service_type"] == "Delivery",
                        rng.uniform(10, 25, n), rng.uniform(1, 5, n))
    orders["served_at"] = orders["prep_end"] + pd.to_timedelta(handover, unit="m")
    cancelled = orders["status"] == "Dibatalkan"
    orders.loc[cancelled, ["prep_start", "prep_end", "served_at"]] = pd.NaT

    # meja untuk dine-in
    orders["table_id"] = None
    orders["seated_minutes"] = np.nan
    dine = orders["service_type"].eq("Dine-in")
    for b, grp in orders[dine].groupby("branch_id"):
        tids = tables.loc[tables.branch_id == b, "table_id"].to_numpy()
        orders.loc[grp.index, "table_id"] = rng.choice(tids, size=len(grp))
    orders.loc[dine, "seated_minutes"] = rng.integers(55, 100, size=int(dine.sum()))
    orders["payment_method"] = rng.choice(["QRIS", "Tunai", "Debit"], size=n, p=[.50, .35, .15])

    # ---------------- feedback ----------------
    done = orders[~cancelled].copy()
    fb = done.sample(frac=0.42, random_state=seed)
    pm = (fb["prep_end"] - fb["prep_start"]).dt.total_seconds() / 60
    rating = np.clip(np.round(4.7 - 0.16 * np.clip(pm - 12, 0, None)
                              + rng.normal(0, 0.55, len(fb))), 1, 5).astype(int)
    texts = []
    for r in rating:
        pool = REVIEW_POS if r >= 4 else (REVIEW_NEU if r == 3 else REVIEW_NEG)
        texts.append(rng.choice(pool))
    feedback = pd.DataFrame({
        "feedback_id": [f"FB{i:04d}" for i in range(1, len(fb) + 1)],
        "order_id": fb["order_id"].to_numpy(), "rating": rating, "review_text": texts})

    # ---------------- inventory ----------------
    use = (items.merge(orders[["order_id", "branch_id"]], on="order_id")
           .merge(pd.DataFrame([(m, i, q) for m, d in RECIPE.items() for i, q in d.items()],
                               columns=["menu_id", "ingredient_id", "qpp"]), on="menu_id"))
    use["used"] = use["qty"] * use["qpp"]
    used = use.groupby(["branch_id", "ingredient_id"])["used"].sum()
    inv_rows, j = [], 0
    forced_low = {("BR001", "ING01"), ("BR002", "ING07"), ("BR003", "ING08"), ("BR002", "ING02")}
    for b in BRANCHES["branch_id"]:
        for ing in INGREDIENTS.itertuples():
            j += 1
            daily = used.get((b, ing.ingredient_id), 0) / N_DAYS
            reorder = round(daily * 3, 1)                # cukup untuk 3 hari
            stock = round(daily * rng.uniform(4, 9), 1)  # normal: 4-9 hari
            if (b, ing.ingredient_id) in forced_low:
                stock = round(reorder * rng.uniform(0.3, 0.8), 1)
            if ing.ingredient_id in ("ING09", "ING13") and b == "BR003":
                stock = round(daily * 16, 1)             # stok berlebih
            inv_rows.append((f"INV{j:03d}", b, ing.ingredient_id, stock, reorder))
    inventory = pd.DataFrame(inv_rows, columns=[
        "inventory_id", "branch_id", "ingredient_id", "stock_qty", "reorder_level"])
    menu_ing = pd.DataFrame([(m, i, q) for m, d in RECIPE.items() for i, q in d.items()],
                            columns=["menu_id", "ingredient_id", "qty_per_portion"])

    menu = MENU[["menu_id", "menu_name", "category", "price", "station"]].copy()
    menu_cost = MENU[["menu_id", "food_cost"]].copy()
    return {
        "branches": BRANCHES, "tables": tables, "menu": menu, "menu_cost": menu_cost,
        "orders": orders, "order_items": items, "ingredients": INGREDIENTS,
        "inventory": inventory, "menu_ingredients": menu_ing, "feedback": feedback,
    }


def make_dirty(tables, seed=SEED):
    """Suntik masalah kualitas data hanya pada tabel orders & feedback."""
    rng = np.random.default_rng(seed + 1)
    o = tables["orders"].copy()
    fb = tables["feedback"].copy()
    n = len(o)

    # 1) format tanggal tidak konsisten (5% memakai dd/mm/yyyy HH:MM)
    s = o["order_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S").astype(object)
    alt = rng.choice(n, size=int(n * 0.05), replace=False)
    s.iloc[alt] = o["order_datetime"].iloc[alt].dt.strftime("%d/%m/%Y %H:%M").to_numpy()
    o["order_datetime"] = s
    for c in ("prep_start", "prep_end", "served_at"):
        o[c] = o[c].dt.strftime("%Y-%m-%d %H:%M:%S")

    # 2) format teks tidak konsisten (service_type & branch_id)
    o["service_type"] = o["service_type"].astype(object)
    i = rng.choice(n, size=int(n * 0.06), replace=False)
    o.loc[o.index[i], "service_type"] = [
        rng.choice(["dine in", "DINE-IN", "takeaway ", "delivery", "TAKEAWAY"]) for _ in i]
    o["branch_id"] = o["branch_id"].astype(object)
    i = rng.choice(n, size=int(n * 0.02), replace=False)
    o.loc[o.index[i], "branch_id"] = o.loc[o.index[i], "branch_id"].str.lower()

    # 3) tipe data salah: total_amount berupa teks "Rp 61.000"
    o["total_amount"] = o["total_amount"].astype(object)
    i = rng.choice(n, size=int(n * 0.03), replace=False)
    o.loc[o.index[i], "total_amount"] = [
        "Rp " + f"{int(v):,}".replace(",", ".") for v in o.loc[o.index[i], "total_amount"]]

    # 4) nilai kosong: service_type (1,5%) dan prep_end pesanan selesai (1,2%)
    i = rng.choice(n, size=int(n * 0.015), replace=False)
    o.loc[o.index[i], "service_type"] = None
    ok = o.index[o["status"] == "Selesai"]
    i = rng.choice(ok, size=int(n * 0.012), replace=False)
    o.loc[i, "prep_end"] = None
    j = rng.choice(len(fb), size=int(len(fb) * 0.03), replace=False)
    fb["rating"] = fb["rating"].astype(float)
    fb.loc[fb.index[j], "rating"] = np.nan

    # 5) outlier tidak wajar pada prep_end (negatif / > 3 jam)
    ok = o.index[(o["status"] == "Selesai") & o["prep_end"].notna()]
    i = rng.choice(ok, size=int(n * 0.008), replace=False)
    for idx in i:
        st = pd.Timestamp(o.at[idx, "prep_start"])
        delta = rng.choice([-30, 190, 240, 300])
        o.at[idx, "prep_end"] = (st + pd.Timedelta(minutes=int(delta))).strftime("%Y-%m-%d %H:%M:%S")

    # 6) duplikat (1% baris orders disalin persis)
    dup = o.sample(frac=0.01, random_state=seed)
    o = pd.concat([o, dup], ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)

    out = dict(tables)
    out["orders"], out["feedback"] = o, fb
    return out


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    clean_ref = generate()
    dirty = make_dirty(clean_ref)
    for name, df in dirty.items():
        df.to_csv(RAW_DIR / f"{name}.csv", index=False)
    print("Dataset mentah tersimpan di", RAW_DIR)
    for name, df in dirty.items():
        print(f"  {name:18s} {len(df):>6,d} baris")


if __name__ == "__main__":
    main()
