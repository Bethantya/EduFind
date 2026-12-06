
from pathlib import Path
import sys
import pandas as pd

# Mengakses folder utama proyek
PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Mengambil fungsi pencarian BM25
from retrieval.bm25_baseline import search_bm25

# Mengambil fungsi metrik evaluasi
from evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    f1_at_k,
    average_precision_at_k,
    reciprocal_rank_at_k,
    ndcg_at_k
)


# Konfigurasi
K = 5

GROUND_TRUTH_PATH = (
    PROJECT_ROOT / "evaluation" / "ground_truth.csv"
)

OUTPUT_PATH = (
    PROJECT_ROOT / "evaluation" / "hasil_evaluasi_bm25.csv"
)


def load_ground_truth():

    if not GROUND_TRUTH_PATH.exists():
        raise FileNotFoundError(
            "File ground_truth.csv belum ditemukan!"
        )

    df = pd.read_csv(
        GROUND_TRUTH_PATH,
        dtype={"query_id": str, "doc_id": str}
    )

    required_columns = [
        "query_id",
        "query",
        "doc_id",
        "relevance"
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Kolom {column} tidak ditemukan!"
            )

    df["query"] = df["query"].fillna("").astype(str)
    df["doc_id"] = df["doc_id"].astype(str)
    df["relevance"] = pd.to_numeric(
        df["relevance"],
        errors="raise"
    )

    return df


def evaluate_bm25():

    ground_truth = load_ground_truth()

    evaluation_results = []

    # Evaluasi setiap query
    for query_id, group in ground_truth.groupby(
        "query_id",
        sort=False
    ):

        queries = group["query"].unique()

        if len(queries) != 1:
            raise ValueError(
                f"Query ID {query_id} memiliki teks query berbeda."
            )

        query = queries[0]

        # Mengambil dokumen relevan
        relevance_by_doc = dict(
            zip(
                group["doc_id"],
                group["relevance"]
            )
        )

        relevant_docs = {
            doc_id
            for doc_id, relevance in relevance_by_doc.items()
            if relevance > 0
        }

        # Melakukan pencarian BM25
        search_results = search_bm25(
            query,
            top_k=K
        )

        if search_results is None or search_results.empty:
            retrieved_docs = []
        else:
            retrieved_docs = (
                search_results["doc_id"]
                .astype(str)
                .tolist()
            )

        # Menghitung metrik
        precision = precision_at_k(
            retrieved_docs, relevant_docs, K
        )

        recall = recall_at_k(
            retrieved_docs, relevant_docs, K
        )

        f1 = f1_at_k(
            retrieved_docs, relevant_docs, K
        )

        map_score = average_precision_at_k(
            retrieved_docs, relevant_docs, K
        )

        mrr = reciprocal_rank_at_k(
            retrieved_docs, relevant_docs, K
        )

        ndcg = ndcg_at_k(
            retrieved_docs, relevance_by_doc, K
        )

        evaluation_results.append({

            "query_id": query_id,
            "query": query,

            "Precision@5": precision,
            "Recall@5": recall,
            "F1@5": f1,
            "MAP@5": map_score,
            "MRR@5": mrr,
            "nDCG@5": ndcg

        })

    # Membuat DataFrame hasil evaluasi
    results_df = pd.DataFrame(evaluation_results)

    # Menyimpan hasil evaluasi
    results_df.to_csv(
        OUTPUT_PATH,
        index=False
    )

    # Menampilkan hasil
    metric_columns = [
        "Precision@5",
        "Recall@5",
        "F1@5",
        "MAP@5",
        "MRR@5",
        "nDCG@5"
    ]

    print("\n========== HASIL EVALUASI BM25 ==========")

    print(
        results_df[metric_columns]
        .mean()
        .round(4)
    )

    print("\nHasil setiap query:")
    print(results_df.to_string(index=False))

    print(
        f"\nHasil tersimpan di: {OUTPUT_PATH}"
    )


if __name__ == "__main__":
    evaluate_bm25()
