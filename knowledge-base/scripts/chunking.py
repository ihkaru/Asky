"""
Chunking utilities untuk dokumen besar (600+ halaman)
Menggunakan strategi hybrid untuk RAG yang optimal

Best Practices:
1. Structural Chunking - Split berdasarkan hierarki heading
2. Overlapping - 10-20% overlap untuk menjaga konteks
3. Metadata Enrichment - Simpan info bab/section di setiap chunk
"""

from pathlib import Path
from typing import List, Dict, Optional
import re
import json


class DocChunk:
    """Representasi satu chunk dokumen dengan metadata"""
    
    def __init__(
        self, 
        content: str, 
        chunk_id: int,
        source_file: str,
        page_start: Optional[int] = None,
        page_end: Optional[int] = None,
        section_hierarchy: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ):
        self.content = content
        self.chunk_id = chunk_id
        self.source_file = source_file
        self.page_start = page_start
        self.page_end = page_end
        self.section_hierarchy = section_hierarchy or []
        self.metadata = metadata or {}
        
    def to_dict(self) -> dict:
        return {
            "chunk_id": self.chunk_id,
            "content": self.content,
            "source_file": self.source_file,
            "page_start": self.page_start,
            "page_end": self.page_end,
            "section_hierarchy": self.section_hierarchy,
            "metadata": self.metadata,
            "char_count": len(self.content)
        }
    
    def get_context_prefix(self) -> str:
        """Generate context prefix untuk membantu LLM memahami posisi chunk"""
        if self.section_hierarchy:
            hierarchy = " > ".join(self.section_hierarchy)
            return f"[Sumber: {self.source_file}] [Section: {hierarchy}]\n\n"
        return f"[Sumber: {self.source_file}]\n\n"


def split_by_headings(markdown_content: str, source_file: str) -> List[DocChunk]:
    """
    Split markdown berdasarkan heading hierarchy (##, ###, etc.)
    Cocok untuk buku pedoman dengan struktur bab yang jelas
    """
    chunks = []
    current_hierarchy = []
    current_content = []
    chunk_id = 0
    
    # Regex untuk mendeteksi heading
    heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
    
    lines = markdown_content.split('\n')
    
    for line in lines:
        heading_match = heading_pattern.match(line)
        
        if heading_match:
            # Simpan chunk sebelumnya jika ada content
            if current_content and ''.join(current_content).strip():
                chunks.append(DocChunk(
                    content='\n'.join(current_content),
                    chunk_id=chunk_id,
                    source_file=source_file,
                    section_hierarchy=current_hierarchy.copy()
                ))
                chunk_id += 1
                current_content = []
            
            # Update hierarchy
            level = len(heading_match.group(1))
            heading_text = heading_match.group(2)
            
            # Trim hierarchy to current level
            current_hierarchy = current_hierarchy[:level-1]
            current_hierarchy.append(heading_text)
            
            current_content.append(line)
        else:
            current_content.append(line)
    
    # Simpan chunk terakhir
    if current_content and ''.join(current_content).strip():
        chunks.append(DocChunk(
            content='\n'.join(current_content),
            chunk_id=chunk_id,
            source_file=source_file,
            section_hierarchy=current_hierarchy.copy()
        ))
    
    return chunks


