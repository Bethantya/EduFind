# EduFind Web Interface

Antarmuka web modern, minimalis, dan clean untuk mesin pencari **EduFind** dengan palet warna `#ffffff`, `#134686`, dan `#ed3f27`.

## Struktur File
- `interface/app.py` — Web server (otomatis memakai **FastAPI + Uvicorn** jika tersedia, atau fallback ke `http.server.ThreadingHTTPServer` bawaan Python).
- `interface/search_adapter.py` — Adapter pencarian modular untuk mode **Hybrid**, **BM25**, dan **Dense Retrieval**, dengan fallback indeks in-memory ke `dataset/cleaned/dataset_edufind_pdf_diperbaiki.csv`.
- `interface/templates/index.html` — Halaman utama antarmuka pencarian.
- `interface/static/styles.css` — Styling modern minimalis dengan palet `#ffffff`, `#134686`, dan `#ed3f27`.
- `interface/static/app.js` — Interaktivitas pencarian, filter kategori topik, pagination, dan drawer pratinjau dokumen.

## Cara Menjalankan
Dari folder root `EduFind`:

```powershell
python interface/app.py
```

Lalu buka browser ke: `http://127.0.0.1:8000`

Untuk mengubah host/port:

```powershell
$env:EDUFIND_PORT="8080"; python interface/app.py
```

## Menghubungkan Modul `retrieval/`
`EduFindSearchEngine` di `interface/search_adapter.py` otomatis mencari fungsi berikut jika tersedia di folder `retrieval/`:
- `search_bm25(query, top_k)` atau `bm25_search(query, top_k)`
- `search_dense(query, top_k)` atau `dense_search(query, top_k)`
- `search_hybrid(query, top_k)` atau `hybrid_search(query, top_k)`

Atau daftarkan secara manual pada instance `engine` di `interface/app.py`:

```python
engine.register_retriever("bm25", my_bm25_fn, label="custom-bm25")
engine.register_retriever("dense", my_dense_fn, label="custom-dense")
```

Setiap fungsi mengembalikan daftar `(doc_id, score)`.
