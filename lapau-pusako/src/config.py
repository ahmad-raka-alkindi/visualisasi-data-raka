"""Konfigurasi terpusat proyek Lapau Pusako (palet brand, aturan bisnis, path)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
ASSETS_DIR = ROOT / "assets"
REPORTS_DIR = ROOT / "reports"

# ---------- Design token brand (Bab V.3) ----------
BRAND = {
    "primary": "#641E24",    # maroon
    "secondary": "#D6A84B",  # gold
    "dark": "#25211E",       # black
    "cream": "#F3E8D2",      # cream
    "success": "#3E7B4F",
    "warning": "#D6A84B",
    "danger": "#B3261E",
    "neutral": "#8A817A",
}
# Urutan warna seri kategorikal (kontras baik di latar krem)
COLORWAY = ["#641E24", "#D6A84B", "#3E7B4F", "#25211E", "#8A817A", "#B3643C"]

# ---------- Aturan bisnis (Bab I.7) ----------
MARGIN_MIN = 0.25          # Low Margin Alert bila margin menu < 25%
PREP_LIMIT_MIN = 15        # pesanan terlambat bila waktu persiapan > 15 menit
DELAY_TARGET = 0.10        # target pesanan terlambat < 10%
PREP_TARGET_MIN = 15       # target rata-rata persiapan <= 15 menit
REVENUE_DROP_PCT = 0.15    # Revenue Drop Alert bila turun > 15% vs rata-rata 7 hari
OCC_THRESHOLD = 0.70       # High Occupancy Notice bila okupansi > 70%
PROFIT_MARGIN_TARGET = 0.25

# ---------- Parameter data sintetis ----------
SEED = 42
START_DATE = "2026-10-27"  # 30 hari: 27 Okt - 25 Nov 2026
N_DAYS = 30
N_ORDERS_TARGET = 4000
OPEN_HOUR, CLOSE_HOUR = 10, 22
