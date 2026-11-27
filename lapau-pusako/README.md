# Lapau Pusako - Dashboard Restoran (Proyek Akhir Visualisasi Data DIF61143)

Tagline: **Urusan paruik jan salah piliah!**
Dashboard interaktif (Streamlit + Plotly) untuk restoran fiktif Minangkabau dengan 3 cabang. Semua data bersifat sintetis.

## Cara menjalankan
Persyaratan: Python 3.10+ (diuji di 3.12).

```bash
pip install -r requirements.txt
python -m src.generate_data     # 1. buat dataset mentah (data/raw)
python -m src.cleaning          # 2. bersihkan (data/clean + cleaning_log.csv)
streamlit run app/main.py       # 3. jalankan dashboard
python -m pytest -q tests       # pengujian (opsional)
python reports/make_static_figures.py   # gambar Matplotlib/Seaborn untuk laporan
```
Data mentah dan bersih sudah disertakan, jadi langkah 1-2 boleh dilewati. Letakkan logo Anda di `assets/logo.png` agar tampil di sidebar.

## Struktur
```
data/raw, data/clean   dataset (10 tabel) + cleaning_log.csv
src/config.py          palet brand (BRAND), ambang aturan bisnis, parameter data
src/generate_data.py   generator dataset + penyuntik data kotor (seed 42)
src/cleaning.py        pembersihan + log (Tabel 4.4 laporan)
src/metrics.py         metrik turunan, KPI, okupansi, 5 aturan insight
src/charts.py          17 visualisasi Plotly (V-01 ... V-17)
app/main.py            dashboard 7 modul, 4 filter, 6 KPI, panel insight
tests/                 pengujian validasi metrik dan filter (Bab VII)
reports/               gambar statis Matplotlib/Seaborn
```

## Pemenuhan syarat template
| Syarat | Terpenuhi |
|---|---|
| Modul >= 6 | 7: Overview, Orders, Tables, Kitchen, Inventory, Sales & Reports, Food Cost & Profit |
| Data >= 500 baris, >= 7 hari, >= 3 tabel relasi | 4.040 baris orders (mentah), 30 hari, 10 tabel |
| Visualisasi kualitatif >= 2 | V-01 word cloud, V-02 diagram alur proses |
| Visualisasi kuantitatif >= 5 | V-03 ... V-16 (14 grafik) |
| Visualisasi geografis >= 1 | V-17 peta cabang dan asal pelanggan |
| Filter >= 3, KPI >= 6 | Tanggal, cabang, kategori (+ layanan); 6 KPI |
| Insight otomatis >= 4 aturan | 5: Low Margin, Low Stock, Kitchen Delay, Revenue Drop, High Occupancy |

## Skema tabel
branches, tables, menu, menu_cost, orders, order_items, ingredients, inventory, menu_ingredients, feedback.
Relasi: branches 1-N tables/orders/inventory; tables 1-N orders; orders 1-N order_items; menu 1-N order_items; menu 1-1 menu_cost; menu N-N ingredients (menu_ingredients); orders 1-0..1 feedback.

## Catatan data sintetis
- `menu_cost.food_cost` adalah biaya standar per porsi (sudah termasuk biaya tak langsung), tidak dihitung dari harga bahan di `ingredients`.
- Dendeng Balado dan Gulai Tunjang sengaja bermargin < 25%; 4 bahan sengaja di bawah batas minimum; BR002 sengaja paling lambat.
- Data kotor yang disuntikkan: duplikat, format tanggal/teks, total_amount bertipe teks, nilai kosong, outlier waktu persiapan.
