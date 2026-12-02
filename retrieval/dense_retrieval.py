
from pathlib import Path

import faiss
import pandas as pd
from sentence_transformers import SentenceTransformer


# Lokasi project
BASE_DIR = Path(__file__).resolve().parents[1]

VECTOR_DIR = BASE_DIR / "indexing" / "vector_store"

INDEX_PATH = VECTOR_DIR / "dense_index.faiss"
METADATA_PATH = VECTOR_DIR / "metadata.csv"

MODEL_NAME = "intfloat/multilingual-e5-small"


print("Memuat model Dense Retrieval...")
model = SentenceTransformer(MODEL_NAME)

print("Memuat FAISS index...")
index = faiss.read_index(str(INDEX_PATH))

print("Memuat metadata dokumen...")
metadata = pd.read_csv(METADATA_PATH)


def search_dense(query, top_k=5):

    if not query.strip():
        raise ValueError("Query tidak boleh kosong!")

    # Mengubah query menjadi embedding
    query_embedding = model.encode(
        ["query: " + query],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    # Mengubah format embedding
    query_embedding = query_embedding.astype("float32")

    # Membatasi top_k sesuai jumlah dokumen
    top_k = min(top_k, index.ntotal)

    # Mencari dokumen paling mirip
    scores, indices = index.search(
        query_embedding,
        top_k
    )

    # Mengambil hasil pencarian
    results = metadata.iloc[indices[0]].copy()

    results["dense_score"] = scores[0]

    return results[
        ["doc_id", "title", "category", "url", "dense_score"]
    ]


if __name__ == "__main__":

    print("\n================================")
    print("    EDUFIND - DENSE RETRIEVAL")
    print("================================")

    while True:

        query = input(
            "\nMasukkan query (ketik 'exit' untuk keluar): "
        )

        if query.lower() == "exit":
            print("Terima kasih telah menggunakan EduFind!")
            break

        if not query.strip():
            print("Query tidak boleh kosong!")
            continue

        results = search_dense(query)

        print("\nHasil Pencarian:")

        print(results.to_string(index=False))
