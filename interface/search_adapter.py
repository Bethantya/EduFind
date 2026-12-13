"""Modular search adapter for EduFind UI.

Provides a unified search interface supporting BM25, Dense Retrieval, and Hybrid
fusion modes. Automatically attempts to connect to existing modules in
``retrieval/`` if available, and falls back to an in-memory pure-Python BM25 and
TF-IDF cosine engine over ``dataset/cleaned/dataset_edufind_pdf_diperbaiki.csv``
so the interface is immediately runnable.
"""

from __future__ import annotations

import csv
import importlib
import math
import re
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = (
    BASE_DIR / "dataset" / "cleaned" / "dataset_edufind_pdf_diperbaiki.csv"
)
FALLBACK_DATASET_PATH = (
    BASE_DIR / "dataset" / "cleaned" / "dataset_edufind_final_backup.csv"
)

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _configure_csv_limit() -> None:
    """Safely raise Python's CSV field size limit across platforms."""
    limit = 10 * 1024 * 1024
    while limit > 131072:
        try:
            csv.field_size_limit(limit)
            return
        except OverflowError:
            limit //= 2


def tokenize(text: str) -> List[str]:
    """Tokenize text into lowercase alphanumeric terms."""
    if not text:
        return []
    return TOKEN_PATTERN.findall(text.lower())


def char_ngrams(text: str, n: int = 3) -> List[str]:
    """Generate character n-grams for semantic-like fuzzy fallback similarity."""
    cleaned = re.sub(r"\s+", " ", text.lower()).strip()
    if len(cleaned) < n:
        return [cleaned] if cleaned else []
    return [cleaned[i : i + n] for i in range(len(cleaned) - n + 1)]


def clean_text(text: str) -> str:
    """Collapse excessive whitespace while preserving readability."""
    return re.sub(r"\s+", " ", (text or "")).strip()


def split_topics(raw_topics: str, category: str = "") -> List[str]:
    """Extract normalized topic tags from kategori_topik and category."""
    seen: List[str] = []
    for part in (raw_topics or "").split(";"):
        item = part.strip()
        if item and item not in seen:
            seen.append(item)
    if not seen and category.strip():
        seen.append(category.strip())
    return seen


def build_snippet(content: str, query_terms: List[str], max_length: int = 240) -> str:
    """Extract a relevant snippet centered around the first matching query term."""
    text = clean_text(content)
    if not text:
        return "Ringkasan konten tidak tersedia untuk dokumen ini."

    if len(text) <= max_length:
        return text

    lowered = text.lower()
    best_pos = -1
    for term in query_terms:
        if len(term) < 2:
            continue
        pos = lowered.find(term.lower())
        if pos != -1 and (best_pos == -1 or pos < best_pos):
            best_pos = pos

    if best_pos == -1:
        return text[:max_length].rsplit(" ", 1)[0] + "..."

    start = max(0, best_pos - 70)
    if start > 0:
        space_after = text.find(" ", start)
        if space_after != -1 and space_after < best_pos:
            start = space_after + 1

    end = min(len(text), start + max_length)
    if end < len(text):
        space_before = text.rfind(" ", start, end)
        if space_before > start + 60:
            end = space_before

    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return f"{prefix}{text[start:end].strip()}{suffix}"


@dataclass
class DocumentRecord:
    """Represents a single indexed EduFind document."""

    doc_id: str
    title: str
    content: str
    category: str
    subcategory: str
    source_dataset: str
    url: str
    date_collected: str
    topics: List[str] = field(default_factory=list)

    def to_summary(
        self,
        query_terms: List[str],
        score: float,
        rank: int,
        method_label: str,
    ) -> Dict[str, Any]:
        """Serialize document into a search result card payload."""
        return {
            "rank": rank,
            "doc_id": self.doc_id,
            "title": self.title or "Tanpa Judul",
            "snippet": build_snippet(self.content, query_terms),
            "category": self.category,
            "subcategory": self.subcategory,
            "topics": self.topics,
            "source_dataset": self.source_dataset,
            "url": self.url,
            "date_collected": self.date_collected,
            "score": round(score, 4),
            "method": method_label,
        }

    def to_detail(self) -> Dict[str, Any]:
        """Serialize full document details for preview drawer/modal."""
        return {
            "doc_id": self.doc_id,
            "title": self.title or "Tanpa Judul",
            "content": clean_text(self.content),
            "category": self.category,
            "subcategory": self.subcategory,
            "topics": self.topics,
            "source_dataset": self.source_dataset,
            "url": self.url,
            "date_collected": self.date_collected,
        }


