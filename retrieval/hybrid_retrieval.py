
from collections import defaultdict

from bm25_baseline import search_bm25
from dense_retrieval import search_dense


def search_hybrid(query, top_k=5, rrf_k=60):

    # Mengambil hasil dari BM25 dan Dense Retrieval
    bm25_results = search_bm25(query, top_k=50)
    dense_results = search_dense(query, top_k=50)

    # Menyimpan peringkat setiap dokumen
    rrf_scores = defaultdict(float)
    document_data = {}

    # Menghitung kontribusi peringkat BM25
    for rank, (_, row) in enumerate(
        bm25_results.iterrows(), start=1
    ):
        doc_id = row["doc_id"]

        rrf_scores[doc_id] += 1 / (rrf_k + rank)

        document_data[doc_id] = {
            "doc_id": doc_id,
            "title": row["title"],
            "category": row["category"],
            "url": row["url"]
        }

    # Menghitung kontribusi peringkat Dense Retrieval
    for rank, (_, row) in enumerate(
        dense_results.iterrows(), start=1
    ):
        doc_id = row["doc_id"]

        rrf_scores[doc_id] += 1 / (rrf_k + rank)

        # Menambahkan metadata jika belum tersedia
        if doc_id not in document_data:
            document_data[doc_id] = {
                "doc_id": doc_id,
                "title": row["title"],
                "category": row["category"],
                "url": row["url"]
            }

    # Mengurutkan berdasarkan skor gabungan
    sorted_docs = sorted(
        rrf_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )[:top_k]

    results = []

    for doc_id, score in sorted_docs:
        document = document_data[doc_id].copy()
        document["hybrid_score"] = score
        results.append(document)

    return results


if __name__ == "__main__":

    print("\n================================")
    print("      EDUFIND - HYBRID SEARCH")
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

        results = search_hybrid(query)

        print("\nHasil Pencarian:")

        for rank, result in enumerate(results, start=1):
            print(f"\nPeringkat {rank}")
            print(f"Doc ID       : {result['doc_id']}")
            print(f"Judul        : {result['title']}")
            print(f"Kategori     : {result['category']}")
            print(f"URL          : {result['url']}")
            print(f"Hybrid Score : {result['hybrid_score']:.6f}")
