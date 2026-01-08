"""
Post-Processing dan Enhancement untuk Knowledge Base
Otomatis bersihkan dan tingkatkan kualitas markdown hasil konversi

Fitur:
1. Cleanup OCR artifacts
2. Extract metadata otomatis dari filename dan konten
3. Normalize formatting
4. Generate keywords/tags
"""

import re
import json
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime


# ============================================
# 1. OCR CLEANUP
# ============================================

# Pattern noise yang sering muncul dari OCR
OCR_NOISE_PATTERNS = [
    r'REFFhubuan\s*MJJ',           # Artifact umum
    r'tikprakerl',
    r'statu\b(?!\s*s)',            # "statu" tanpa "s"
    r'\b[A-Z]{2,4}[a-z]{2,5}[A-Z]', # CamelCase rusak
    r'^\s*\d+\s*$',                # Baris hanya angka (nomor halaman)
    r'Sakernas Februari 2026\s+\d+\s+Pedoman Pendataan',  # Header/footer
    r'Pedoman Pendataan\s+\d+\s+Sakernas Februari 2026',
]

def cleanup_ocr_artifacts(text: str) -> str:
    """Bersihkan noise dari hasil OCR"""
    cleaned = text
    
    for pattern in OCR_NOISE_PATTERNS:
        cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE)
    
    # Hapus multiple blank lines
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    
    # Fix spacing issues
    cleaned = re.sub(r'  +', ' ', cleaned)
    
    # Hapus spasi di dalam kata (artifact OCR)
    # Contoh: "pe ng ump ul an" -> "pengumpulan"
    # Hanya untuk kata pendek yang terpecah
    cleaned = re.sub(r'\b(\w)\s(\w)\s(\w)\s(\w)\b', r'\1\2\3\4', cleaned)
    
    return cleaned.strip()


# ============================================
# 2. METADATA EXTRACTION
# ============================================

# Pattern untuk detect tipe dokumen BPS
DOCUMENT_TYPE_PATTERNS = {
    'pedoman_pendataan': r'pedoman\s+pendataan|buped\s+pendataan',
    'pedoman_pemeriksaan': r'pedoman\s+pemeriksaan|buped\s+pemeriksaan',
    'pedoman_teknis': r'pedoman\s+teknis|buku\s+pedoman\s+teknis',
    'kuesioner': r'kuesioner|daftar\s+isian|e-form',
    'buku_kode': r'buku\s+kode|klasifikasi|kbli|kbji',
    'materi_pelatihan': r'materi\s+pelatihan|modul\s+\d+',
}

# Pattern untuk extract survei/sensus
SURVEY_PATTERNS = {
    'sakernas': r'sakernas|survei\s+angkatan\s+kerja',
    'susenas': r'susenas|survei\s+sosial\s+ekonomi',
    'sensus_penduduk': r'sensus\s+penduduk|sp\d{4}',
    'sensus_pertanian': r'sensus\s+pertanian|st\d{4}',
}

# Pattern untuk periode
PERIOD_PATTERNS = [
    r'(februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)\s*(20\d{2})',
    r'(20\d{2})\s*(februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)',
    r'triwulan\s*([IVX]+)\s*(20\d{2})',
    r'semester\s*([12])\s*(20\d{2})',
]


def extract_metadata_from_filename(filename: str) -> Dict:
    """Extract metadata dari nama file"""
    metadata = {
        'original_filename': filename,
        'document_type': None,
        'survey_name': None,
        'period': None,
        'year': None,
    }
    
    filename_lower = filename.lower()
    
    # Detect document type
    for doc_type, pattern in DOCUMENT_TYPE_PATTERNS.items():
        if re.search(pattern, filename_lower):
            metadata['document_type'] = doc_type
            break
    
    # Detect survey name
    for survey, pattern in SURVEY_PATTERNS.items():
        if re.search(pattern, filename_lower):
            metadata['survey_name'] = survey
            break
    
    # Detect period
    for pattern in PERIOD_PATTERNS:
        match = re.search(pattern, filename_lower)
        if match:
            groups = match.groups()
            if len(groups) >= 2:
                # Determine which is month/period and which is year
                for g in groups:
                    if g.isdigit() and len(g) == 4:
                        metadata['year'] = int(g)
                    elif g.isdigit():
                        metadata['period'] = g
                    else:
                        metadata['period'] = g.capitalize()
            break
    
    return metadata


