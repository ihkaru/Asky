# 📚 Knowledge Base BPS

Knowledge base dokumen BPS dalam format Markdown, dikonversi dari PDF menggunakan [Docling](https://github.com/DS4SD/docling).

## 📁 Struktur Folder

```
knowledge-base/
├── sources/                    # PDF asli
│   ├── survey-sensus/          # Kegiatan survey/sensus
│   │   ├── sakernas/
│   │   │   └── YYYY-MM/        # Per periode
│   │   │       ├── kuesioner/
│   │   │       ├── pedoman/
│   │   │       ├── buku-kode/
│   │   │       └── pelatihan/
│   │   ├── susenas/
│   │   └── ...
│   │
│   ├── non-survey/             # Kegiatan non-survey
│   │   ├── pembinaan-statistik-sektoral/
│   │   ├── zona-integritas/
│   │   └── ...
│   │
│   └── regulasi/               # Peraturan & kebijakan
│
├── converted/                  # Hasil konversi (struktur mirror)
├── scripts/                    # Script konversi
└── index/                      # Index pencarian
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd knowledge-base
pip install -r requirements.txt
```

### 2. Tambah Dokumen PDF

Letakkan file PDF di folder `sources/` sesuai kategori:

```bash
# Contoh: Sakernas Februari 2026
sources/survey-sensus/sakernas/2026-02/pedoman/BUPED PENDATAAN SAKERNAS FEBRUARI 2026.pdf
```

### 3. Konversi ke Markdown

```bash
# Konversi satu file
python scripts/convert.py sources/survey-sensus/sakernas/2026-02/pedoman/file.pdf

# Konversi semua PDF dalam folder
python scripts/convert.py sources/survey-sensus/sakernas/2026-02/

# Konversi semua dokumen
python scripts/convert.py sources/
```

## 📖 Penggunaan dengan AI Assistant

Setelah dokumen dikonversi ke Markdown, kamu bisa bertanya kepada AI assistant tentang konten dokumen. Contoh pertanyaan:

- "Apa definisi pengangguran menurut SAKERNAS?"
- "Bagaimana alur pemeriksaan dokumen di SAKERNAS Februari 2026?"
- "Jelaskan kode pekerjaan untuk sektor pertanian"

## 📦 Dokumen Besar (600+ Halaman)

Untuk dokumen yang sangat besar seperti buku pedoman lengkap, gunakan fitur **chunking** agar AI lebih akurat:

```bash
# Konversi dengan chunking otomatis
python scripts/convert.py sources/path/to/large-file.pdf --chunk

# Custom chunk size dan overlap
python scripts/convert.py sources/path/to/large-file.pdf --chunk --chunk-size 2000 --overlap 200
```

### Cara Kerja Chunking

1. **Hybrid Strategy** - Dokumen dipecah berdasarkan heading/section terlebih dahulu
2. **Size Control** - Jika section masih terlalu besar, dipecah lagi dengan sliding window
3. **Overlap** - 10-20% overlap antar chunk untuk menjaga konteks tidak terpotong
4. **Metadata** - Setiap chunk menyimpan informasi section hierarchy

### Hasil Chunking

```
converted/
└── pedoman/
    ├── BUPED_SAKERNAS.md           # File lengkap
    └── BUPED_SAKERNAS_chunks/      # Folder chunk
        ├── BUPED_SAKERNAS_chunk_0001.md
        ├── BUPED_SAKERNAS_chunk_0002.md
        ├── ...
        └── BUPED_SAKERNAS_index.json  # Index untuk pencarian
```

### Rekomendasi Parameter

| Ukuran Dokumen   | chunk-size | overlap | Keterangan                        |
| ---------------- | ---------- | ------- | --------------------------------- |
| 50-100 halaman   | 3000       | 300     | Default, chunks lebih besar       |
| 100-300 halaman  | 2000       | 200     | Balanced                          |
| 300-600+ halaman | 1500       | 150     | Chunks lebih kecil, lebih presisi |

## 🏷️ Konvensi Penamaan

| Folder          | Format             | Contoh            |
| --------------- | ------------------ | ----------------- |
| Periode survey  | `YYYY-MM`          | `2026-02`         |
| Periode tahunan | `YYYY`             | `2026`            |
| Nama folder     | `lowercase-hyphen` | `zona-integritas` |

## 📝 Tips

1. **Jaga struktur mirror** - `sources/` dan `converted/` harus punya struktur identik
2. **Gunakan periode** - Selalu sertakan periode untuk tracking versi
3. **Kategorisasi jelas** - Gunakan subfolder `kuesioner/`, `pedoman/`, dll.
4. **Chunking untuk dokumen besar** - Gunakan `--chunk` untuk dokumen 100+ halaman
