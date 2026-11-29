
import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Lokasi kedua dataset
JSON_PATH = BASE_DIR / "dataset" / "raw" / "hasil_crawling.json"
CSV_PATH = BASE_DIR / "dataset" / "cleaned" / "dataset_beasiswa_cleaned.csv"

# Membaca JSON
with open(JSON_PATH, "r", encoding="utf-8") as file:
    data_json = json.load(file)

if isinstance(data_json, dict):
    for key in ["documents", "data", "results"]:
        if key in data_json and isinstance(data_json[key], list):
            data_json = data_json[key]
            break

df_json = pd.DataFrame(data_json)

# Membaca CSV cleaned
df_csv = pd.read_csv(CSV_PATH)

# Menampilkan struktur JSON
print("\n========== DATASET CRAWLING JSON ==========")
print("Jumlah dokumen:", len(df_json))
print("Kolom:", df_json.columns.tolist())
print("\nContoh 3 dokumen:")
print(df_json.head(3).to_string())

# Menampilkan struktur CSV
print("\n========== DATASET CLEANED CSV ==========")
print("Jumlah dokumen:", len(df_csv))
print("Kolom:", df_csv.columns.tolist())
print("\nContoh 3 dokumen:")
print(df_csv.head(3).to_string())

print("\n========== PEMERIKSAAN SELESAI ==========")
