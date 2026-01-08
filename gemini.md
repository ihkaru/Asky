# Project: Asky - Universal Knowledge Base

## Overview

**Asky** adalah sistem knowledge base universal untuk mengkonversi dan mengelola berbagai dokumen dalam format Markdown. Mendukung konversi dari PDF menggunakan Docling dengan GPU acceleration.

## Fitur Utama

- 📄 **Konversi PDF to Markdown** - Menggunakan Docling dengan CUDA support
- 🧹 **Auto Enhancement** - Cleanup hasil OCR secara otomatis
- 📁 **Multi-Topic Support** - Bisa menampung berbagai kategori dokumen
- 🔍 **Searchable** - Format Markdown memudahkan pencarian

---

## Knowledge Base Collections

### 📊 Survey & Sensus

#### SAKERNAS Feb 2026

| Dokumen                           | Ukuran | Chunks | Status |
| --------------------------------- | ------ | ------ | ------ |
| BUPED PENDATAAN (ringkas)         | 25 KB  | 30     | ✅     |
| BUPED PENDATAAN (full)            | 52 KB  | 69     | ✅     |
| Modul 15 - Pekerjaan Utama (MJI)  | -      | -      | ✅     |
| Modul 21 - Pengalaman Kerja (MPK) | -      | -      | ✅     |
| Bahan Ajar KBLI/KBJI              | -      | -      | ✅     |
| QnA Modul 7-10                    | -      | -      | ✅     |

---

## Progress Log

### 2026-01-08

- 🔄 Refactor project menjadi knowledge base universal

### 2026-01-02

- ✅ Setup struktur folder knowledge base
- ✅ Buat script konversi `scripts/convert.py` menggunakan Docling
- ✅ Install CUDA Toolkit 12.1 untuk GPU acceleration (RTX 3050 Ti)
- ✅ Buat script enhancement `scripts/enhance.py` untuk auto cleanup OCR
- ✅ Konversi dokumen SAKERNAS Feb 2026

---

## Cara Penggunaan

### Konversi PDF Baru

```bash
cd c:\projects\bps\Asky\knowledge-base
.\venv\Scripts\python.exe scripts/convert.py "path/to/file.pdf" --chunk --enhance
```

### Struktur Folder

```
knowledge-base/
├── sources/           # PDF asli (opsional)
├── converted/         # Hasil markdown
│   ├── survey-sensus/     # Dokumen survey & sensus
│   ├── pedoman/           # Pedoman & SOP
│   ├── regulasi/          # Peraturan & kebijakan
│   └── lainnya/           # Kategori lainnya
├── scripts/           # Script konversi
└── index/             # Index pencarian
```

---

## Ideas & Next Steps

- [ ] Tambah kategori baru sesuai kebutuhan
- [ ] Integrasi dengan RAG untuk Q&A
- [ ] Web interface untuk pencarian
- [ ] Auto-indexing untuk semua dokumen
