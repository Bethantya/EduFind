
# Evaluation EduFind

Folder ini digunakan untuk mengevaluasi performa sistem pencarian informasi EduFind.

## File

- metrics.py: Perhitungan metrik evaluasi.
- evaluate_bm25.py: Evaluasi metode BM25.
- ground_truth.csv: Data penilaian relevansi dokumen.
- README.md: Dokumentasi evaluasi.

## Metode Evaluasi

Metrik yang digunakan:

1. Precision@5
2. Recall@5
3. F1@5
4. MAP@5
5. MRR@5
6. nDCG@5

## Cara Menjalankan

Jalankan perintah berikut dari direktori utama proyek:

python -m evaluation.evaluate_bm25

Hasil evaluasi akan disimpan dalam file:

hasil_evaluasi_bm25.csv

## Catatan

Evaluasi Dense Retrieval akan ditambahkan setelah
implementasi Dense Retrieval tersedia.
