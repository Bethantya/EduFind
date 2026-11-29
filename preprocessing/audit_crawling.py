
import json
from pathlib import Path
import pandas as pd

# Lokasi JSON otomatis mengikuti struktur repository
BASE_DIR = Path(__file__).resolve().parent.parent
FILE_PATH = BASE_DIR / "dataset" / "raw" / "hasil_crawling.json"

with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)

# Mengantisipasi JSON berbentuk dictionary
if isinstance(data, dict):
    for key in ["documents", "data", "results"]:
        if key in data and isinstance(data[key], list):
            data = data[key]
            break

df = pd.DataFrame(data)

print("========== AUDIT HASIL CRAWLING ==========")

print("\nJumlah dokumen:", len(df))
print("\nKolom dataset:")
print(df.columns.tolist())

print("\nJumlah data kosong:")
print(df.isnull().sum())

if "url" in df.columns:
    print("\nURL duplikat:", df["url"].duplicated().sum())

if "title" in df.columns:
    print("\nJudul kosong:", df["title"].isna().sum())

if "content" in df.columns:
    print("\nKonten kosong:", df["content"].isna().sum())

    panjang = df["content"].fillna("").astype(str).str.len()

    print("\nRata-rata panjang konten:", round(panjang.mean(), 2))
    print("Konten kurang dari 100 karakter:", (panjang < 100).sum())

# Memeriksa dokumen dengan konten pendek
pendek = df[panjang < 100]

print("\n========== DOKUMEN PENDEK ==========")
print("Jumlah:", len(pendek))

for _, row in pendek.iterrows():
    print("\nDoc ID:", row["doc_id"])
    print("Judul:", row["title"])
    print("Panjang konten:", len(str(row["content"])))
    print("Konten:", row["content"][:200])
    print("URL:", row["url"])


print("\n========== AUDIT SELESAI ==========")