class BM25FallbackIndex:
    """Lightweight in-memory BM25 index with title field boosting."""

    def __init__(self, documents: List[DocumentRecord], k1: float = 1.5, b: float = 0.75):
        self.documents = documents
        self.k1 = k1
        self.b = b
        self.n_docs = len(documents)
        self.doc_freqs: List[Counter[str]] = []
        self.doc_lengths: List[int] = []
        self.df: Counter[str] = Counter()
        self.idf: Dict[str, float] = {}
        self.avgdl: float = 0.0
        self._build()

    def _build(self) -> None:
        total_len = 0
        for doc in self.documents:
            title_tokens = tokenize(doc.title)
            body_tokens = tokenize(doc.content)
            topic_tokens = tokenize(" ".join(doc.topics))
            # Boost title and topic terms so scholarship/campus names rank naturally.
            combined_counts = Counter(body_tokens)
            for t in title_tokens:
                combined_counts[t] += 3
            for t in topic_tokens:
                combined_counts[t] += 2

            length = sum(combined_counts.values())
            self.doc_freqs.append(combined_counts)
            self.doc_lengths.append(length)
            total_len += length
            for term in combined_counts:
                self.df[term] += 1

        self.avgdl = (total_len / self.n_docs) if self.n_docs > 0 else 1.0
        for term, freq in self.df.items():
            self.idf[term] = math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))

    def score_all(self, query: str) -> List[float]:
        """Compute BM25 score for every document in the index."""
        query_terms = tokenize(query)
        if not query_terms or self.n_docs == 0:
            return [0.0] * self.n_docs

        scores = [0.0] * self.n_docs
        unique_terms = set(query_terms)
        for term in unique_terms:
            idf = self.idf.get(term)
            if idf is None:
                continue
            q_mult = query_terms.count(term)
            for idx, tf_counter in enumerate(self.doc_freqs):
                tf = tf_counter.get(term, 0)
                if tf == 0:
                    continue
                dl = self.doc_lengths[idx]
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                scores[idx] += q_mult * idf * ((tf * (self.k1 + 1.0)) / denom)
        return scores


class DenseFallbackIndex:
    """Lightweight subword TF-IDF cosine similarity index as dense fallback."""

    def __init__(self, documents: List[DocumentRecord]):
        self.documents = documents
        self.n_docs = len(documents)
        self.doc_vectors: List[Dict[str, float]] = []
        self.idf: Dict[str, float] = {}
        self._build()

    def _extract_features(self, text: str) -> Counter[str]:
        tokens = tokenize(text)
        counts: Counter[str] = Counter(tokens)
        # Add character 4-grams from tokens to capture morphological/fuzzy similarity.
        for tok in tokens:
            if len(tok) >= 4:
                for gram in char_ngrams(tok, 4):
                    counts[f"~{gram}"] += 0.5
        return counts

    def _build(self) -> None:
        raw_features: List[Counter[str]] = []
        df: Counter[str] = Counter()

        for doc in self.documents:
            snippet = f"{doc.title} {doc.title} {' '.join(doc.topics)} {doc.content[:2500]}"
            feats = self._extract_features(snippet)
            raw_features.append(feats)
            for key in feats:
                df[key] += 1

        for key, freq in df.items():
            self.idf[key] = math.log((self.n_docs + 1.0) / (freq + 1.0)) + 1.0

        for feats in raw_features:
            vec: Dict[str, float] = {}
            norm_sq = 0.0
            for key, tf in feats.items():
                w = (1.0 + math.log(tf)) * self.idf[key]
                vec[key] = w
                norm_sq += w * w
            norm = math.sqrt(norm_sq) or 1.0
            for key in vec:
                vec[key] /= norm
            self.doc_vectors.append(vec)

    def score_all(self, query: str) -> List[float]:
        """Compute cosine similarity between query vector and all document vectors."""
        feats = self._extract_features(query)
        if not feats or self.n_docs == 0:
            return [0.0] * self.n_docs

        q_vec: Dict[str, float] = {}
        norm_sq = 0.0
        for key, tf in feats.items():
            idf = self.idf.get(key)
            if idf is None:
                continue
            w = (1.0 + math.log(tf)) * idf
            q_vec[key] = w
            norm_sq += w * w

        if not q_vec:
            return [0.0] * self.n_docs

        q_norm = math.sqrt(norm_sq) or 1.0
        for key in q_vec:
            q_vec[key] /= q_norm

        scores = [0.0] * self.n_docs
        for idx, doc_vec in enumerate(self.doc_vectors):
            dot = 0.0
            for key, qw in q_vec.items():
                dw = doc_vec.get(key)
                if dw is not None:
                    dot += qw * dw
            scores[idx] = dot
        return scores


ExternalSearchFn = Callable[[str, int], List[Tuple[str, float]]]


