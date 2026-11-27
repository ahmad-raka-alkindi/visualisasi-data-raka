"""Pembersihan data (Bab IV.4). Menghasilkan data/clean/*.csv dan cleaning_log.csv.

Jalankan:  python -m src.cleaning
"""
import numpy as np
import pandas as pd

from .config import CLEAN_DIR, RAW_DIR

TABLES = ["branches", "tables", "menu", "menu_cost", "orders", "order_items",
          "ingredients", "inventory", "menu_ingredients", "feedback"]

SERVICE_MAP = {"dine in": "Dine-in", "dine-in": "Dine-in",
               "takeaway": "Takeaway", "delivery": "Delivery"}
MAX_PREP_MIN, MIN_PREP_MIN = 90, 1     # batas wajar waktu persiapan (menit)


def _parse_dt(series: pd.Series) -> pd.Series:
    """Parse dua format tanggal: ISO (yyyy-mm-dd) dan dd/mm/yyyy."""
    s = series.astype("string")
    slash = s.str.contains("/", na=False)
    iso = pd.to_datetime(s.where(~slash), format="%Y-%m-%d %H:%M:%S", errors="coerce")
    alt = pd.to_datetime(s.where(slash), format="%d/%m/%Y %H:%M", errors="coerce")
    return iso.fillna(alt)


def _to_int_amount(series: pd.Series) -> pd.Series:
    s = series.astype("string").str.replace(r"[^0-9\-]", "", regex=True)
    return pd.to_numeric(s, errors="coerce")


