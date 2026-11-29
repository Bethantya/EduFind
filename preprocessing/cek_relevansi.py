
import json
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

JSON_PATH = BASE_DIR / "dataset" / "raw" / "hasil_crawling.json"
CSV_PATH = BASE_DIR / "dataset" / "cleaned" / "dataset_beasiswa_cleaned.csv"
OUTPUT_PATH = BASE_DIR / "dataset" / "cleaned" / "audit_relevansi.csv"

# Kata kunci untuk pemeriksaan awal
KEYWORDS = {
    "beasiswa": [
        "beasiswa", "scholarship", "pendanaan pendidikan",
        "bantuan pendidikan", "kip kuliah", "lpdp",
        "beasiswa unggulan"
    ],
    "profil_perguruan_tinggi": [
        "universitas", "perguruan tinggi", "institut",
        "politeknik", "kampus", "sejarah universitas",
        "profil perguruan tinggi"
    ],
    "program_studi": [
        "program studi", "program sarjana", "program magister",
        "fakultas", "jurusan", "akreditasi program studi",
        "kurikulum"
    ]
}

def load_json(path):
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        for key in ["documents", "data", "results"]:
            if key in data and isinstance(data[key], list):
                return data[key]

    if isinstance(data, list):
        return data

    raise ValueError("Format JSON tidak dikenali.")

def detect_category(text):
    text = str(text).lower()
    found = []

    for category, keywords in KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            found.append(category)

    if found:
        return "; ".join(found)

    return "tidak_terdeteksi"

# Baca kedua dataset
json_data = load_json(JSON_PATH)
df_json = pd.DataFrame(json_data)
df_csv = pd.read_csv(CSV_PATH, encoding="utf-8-sig")

# Sesuaikan kolom isi dokumen
json_content_col = "content" if "content" in df_json.columns else "description"
csv_content_col = "content" if "content" in df_csv.columns else "description"

# Satukan untuk kebutuhan audit saja
records = []

for _, row in df_json.iterrows():
    title = str(row.get("title", ""))
    content = str(row.get(json_content_col, ""))
    text_to_check = title + " " + content

    records.append({
        "sumber": "hasil_crawling.json",
        "doc_id": row.get("doc_id", ""),
        "title": title,
        "url": row.get("url", ""),
        "indikasi_kategori": detect_category(text_to_check),
        "status_audit": "PERLU_DICEK_MANUAL"
    })

for _, row in df_csv.iterrows():
    title = str(row.get("title", ""))
    content = str(row.get(csv_content_col, ""))
    text_to_check = title + " " + content

    records.append({
        "sumber": "dataset_beasiswa_cleaned.csv",
        "doc_id": row.get("doc_id", ""),
        "title": title,
        "url": row.get("url", ""),
        "indikasi_kategori": detect_category(text_to_check),
        "status_audit": "PERLU_DICEK_MANUAL"
    })

# Simpan hasil
df_result = pd.DataFrame(records)
df_result.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

print("========== AUDIT RELEVANSI ==========")
print("Total dokumen:", len(df_result))
print("\nJumlah indikasi kategori:")
print(df_result["indikasi_kategori"].value_counts())
print("\nSumber dokumen:")
print(df_result["sumber"].value_counts())
print("\nFile audit tersimpan:", OUTPUT_PATH)