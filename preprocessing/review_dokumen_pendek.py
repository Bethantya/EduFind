
import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT = BASE_DIR / "dataset" / "raw" / "hasil_crawling.json"
OUTPUT = BASE_DIR / "dataset" / "cleaned" / "dokumen_pendek_review.csv"

with open(INPUT, "r", encoding="utf-8") as file:
    data = json.load(file)

if isinstance(data, dict):
    for key in ["documents", "data", "results"]:
        if key in data and isinstance(data[key], list):
            data = data[key]
            break

df = pd.DataFrame(data)

df["panjang_konten"] = (
    df["content"].fillna("").astype(str).str.len()
)

# Mengambil dokumen dengan konten kurang dari 100 karakter
review = df[df["panjang_konten"] < 100].copy()

# Menyimpan daftar untuk pemeriksaan manual
kolom = [
    "doc_id",
    "title",
    "content",
    "url",
    "source",
    "category",
    "panjang_konten"
]

review[kolom].to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig"
)

print("Jumlah dokumen yang perlu ditinjau:", len(review))
print("File tersimpan di:", OUTPUT)