def clean(raw: dict):
    log = []

    def add(issue, before, technique, reason, after):
        log.append({"masalah": issue, "jumlah_ditemukan": int(before),
                    "teknik": technique, "alasan": reason, "jumlah_setelah": int(after)})

    o = raw["orders"].copy()
    fb = raw["feedback"].copy()

    # 1. Duplikat
    before = o.duplicated().sum()
    o = o.drop_duplicates().reset_index(drop=True)
    add("Data duplikat (orders)", before, "drop_duplicates",
        "Baris identik menggandakan revenue", o.duplicated().sum())
    add("order_id ganda setelah dedup", o["order_id"].duplicated().sum(),
        "periksa kunci", "order_id harus unik", o["order_id"].duplicated().sum())

    # 2. Format tidak konsisten
    fmt_dt = o["order_datetime"].astype("string").str.contains("/", na=False).sum()
    o["order_datetime"] = _parse_dt(o["order_datetime"]).astype("datetime64[ns]")
    add("Format tanggal order_datetime tidak konsisten", fmt_dt,
        "parse dua format -> datetime", "Agar bisa diurutkan dan difilter",
        o["order_datetime"].isna().sum())

    raw_sv = o["service_type"].astype("string")
    norm_sv = raw_sv.str.strip().str.lower().map(SERVICE_MAP)
    bad_sv = (raw_sv.notna() & (raw_sv != norm_sv)).sum()
    o["service_type"] = norm_sv.where(raw_sv.notna(), pd.NA)
    lower_br = (o["branch_id"] != o["branch_id"].str.upper()).sum()
    o["branch_id"] = o["branch_id"].str.upper().str.strip()
    add("Format teks tidak konsisten (service_type, branch_id)", bad_sv + lower_br,
        "strip + lower/upper + pemetaan nilai baku",
        "Satu kategori tidak boleh terpecah", 0)

    # 3. Tipe data salah
    amt_str = o["total_amount"].astype("string").str.contains("Rp", na=False).sum()
    o["total_amount"] = _to_int_amount(o["total_amount"])
    items = raw["order_items"].copy()
    calc = (items.assign(v=items.qty * items.unit_price).groupby("order_id")["v"].sum())
    o["total_amount"] = o["total_amount"].fillna(o["order_id"].map(calc))
    mismatch = (o["total_amount"] != o["order_id"].map(calc)).sum()
    o["total_amount"] = o["order_id"].map(calc).astype("Int64")
    add("Tipe data salah (total_amount berupa teks 'Rp ...')", amt_str,
        "hapus simbol -> int; hitung ulang dari order_items",
        "Revenue harus numerik dan konsisten dengan item", mismatch)

    for c in ("prep_start", "prep_end", "served_at"):
        o[c] = pd.to_datetime(o[c], errors="coerce").astype("datetime64[ns]")

    # 4. Nilai kosong
    done = o["status"] == "Selesai"
    miss_sv = o["service_type"].isna().sum()
    has_table = o["table_id"].notna()
    o.loc[o["service_type"].isna() & has_table, "service_type"] = "Dine-in"
    mode_non_dine = o.loc[~has_table, "service_type"].mode().iat[0]
    o.loc[o["service_type"].isna(), "service_type"] = mode_non_dine
    add("Nilai kosong service_type", miss_sv, "imputasi: ada table_id -> Dine-in, lainnya -> modus",
        "Meja hanya dipakai dine-in", o["service_type"].isna().sum())

    # 5. Outlier waktu persiapan
    prep = (o["prep_end"] - o["prep_start"]).dt.total_seconds() / 60
    out_mask = done & prep.notna() & ((prep > MAX_PREP_MIN) | (prep < MIN_PREP_MIN))
    miss_pe = (done & o["prep_end"].isna()).sum()
    o.loc[out_mask, "prep_end"] = pd.NaT
    to_fix = done & o["prep_end"].isna()
    o["_hr"] = o["order_datetime"].dt.hour
    med = (o.assign(p=(o["prep_end"] - o["prep_start"]).dt.total_seconds() / 60)
           .groupby(["branch_id", "_hr"])["p"].median())
    fill = o.loc[to_fix].apply(lambda r: med.get((r["branch_id"], r["_hr"]), np.nan), axis=1)
    fill = fill.fillna(med.median())
    o.loc[to_fix, "prep_end"] = (o.loc[to_fix, "prep_start"]
                                 + pd.to_timedelta(fill, unit="m")).dt.round("s").astype("datetime64[ns]")
    handover = (o["served_at"] - (o["prep_end"].where(~to_fix))).dt.total_seconds()
    o = o.drop(columns="_hr")
    add("Nilai kosong prep_end (pesanan selesai)", miss_pe,
        "imputasi median per cabang dan jam", "Median tahan terhadap outlier",
        (done & o["prep_end"].isna()).sum())
    add("Outlier tidak wajar (waktu persiapan <1 atau >90 menit)", out_mask.sum(),
        "ganti dengan median cabang-jam", "Nilai mustahil, bukan kejadian nyata",
        (((o["prep_end"] - o["prep_start"]).dt.total_seconds() / 60 > MAX_PREP_MIN)
         & done).sum())

    # served_at harus setelah prep_end
    bad = o["served_at"].notna() & (o["served_at"] < o["prep_end"])
    o.loc[bad, "served_at"] = o.loc[bad, "prep_end"] + pd.Timedelta(minutes=3)

    # feedback
    miss_r = fb["rating"].isna().sum()
    fb = fb.dropna(subset=["rating"]).copy()
    fb["rating"] = fb["rating"].astype(int)
    add("Nilai kosong rating (feedback)", miss_r, "hapus baris",
        "Rating tidak bisa ditebak tanpa bias", fb["rating"].isna().sum())

    # metrik turunan baris-order
    o["prep_min"] = (o["prep_end"] - o["prep_start"]).dt.total_seconds() / 60
    o["wait_min"] = (o["prep_start"] - o["order_datetime"]).dt.total_seconds() / 60
    o["handover_min"] = (o["served_at"] - o["prep_end"]).dt.total_seconds() / 60

    result = dict(raw)
    result["orders"], result["feedback"] = o, fb
    return result, pd.DataFrame(log)


def load_raw():
    return {t: pd.read_csv(RAW_DIR / f"{t}.csv", keep_default_na=True) for t in TABLES}


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    cleaned, log = clean(load_raw())
    for name, df in cleaned.items():
        df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)
    log.to_csv(CLEAN_DIR / "cleaning_log.csv", index=False)
    print(log.to_string(index=False))
    print("\nData bersih tersimpan di", CLEAN_DIR)


if __name__ == "__main__":
    main()
