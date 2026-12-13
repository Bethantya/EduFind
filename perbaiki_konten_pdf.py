
import pandas as pd
import json
from pathlib import Path

# Lokasi file
dataset_path = Path("dataset/cleaned/dataset_edufind_final_backup.csv")
json_path = Path("dataset/raw/pdf_recovery/hasil_ekstraksi_pdf.json")
output_path = Path("dataset/cleaned/dataset_edufind_pdf_diperbaiki.csv")

# Baca dataset dan hasil ekstraksi
df = pd.read_csv(dataset_path)
hasil_ekstraksi = json.loads(json_path.read_text(encoding="utf-8"))

# Simpan jumlah dokumen awal
jumlah_awal = len(df)

# Ganti konten hanya untuk dua dokumen
for doc_id, teks in hasil_ekstraksi.items():
    mask = df["doc_id"] == doc_id

    if mask.sum() != 1:
        raise ValueError(
            f"Doc ID {doc_id} tidak ditemukan atau tidak unik!"
        )

    df.loc[mask, "content"] = teks

# Simpan sebagai file baru
df.to_csv(output_path, index=False, encoding="utf-8-sig")

# Validasi
print("Perbaikan konten PDF berhasil!")
print("Jumlah dokumen awal:", jumlah_awal)
print("Jumlah dokumen akhir:", len(df))
print("Jumlah kolom:", len(df.columns))

for doc_id in hasil_ekstraksi:
    row = df[df["doc_id"] == doc_id].iloc[0]
    print(
        doc_id,
        "| Panjang konten:", len(row["content"]),
        "| Jumlah kata:", len(row["content"].split())
    )

print("File tersimpan:", output_path)
