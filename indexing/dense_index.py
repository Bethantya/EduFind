
from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer


# Lokasi project
BASE_DIR = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    BASE_DIR
    / "dataset"
    / "cleaned"
    / "dataset_edufind_pdf_diperbaiki.csv"
)

VECTOR_DIR = (
    BASE_DIR
    / "indexing"
    / "vector_store"
)

MODEL_NAME = "intfloat/multilingual-e5-small"


def build_dense_index():

    print("Memuat dataset EduFind...")

    df = pd.read_csv(DATASET_PATH)

    required_columns = [
        "doc_id",
        "title",
        "content"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Kolom {column} tidak ditemukan!"
            )

    # Menghapus dokumen tanpa identitas atau isi
    df = df.dropna(
        subset=["doc_id", "title", "content"]
    ).copy()

    df["title"] = df["title"].astype(str)
    df["content"] = df["content"].astype(str)

    # Menghapus dokumen dengan judul atau isi kosong
    df = df[
        (df["title"].str.strip() != "")
        & (df["content"].str.strip() != "")
    ].reset_index(drop=True)

    print(f"Jumlah dokumen: {len(df)}")

    # Menggabungkan judul dan isi dokumen
    documents = (
        "passage: "
        + df["title"]
        + " "
        + df["content"]
    ).tolist()

    print("\nMemuat model multilingual E5...")

    model = SentenceTransformer(MODEL_NAME)

    print("\nMengubah dokumen menjadi embedding...")

    embeddings = model.encode(
        documents,
        batch_size=16,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    embeddings = np.asarray(
        embeddings,
        dtype="float32"
    )

    # Membuat FAISS index
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    index.add(embeddings)

    # Menyimpan index dan metadata
    VECTOR_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    faiss.write_index(
        index,
        str(VECTOR_DIR / "dense_index.faiss")
    )

    df.to_csv(
        VECTOR_DIR / "metadata.csv",
        index=False
    )

    print("\n================================")
    print("DENSE INDEXING BERHASIL")
    print("================================")
    print(f"Jumlah dokumen : {index.ntotal}")
    print(f"Dimensi vektor : {dimension}")
    print(f"Lokasi index   : {VECTOR_DIR}")


if __name__ == "__main__":
    build_dense_index()
