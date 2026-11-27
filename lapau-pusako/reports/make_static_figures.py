"""Gambar statis Matplotlib + Seaborn untuk laporan (perbandingan di Bab VI.1).

Jalankan dari root proyek:  python reports/make_static_figures.py
Hasil: reports/fig_*.png
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from src import config as C
from src import metrics as M

B = C.BRAND
sns.set_theme(style="whitegrid", rc={"axes.facecolor": B["cream"], "figure.facecolor": "white"})
d = M.load_clean()
fact, orders = M.build_fact(d)
out = ROOT / "reports"

# 1. Histogram + KDE waktu persiapan (Seaborn)
fig, ax = plt.subplots(figsize=(8, 4))
sns.histplot(orders["prep_min"].dropna(), bins=40, kde=True, color=B["primary"], ax=ax)
ax.axvline(C.PREP_LIMIT_MIN, color=B["danger"], ls="--", label=f"Batas {C.PREP_LIMIT_MIN} menit")
ax.set(title="Distribusi waktu persiapan pesanan", xlabel="Menit", ylabel="Jumlah pesanan")
ax.legend()
fig.tight_layout(); fig.savefig(out / "fig_hist_prep.png", dpi=150); plt.close(fig)

# 2. Box plot per cabang (Seaborn)
fig, ax = plt.subplots(figsize=(8, 4))
sns.boxplot(data=orders, x="branch_id", y="prep_min", hue="service_type",
            palette=[B["primary"], B["secondary"], B["success"]], ax=ax)
ax.axhline(C.PREP_LIMIT_MIN, color=B["danger"], ls="--")
ax.set(title="Waktu persiapan per cabang dan layanan", xlabel="Cabang", ylabel="Menit")
fig.tight_layout(); fig.savefig(out / "fig_box_prep.png", dpi=150); plt.close(fig)

# 3. Scatter nilai vs waktu persiapan (Matplotlib)
fig, ax = plt.subplots(figsize=(8, 4))
s = orders.dropna(subset=["prep_min"]).sample(1200, random_state=1)
ax.scatter(s["total_amount"], s["prep_min"], s=10, alpha=.5, color=B["primary"])
ax.axhline(C.PREP_LIMIT_MIN, color=B["danger"], ls="--")
ax.set(title="Nilai pesanan vs waktu persiapan", xlabel="Nilai pesanan (Rp)", ylabel="Menit")
fig.tight_layout(); fig.savefig(out / "fig_scatter.png", dpi=150); plt.close(fig)

# 4. Korelasi rating vs keterlambatan (Seaborn)
fb = d["feedback"].merge(orders[["order_id", "prep_min"]], on="order_id")
fig, ax = plt.subplots(figsize=(6, 4))
sns.boxplot(data=fb, x="rating", y="prep_min", color=B["secondary"], ax=ax)
ax.set(title="Rating pelanggan vs waktu persiapan", xlabel="Rating", ylabel="Menit")
fig.tight_layout(); fig.savefig(out / "fig_rating_prep.png", dpi=150); plt.close(fig)
print("Gambar tersimpan di", out)