def extract_metadata_from_content(content: str) -> Dict:
    """Extract metadata tambahan dari konten dokumen"""
    metadata = {
        'keywords': [],
        'key_concepts': [],
        'mentioned_forms': [],
        'mentioned_roles': [],
    }
    
    content_lower = content.lower()
    
    # Extract mentioned forms
    form_pattern = r'e-form\s+[A-Z0-9\.\-]+|sak\.feb\d+[A-Z\-]*'
    forms = set(re.findall(form_pattern, content, re.IGNORECASE))
    metadata['mentioned_forms'] = list(forms)
    
    # Extract roles
    roles = []
    if re.search(r'\bppl\b', content_lower):
        roles.append('PPL')
    if re.search(r'\bpml\b', content_lower):
        roles.append('PML')
    if re.search(r'\badmin\b', content_lower):
        roles.append('Admin')
    metadata['mentioned_roles'] = roles
    
    # Extract key concepts (definisi penting)
    concept_patterns = [
        r'(angkatan kerja|pengangguran|bekerja|bukan angkatan kerja)',
        r'(rumah tangga|keluarga|bangunan tempat tinggal)',
        r'(sls|satuan lingkungan setempat)',
        r'(fasih|capi|computer assisted)',
        r'(pemutakhiran|updating|pendataan)',
    ]
    
    concepts = set()
    for pattern in concept_patterns:
        matches = re.findall(pattern, content_lower)
        concepts.update(matches)
    metadata['key_concepts'] = list(concepts)
    
    # Generate keywords from headings
    heading_pattern = r'^#+\s+(.+)$'
    headings = re.findall(heading_pattern, content, re.MULTILINE)
    keywords = []
    for heading in headings[:10]:  # Max 10 keywords from headings
        # Clean and normalize
        kw = re.sub(r'[^\w\s]', '', heading).strip().lower()
        if len(kw) > 3:
            keywords.append(kw)
    metadata['keywords'] = keywords
    
    return metadata


# ============================================
# 3. ENHANCED CHUNK PROCESSING
# ============================================

def enhance_chunk(chunk_content: str, source_file: str, chunk_id: int) -> Dict:
    """Enhance single chunk dengan metadata dan cleanup"""
    
    # Cleanup
    cleaned_content = cleanup_ocr_artifacts(chunk_content)
    
    # Extract metadata
    file_metadata = extract_metadata_from_filename(source_file)
    content_metadata = extract_metadata_from_content(cleaned_content)
    
    # Merge metadata
    enhanced_metadata = {
        **file_metadata,
        **content_metadata,
        'chunk_id': chunk_id,
        'char_count': len(cleaned_content),
        'word_count': len(cleaned_content.split()),
        'processed_at': datetime.now().isoformat(),
    }
    
    return {
        'content': cleaned_content,
        'metadata': enhanced_metadata,
    }


def process_markdown_file(md_path: Path) -> Tuple[str, Dict]:
    """Process single markdown file dengan enhancement"""
    
    content = md_path.read_text(encoding='utf-8')
    source_file = md_path.stem
    
    # Cleanup
    cleaned = cleanup_ocr_artifacts(content)
    
    # Extract metadata
    file_meta = extract_metadata_from_filename(source_file)
    content_meta = extract_metadata_from_content(cleaned)
    
    combined_meta = {
        **file_meta,
        **content_meta,
        'file_path': str(md_path),
        'processed_at': datetime.now().isoformat(),
    }
    
    return cleaned, combined_meta


def enhance_converted_folder(converted_dir: Path) -> None:
    """
    Process semua file di folder converted/
    - Cleanup semua markdown files
    - Generate enhanced index
    """
    converted_dir = Path(converted_dir)
    
    if not converted_dir.exists():
        print(f"❌ Directory not found: {converted_dir}")
        return
    
    md_files = list(converted_dir.rglob('*.md'))
    
    if not md_files:
        print(f"⚠️ No markdown files found in {converted_dir}")
        return
    
    print(f"📁 Found {len(md_files)} markdown files")
    print("-" * 50)
    
    all_metadata = []
    
    for md_path in md_files:
        if md_path.name == 'README.md':
            continue
            
        print(f"🔧 Processing: {md_path.name}")
        
        try:
            cleaned, metadata = process_markdown_file(md_path)
            
            # Overwrite with cleaned version
            md_path.write_text(cleaned, encoding='utf-8')
            
            all_metadata.append(metadata)
            
        except Exception as e:
            print(f"   ⚠️ Error: {e}")
    
    # Save master index
    index_path = converted_dir / 'master_index.json'
    index_path.write_text(
        json.dumps(all_metadata, indent=2, ensure_ascii=False),
        encoding='utf-8'
    )
    
    print("-" * 50)
    print(f"✅ Processed {len(all_metadata)} files")
    print(f"📋 Master index saved to: {index_path}")


# ============================================
# CLI
# ============================================

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python enhance.py <converted_directory>")
        print("Example: python enhance.py ../converted/")
        sys.exit(1)
    
    converted_dir = Path(sys.argv[1])
    enhance_converted_folder(converted_dir)