class EduFindSearchEngine:
    """Unified search adapter that bridges optional retrieval/ backends and fallback."""

    def __init__(self, dataset_path: Optional[Path] = None):
        self.dataset_path = self._resolve_dataset_path(dataset_path)
        self.documents: List[DocumentRecord] = []
        self.doc_by_id: Dict[str, DocumentRecord] = {}
        self.doc_index_by_id: Dict[str, int] = {}
        self.topics_count: Counter[str] = Counter()
        self.sources_count: Counter[str] = Counter()

        self._external_bm25: Optional[ExternalSearchFn] = None
        self._external_dense: Optional[ExternalSearchFn] = None
        self._external_hybrid: Optional[ExternalSearchFn] = None
        self.backend_status: Dict[str, str] = {
            "bm25": "fallback-csv",
            "dense": "fallback-tfidf",
            "hybrid": "rrf-fusion",
        }

        self._load_dataset()
        self.bm25_index = BM25FallbackIndex(self.documents)
        self.dense_index = DenseFallbackIndex(self.documents)
        self._try_discover_retrieval_hooks()

    @staticmethod
    def _resolve_dataset_path(explicit: Optional[Path]) -> Optional[Path]:
        if explicit and explicit.exists():
            return explicit
        if DEFAULT_DATASET_PATH.exists():
            return DEFAULT_DATASET_PATH
        if FALLBACK_DATASET_PATH.exists():
            return FALLBACK_DATASET_PATH
        return None

    def _load_dataset(self) -> None:
        if not self.dataset_path or not self.dataset_path.exists():
            return

        _configure_csv_limit()
        with self.dataset_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader):
                doc_id = (row.get("doc_id") or f"DOC{idx:04d}").strip()
                topics = split_topics(
                    row.get("kategori_topik", ""),
                    row.get("category", ""),
                )
                doc = DocumentRecord(
                    doc_id=doc_id,
                    title=(row.get("title") or "").strip(),
                    content=(row.get("content") or "").strip(),
                    category=(row.get("category") or "").strip(),
                    subcategory=(row.get("subcategory") or "").strip(),
                    source_dataset=(row.get("source_dataset") or "").strip(),
                    url=(row.get("url") or "").strip(),
                    date_collected=(row.get("date_collected") or "").strip(),
                    topics=topics,
                )
                self.doc_index_by_id[doc_id] = len(self.documents)
                self.doc_by_id[doc_id] = doc
                self.documents.append(doc)
                for topic in topics:
                    self.topics_count[topic] += 1
                if doc.source_dataset:
                    self.sources_count[doc.source_dataset] += 1

    def register_retriever(self, mode: str, search_fn: ExternalSearchFn, label: str = "retrieval-module") -> None:
        """Register an external search function ``fn(query, top_k) -> [(doc_id, score), ...]``."""
        normalized = mode.lower().strip()
        if normalized == "bm25":
            self._external_bm25 = search_fn
            self.backend_status["bm25"] = label
        elif normalized == "dense":
            self._external_dense = search_fn
            self.backend_status["dense"] = label
        elif normalized == "hybrid":
            self._external_hybrid = search_fn
            self.backend_status["hybrid"] = label

    def _try_discover_retrieval_hooks(self) -> None:
        """Attempt non-intrusive discovery of standard retrieval/ entrypoints if present."""
        if str(BASE_DIR) not in sys.path:
            sys.path.insert(0, str(BASE_DIR))

        candidate_modules = [
            "retrieval.search",
            "retrieval.bm25",
            "retrieval.dense",
            "retrieval.hybrid",
            "retrieval.retriever",
        ]
        for mod_name in candidate_modules:
            try:
                module = importlib.import_module(mod_name)
            except Exception:
                continue

            for attr, mode in [
                ("search_bm25", "bm25"),
                ("bm25_search", "bm25"),
                ("search_dense", "dense"),
                ("dense_search", "dense"),
                ("search_hybrid", "hybrid"),
                ("hybrid_search", "hybrid"),
            ]:
                fn = getattr(module, attr, None)
                if callable(fn):
                    self.register_retriever(mode, fn, label=f"{mod_name}.{attr}")

    def _score_by_mode(self, query: str, mode: str) -> Tuple[List[Tuple[int, float]], str]:
        mode = mode.lower().strip()
        if mode not in {"bm25", "dense", "hybrid"}:
            mode = "hybrid"

        if mode == "bm25":
            if self._external_bm25 is not None:
                return self._run_external(self._external_bm25, query), self.backend_status["bm25"]
            raw = self.bm25_index.score_all(query)
            ranked = [(idx, s) for idx, s in enumerate(raw) if s > 0]
            ranked.sort(key=lambda item: item[1], reverse=True)
            return ranked, self.backend_status["bm25"]

        if mode == "dense":
            if self._external_dense is not None:
                return self._run_external(self._external_dense, query), self.backend_status["dense"]
            raw = self.dense_index.score_all(query)
            ranked = [(idx, s) for idx, s in enumerate(raw) if s > 0.01]
            ranked.sort(key=lambda item: item[1], reverse=True)
            return ranked, self.backend_status["dense"]

        if self._external_hybrid is not None:
            return self._run_external(self._external_hybrid, query), self.backend_status["hybrid"]

        # Hybrid Reciprocal Rank Fusion (RRF) combining BM25 and Dense scores.
        bm25_raw = self.bm25_index.score_all(query)
        dense_raw = self.dense_index.score_all(query)

        bm25_ranked = sorted(
            [(idx, s) for idx, s in enumerate(bm25_raw) if s > 0],
            key=lambda x: x[1],
            reverse=True,
        )
        dense_ranked = sorted(
            [(idx, s) for idx, s in enumerate(dense_raw) if s > 0.01],
            key=lambda x: x[1],
            reverse=True,
        )

        rrf_scores: Dict[int, float] = defaultdict(float)
        k_rrf = 60.0
        for rank, (idx, _) in enumerate(bm25_ranked[:100], start=1):
            rrf_scores[idx] += 1.0 / (k_rrf + rank)
        for rank, (idx, _) in enumerate(dense_ranked[:100], start=1):
            rrf_scores[idx] += 1.0 / (k_rrf + rank)

        fused = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
        return fused, self.backend_status["hybrid"]

    def _run_external(self, fn: ExternalSearchFn, query: str) -> List[Tuple[int, float]]:
        results = fn(query, len(self.documents))
        mapped: List[Tuple[int, float]] = []
        for item in results:
            if isinstance(item, dict):
                doc_id = str(item.get("doc_id", ""))
                score = float(item.get("score", 0.0))
            else:
                doc_id = str(item[0])
                score = float(item[1])
            idx = self.doc_index_by_id.get(doc_id)
            if idx is not None:
                mapped.append((idx, score))
        return mapped

    def search(
        self,
        query: str,
        mode: str = "hybrid",
        topic: str = "",
        page: int = 1,
        page_size: int = 10,
    ) -> Dict[str, Any]:
        """Execute a search query with optional topic filtering and pagination."""
        t0 = time.perf_counter()
        cleaned_query = (query or "").strip()
        page = max(1, page)
        page_size = max(1, min(50, page_size))

        if not cleaned_query:
            return {
                "query": "",
                "mode": mode,
                "topic": topic,
                "total_results": 0,
                "page": page,
                "page_size": page_size,
                "total_pages": 0,
                "elapsed_ms": 0.0,
                "backend": self.backend_status.get(mode, "fallback"),
                "results": [],
            }

        ranked_indices, backend_label = self._score_by_mode(cleaned_query, mode)

        topic_filter = topic.strip().lower()
        filtered: List[Tuple[int, float]] = []
        for idx, score in ranked_indices:
            doc = self.documents[idx]
            if topic_filter and topic_filter != "semua":
                if not any(t.lower() == topic_filter for t in doc.topics):
                    continue
            filtered.append((idx, score))

        total_results = len(filtered)
        total_pages = math.ceil(total_results / page_size) if total_results > 0 else 0
        start = (page - 1) * page_size
        end = start + page_size
        page_slice = filtered[start:end]

        query_terms = tokenize(cleaned_query)
        serialized = [
            self.documents[idx].to_summary(
                query_terms=query_terms,
                score=score,
                rank=start + offset + 1,
                method_label=mode.upper(),
            )
            for offset, (idx, score) in enumerate(page_slice)
        ]

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return {
            "query": cleaned_query,
            "mode": mode.lower(),
            "topic": topic,
            "total_results": total_results,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "elapsed_ms": elapsed_ms,
            "backend": backend_label,
            "results": serialized,
        }

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Return full document detail by doc_id."""
        doc = self.doc_by_id.get(doc_id.strip())
        return doc.to_detail() if doc else None

    def get_stats(self) -> Dict[str, Any]:
        """Return corpus metadata and available topic filters for the UI."""
        topics = [
            {"name": name, "count": count}
            for name, count in self.topics_count.most_common()
        ]
        return {
            "total_documents": len(self.documents),
            "dataset_file": self.dataset_path.name if self.dataset_path else None,
            "topics": topics,
            "backends": self.backend_status,
            "suggested_queries": [
                "KIP Kuliah 2026",
                "Beasiswa LPDP",
                "Beasiswa S1 luar negeri",
                "Beasiswa prestasi mahasiswa",
                "Afirmasi Pendidikan Tinggi",
            ],
        }
