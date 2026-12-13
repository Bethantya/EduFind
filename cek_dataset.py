
import pandas as pd

gabungan = pd.read_csv(
    "dataset/raw/dataset_edufind_gabungan_dedup_sementara.csv"
)

dikeluarkan = pd.read_csv(
    "dataset/cleaned/korpus_dikeluarkan.csv"
)

perbaikan = pd.read_csv(
    "dataset/cleaned/korpus_perlu_perbaikan.csv"
)

id_gabungan = set(gabungan["doc_id"])
id_dikeluarkan = set(dikeluarkan["doc_id"])
id_perbaikan = set(perbaikan["doc_id"])

id_terseleksi = id_gabungan - id_dikeluarkan - id_perbaikan

print("Total gabungan:", len(id_gabungan))
print("Dikeluarkan:", len(id_dikeluarkan))
print("Perlu perbaikan:", len(id_perbaikan))
print("Sisa hasil perhitungan:", len(id_terseleksi))

print("\nID yang masuk dua kategori sekaligus:")
print(sorted(id_dikeluarkan & id_perbaikan))

print("\nID yang tidak ditemukan di korpus gabungan:")
print(sorted((id_dikeluarkan | id_perbaikan) - id_gabungan))

print("\nJumlah ID kandidat final:", len(id_terseleksi))
