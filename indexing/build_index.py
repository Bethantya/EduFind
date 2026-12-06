
import pandas as pd
import re
import json
from pathlib import Path
from functools import lru_cache
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

# PENGATURAN PATH

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = (
    BASE_DIR / "dataset" / "cleaned" /
    "dataset_edufind_pdf_diperbaiki.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "indexing" / "index_bm25.json"
)

# MEMBACA DATASET

print("Membaca dataset EduFind...")

df = pd.read_csv(DATASET_PATH)

required_columns = ["doc_id", "title", "content"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(f"Kolom {column} tidak ditemukan!")

df = df.dropna(
    subset=["doc_id", "title", "content"]
).copy()

df = df.drop_duplicates(subset=["doc_id"])

print(f"Jumlah dokumen: {len(df)}")

# PREPROCESSING TEKS

factory = StemmerFactory()
stemmer = factory.create_stemmer()

@lru_cache(maxsize=100000)
def stem_word(word):
    return stemmer.stem(word)

def preprocess(text):
    text = str(text).lower()
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    tokens = text.split()
    tokens = [stem_word(word) for word in tokens]

    return tokens

# MEMBANGUN INDEKS DOKUMEN

indexed_documents = []

print("\nMemulai proses indexing...")

for i, (_, row) in enumerate(df.iterrows(), start=1):

    title = str(row["title"])
    content = str(row["content"])

    combined_text = title + " " + content

    tokens = preprocess(combined_text)

    document = {
        "doc_id": str(row["doc_id"]),
        "title": title,
        "category": str(row.get("category", "")),
        "subcategory": str(row.get("subcategory", "")),
        "url": str(row.get("url", "")),
        "tokens": tokens
    }

    indexed_documents.append(document)

    if i % 50 == 0 or i == len(df):
        print(f"Indexing: {i}/{len(df)} dokumen")

# MENYIMPAN HASIL INDEXING

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(
        indexed_documents,
        file,
        ensure_ascii=False,
        indent=4
    )

print("\n=====================================")
print("INDEXING EDUFIND BERHASIL!")
print("=====================================")
print(f"Total dokumen : {len(indexed_documents)}")
print(f"Lokasi indeks : {OUTPUT_PATH}")
print("Format        : JSON")
print("=====================================")