def split_with_overlap(
    markdown_content: str, 
    source_file: str,
    chunk_size: int = 1500,      # ~375 tokens (1 token ≈ 4 chars)
    overlap: int = 200           # ~50 tokens overlap
) -> List[DocChunk]:
    """
    Split dengan sliding window dan overlap
    Cocok untuk dokumen tanpa struktur heading yang jelas
    
    Args:
        chunk_size: Ukuran maksimal chunk dalam karakter
        overlap: Jumlah karakter overlap antar chunk
    """
    chunks = []
    chunk_id = 0
    
    # Split by paragraphs first untuk menjaga konteks
    paragraphs = re.split(r'\n\n+', markdown_content)
    
    current_chunk = []
    current_length = 0
    
    for para in paragraphs:
        para_length = len(para)
        
        # Jika paragraph tunggal lebih besar dari chunk_size, split paksa
        if para_length > chunk_size:
            # Simpan chunk saat ini dulu
            if current_chunk:
                chunks.append(DocChunk(
                    content='\n\n'.join(current_chunk),
                    chunk_id=chunk_id,
                    source_file=source_file
                ))
                chunk_id += 1
                current_chunk = []
                current_length = 0
            
            # Split paragraph besar
            words = para.split()
            temp_chunk = []
            temp_length = 0
            
            for word in words:
                if temp_length + len(word) + 1 > chunk_size:
                    chunks.append(DocChunk(
                        content=' '.join(temp_chunk),
                        chunk_id=chunk_id,
                        source_file=source_file
                    ))
                    chunk_id += 1
                    # Keep overlap
                    overlap_words = temp_chunk[-overlap // 10:] if len(temp_chunk) > overlap // 10 else []
                    temp_chunk = overlap_words
                    temp_length = sum(len(w) + 1 for w in temp_chunk)
                
                temp_chunk.append(word)
                temp_length += len(word) + 1
            
            if temp_chunk:
                current_chunk = [' '.join(temp_chunk)]
                current_length = temp_length
        
        elif current_length + para_length > chunk_size:
            # Simpan chunk saat ini
            chunks.append(DocChunk(
                content='\n\n'.join(current_chunk),
                chunk_id=chunk_id,
                source_file=source_file
            ))
            chunk_id += 1
            
            # Start chunk baru dengan overlap dari chunk sebelumnya
            if current_chunk and overlap > 0:
                # Ambil karakter terakhir sebagai overlap
                last_content = current_chunk[-1]
                overlap_text = last_content[-overlap:] if len(last_content) > overlap else last_content
                current_chunk = [overlap_text, para]
                current_length = len(overlap_text) + para_length
            else:
                current_chunk = [para]
                current_length = para_length
        else:
            current_chunk.append(para)
            current_length += para_length + 2  # +2 for \n\n
    
    # Simpan chunk terakhir
    if current_chunk:
        chunks.append(DocChunk(
            content='\n\n'.join(current_chunk),
            chunk_id=chunk_id,
            source_file=source_file
        ))
    
    return chunks


def hybrid_chunk(
    markdown_content: str,
    source_file: str,
    max_chunk_size: int = 2000,
    overlap: int = 200
) -> List[DocChunk]:
    """
    Strategi hybrid: 
    1. Split berdasarkan heading dulu
    2. Jika chunk masih terlalu besar, split dengan overlap
    
    Ini adalah strategi RECOMMENDED untuk dokumen BPS
    """
    # Step 1: Split by headings
    heading_chunks = split_by_headings(markdown_content, source_file)
    
    final_chunks = []
    chunk_id = 0
    
    for chunk in heading_chunks:
        if len(chunk.content) <= max_chunk_size:
            # Chunk sudah cukup kecil
            chunk.chunk_id = chunk_id
            final_chunks.append(chunk)
            chunk_id += 1
        else:
            # Chunk terlalu besar, split lagi dengan overlap
            sub_chunks = split_with_overlap(
                chunk.content, 
                source_file,
                chunk_size=max_chunk_size,
                overlap=overlap
            )
            
            for i, sub_chunk in enumerate(sub_chunks):
                sub_chunk.chunk_id = chunk_id
                sub_chunk.section_hierarchy = chunk.section_hierarchy.copy()
                sub_chunk.metadata["sub_part"] = i + 1
                sub_chunk.metadata["total_parts"] = len(sub_chunks)
                final_chunks.append(sub_chunk)
                chunk_id += 1
    
    return final_chunks


def save_chunks_as_individual_files(
    chunks: List[DocChunk], 
    output_dir: Path,
    include_context_prefix: bool = True
) -> Path:
    """
    Simpan setiap chunk sebagai file markdown terpisah
    Format: {basename}_chunk_{id}.md
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    source_name = Path(chunks[0].source_file).stem if chunks else "unknown"
    
    for chunk in chunks:
        filename = f"{source_name}_chunk_{chunk.chunk_id:04d}.md"
        filepath = output_dir / filename
        
        content = chunk.content
        if include_context_prefix:
            content = chunk.get_context_prefix() + content
        
        filepath.write_text(content, encoding='utf-8')
    
    # Simpan index
    index_path = output_dir / f"{source_name}_index.json"
    index_data = [chunk.to_dict() for chunk in chunks]
    index_path.write_text(json.dumps(index_data, indent=2, ensure_ascii=False), encoding='utf-8')
    
    print(f"✅ Saved {len(chunks)} chunks to {output_dir}")
    print(f"📋 Index saved to {index_path}")
    
    return output_dir


def estimate_tokens(text: str) -> int:
    """Estimasi jumlah token (rough: 1 token ≈ 4 karakter untuk bahasa Indonesia)"""
    return len(text) // 4


# ============================================
# Contoh penggunaan
# ============================================

if __name__ == "__main__":
    # Contoh markdown content
    sample_md = """
# BUKU PEDOMAN SAKERNAS FEBRUARI 2026

## BAB I PENDAHULUAN

### 1.1 Latar Belakang
SAKERNAS adalah survei yang dilakukan untuk memperoleh data ketenagakerjaan...
[konten panjang...]

### 1.2 Tujuan
Tujuan utama SAKERNAS adalah...

## BAB II KONSEP DAN DEFINISI

### 2.1 Pengertian Bekerja
Bekerja adalah kegiatan ekonomi yang dilakukan oleh seseorang...

### 2.2 Pengertian Pengangguran
Pengangguran adalah...
"""
    
    # Hybrid chunking
    chunks = hybrid_chunk(
        sample_md, 
        source_file="BUPED_SAKERNAS_FEB26.pdf",
        max_chunk_size=500,  # Lebih kecil untuk demo
        overlap=50
    )
    
    print(f"\n📊 Total chunks: {len(chunks)}")
    for chunk in chunks:
        print(f"\n--- Chunk {chunk.chunk_id} ({len(chunk.content)} chars) ---")
        print(f"Section: {' > '.join(chunk.section_hierarchy)}")
        print(chunk.content[:200] + "...")
