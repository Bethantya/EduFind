
import math


def precision_at_k(retrieved, relevant, k=5):
    if k <= 0:
        raise ValueError("Nilai k harus lebih dari 0")

    relevant = set(map(str, relevant))
    retrieved = list(map(str, retrieved))[:k]

    hits = sum(1 for doc in retrieved if doc in relevant)

    return hits / k


def recall_at_k(retrieved, relevant, k=5):
    relevant = set(map(str, relevant))

    if not relevant:
        return 0.0

    retrieved = list(map(str, retrieved))[:k]

    hits = sum(1 for doc in retrieved if doc in relevant)

    return hits / len(relevant)


def f1_at_k(retrieved, relevant, k=5):
    precision = precision_at_k(retrieved, relevant, k)
    recall = recall_at_k(retrieved, relevant, k)

    if precision + recall == 0:
        return 0.0

    return 2 * (precision * recall) / (precision + recall)


def average_precision_at_k(retrieved, relevant, k=5):
    relevant = set(map(str, relevant))
    retrieved = list(map(str, retrieved))[:k]

    if not relevant:
        return 0.0

    hits = 0
    total_precision = 0.0

    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            hits += 1
            total_precision += hits / rank

    return total_precision / min(len(relevant), k)


def reciprocal_rank_at_k(retrieved, relevant, k=5):
    relevant = set(map(str, relevant))
    retrieved = list(map(str, retrieved))[:k]

    for rank, doc_id in enumerate(retrieved, start=1):
        if doc_id in relevant:
            return 1 / rank

    return 0.0


def ndcg_at_k(retrieved, relevance_by_doc, k=5):
    retrieved = list(map(str, retrieved))[:k]

    def calculate_dcg(relevances):
        score = 0.0

        for rank, relevance in enumerate(relevances, start=1):
            score += (2 ** relevance - 1) / math.log2(rank + 1)

        return score

    actual_relevances = [
        float(relevance_by_doc.get(doc_id, 0))
        for doc_id in retrieved
    ]

    ideal_relevances = sorted(
        [float(value) for value in relevance_by_doc.values()],
        reverse=True
    )[:k]

    dcg = calculate_dcg(actual_relevances)
    idcg = calculate_dcg(ideal_relevances)

    if idcg == 0:
        return 0.0

    return dcg / idcg
