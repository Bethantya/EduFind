
import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT = BASE_DIR / "dataset" / "raw" / "hasil_crawling.json"
OUTPUT = BASE_DIR / "dataset" / "cleaned" / "klasifikasi_dokumen.csv"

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

# Klasifikasi berdasarkan pemeriksaan awal
recrawl = [
    43, 44, 62, 103, 129, 200, 201,
    401, 430, 431, 447, 448
]

exclude = [
    5, 187, 215, 279, 286, 287, 288, 289,
    290, 291, 292, 293, 294, 295, 296, 297,
    298, 299, 300, 301, 302, 303, 304, 305,
    306, 307, 308, 309, 310, 311, 312, 313,
    314, 315, 316, 317, 318, 319, 320, 335
]

def tentukan_status(doc_id):
    if doc_id in recrawl:
        return "RECrawl"
    elif doc_id in exclude:
        return "EXCLUDE"
    else:
        return "REVIEW"

df["status_review"] = df["doc_id"].apply(tentukan_status)

# Ambil hanya 74 dokumen yang sedang ditinjau
hasil = df[df["panjang_konten"] < 100].copy()

kolom = [
    "doc_id", "title", "content", "url",
    "source", "category", "panjang_konten",
    "status_review"
]

hasil[kolom].to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig"
)

print("========== HASIL KLASIFIKASI ==========")
print(hasil["status_review"].value_counts())
print("\nFile tersimpan:", OUTPUT)
