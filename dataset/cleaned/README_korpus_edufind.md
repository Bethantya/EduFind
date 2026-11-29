Dokumentasi Korpus EduFind

1. Gambaran Umum

EduFind merupakan proyek Mini Search Engine untuk mencari informasi pendidikan, dengan fokus pada:
- Informasi beasiswa.
- Profil perguruan tinggi S1
- Program studi.

Korpus EduFind disiapkan sebagai sumber dokumen untuk proses indexing dan retrieval menggunakan metode BM25 dan Dense Retrieval.

2. Dataset Korpus

Dataset final disimpan pada:

`dataset/cleaned/dataset_edufind_final.csv`

Jumlah dokumen dalam korpus final: **561 dokumen**.

Dataset berasal dari dua sumber:
- `hasil_crawling.json`
- `dataset_beasiswa_cleaned(2).csv`

3. Struktur Dataset

Dataset final memiliki kolom berikut:

| Kolom | Keterangan |
|---|---|
| `doc_id` | Identitas unik dokumen |
| `title` | Judul dokumen |
| `content` | Isi atau teks dokumen |
| `category` | Kategori sumber |
| `subcategory` | Subkategori sumber |
| `source_dataset` | Asal dataset |
| `url` | URL sumber dokumen |
| `date_collected` | Tanggal pengumpulan |
| `kategori_topik` | Hasil klasifikasi topik awal |

4. Distribusi Kategori Topik

| Kategori Topik | Jumlah |
|---|---:|
| Beasiswa | 188 |
| Beasiswa; Profil Perguruan Tinggi | 180 |
| Beasiswa; Profil Perguruan Tinggi; Program Studi | 167 |
| Beasiswa; Program Studi | 25 |
| Profil Perguruan Tinggi; Program Studi | 1 |
| **Total** | **561** |

Klasifikasi topik dilakukan menggunakan pencocokan kata kunci dan masih bersifat klasifikasi awal.

5. Tahapan Pengelolaan Korpus

Tahapan pengelolaan korpus EduFind meliputi:

1. Pengumpulan dokumen melalui crawling dan penggabungan dataset.
2. Pemeriksaan struktur dan kelengkapan data.
3. Perbaikan judul dokumen