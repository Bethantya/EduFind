
import pandas as pd
import re
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from rank_bm25 import BM25Okapi

# =====================================
# 1. MEMBACA DATASET
# =====================================

DATASET_PATH = "dataset/cleaned/dataset_edufind_pdf_diperbaiki.csv"

df = pd.read_csv(DATASET_PATH)

# Pastikan kolom utama tersedia
required_columns = ["doc_id", "title", "content"]

for column in required_columns:
    if column not in df.columns:
        raise ValueError(f"Kolom {column} tidak ditemukan!")

df = df.dropna(subset=["doc_id", "title", "content"]).copy()

print("Dataset berhasil dibaca!")
print(f"Jumlah dokumen: {len(df)}")


# =====================================
# 2. PREPROCESSING TEKS
# =====================================

factory = StemmerFactory()
stemmer = factory.create_stemmer()

from functools import lru_cache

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


# =====================================
# 3. MEMBANGUN INDEKS BM25
# =====================================

documents = (
    df["title"].astype(str) + " " +
    df["content"].astype(str)
).tolist()

tokenized_documents = []

for i, document in enumerate(documents, start=1):
    tokenized_documents.append(preprocess(document))

    if i % 10 == 0 or i == len(documents):
        print(f"Preprocessing: {i}/{len(documents)} dokumen", flush=True)

print("Preprocessing selesai!")

bm25 = BM25Okapi(tokenized_documents)
print("Indeks BM25 berhasil dibuat!")


# =====================================
# 4. FUNGSI PENCARIAN
# =====================================

def search_bm25(query, top_k=5):
    tokenized_query = preprocess(query)

    scores = bm25.get_scores(tokenized_query)

    results = df.copy()
    results["bm25_score"] = scores

    results = results.sort_values(
        by="bm25_score",
        ascending=False
    ).head(top_k)

    return results[
        ["doc_id", "title", "category", "url", "bm25_score"]
    ]


# =====================================
# 5. MENU PENCARIAN
# =====================================

if __name__ == "__main__":

    print("\n================================")
    print("       EDUFIND - BM25")
    print("================================")

    while True:
        query = input("\nMasukkan query (ketik 'exit' untuk keluar): ")

        if query.lower() == "exit":
            print("Terima kasih telah menggunakan EduFind!")
            break

        if not query.strip():
            print("Query tidak boleh kosong!")
            continue

        results = search_bm25(query)

        print("\nHasil Pencarian:")
        print(results.to_string(index=False))
