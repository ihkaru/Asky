"""
Knowledge Base PDF to Markdown Converter
Menggunakan Docling untuk konversi dokumen BPS

Usage:
    # Konversi satu file
    python convert.py path/to/file.pdf
    
    # Konversi semua PDF dalam folder
    python convert.py path/to/folder/
    
    # Konversi dengan output folder custom
    python convert.py path/to/file.pdf --output path/to/output/
    
    # Konversi dengan chunking (untuk dokumen besar 600+ halaman)
    python convert.py path/to/large-file.pdf --chunk
    python convert.py path/to/large-file.pdf --chunk --chunk-size 2000 --overlap 200
    
    # Konversi dengan enhancement otomatis (cleanup OCR + metadata extraction)
    python convert.py path/to/file.pdf --enhance
    
    # Full pipeline: konversi + chunking + enhancement
    python convert.py path/to/file.pdf --chunk --enhance
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime


def get_output_path(source_path: Path, sources_root: Path, converted_root: Path) -> Path:
    """
    Mirror struktur folder dari sources/ ke converted/
    
    Contoh:
        sources/survey-sensus/sakernas/2026-02/pedoman/file.pdf
        -> converted/survey-sensus/sakernas/2026-02/pedoman/file.md
    """
    try:
        relative = source_path.relative_to(sources_root)
        output_path = converted_root / relative.with_suffix('.md')
        return output_path
    except ValueError:
        # Jika file tidak dalam sources/, simpan di converted/ langsung
        return converted_root / source_path.with_suffix('.md').name


def normalize_filename(filename: str) -> str:
    """
    Normalize nama file untuk markdown
    - Lowercase
    - Spasi -> hyphen
    - Hapus karakter spesial
    """
    import re
    # Lowercase dan ganti spasi
    normalized = filename.lower().replace(' ', '-')
    # Hapus karakter yang tidak diinginkan
    normalized = re.sub(r'[^\w\-\.]', '', normalized)
    # Hapus multiple hyphens
    normalized = re.sub(r'-+', '-', normalized)
    return normalized


def convert_single_file(pdf_path: Path, output_path: Path, normalize_names: bool = False) -> bool:
    """
    Konversi satu file PDF ke Markdown menggunakan Docling
    """
    try:
        from docling.document_converter import DocumentConverter
        
        print(f"📄 Converting: {pdf_path.name}")
        
        # Initialize converter
        converter = DocumentConverter()
        
        # Convert
        result = converter.convert(str(pdf_path))
        
        # Export to markdown
        markdown_content = result.document.export_to_markdown()
        
        # Add metadata header
        metadata_header = f"""---
source: {pdf_path.name}
converted_at: {datetime.now().isoformat()}
---

"""
        final_content = metadata_header + markdown_content
        
        # Determine output filename
        if normalize_names:
            output_filename = normalize_filename(pdf_path.stem) + '.md'
            output_path = output_path.parent / output_filename
        
        # Create output directory if needed
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write output
        output_path.write_text(final_content, encoding='utf-8')
        
        print(f"✅ Saved: {output_path}")
        return True
        
    except ImportError:
        print("❌ Error: Docling not installed. Run: pip install docling")
        return False
    except Exception as e:
        print(f"❌ Error converting {pdf_path.name}: {e}")
        return False


def convert_directory(source_dir: Path, sources_root: Path, converted_root: Path, normalize_names: bool = False) -> tuple[int, int]:
    """
    Konversi semua PDF dalam direktori (rekursif)
    Returns: (success_count, fail_count)
    """
    pdf_files = list(source_dir.rglob('*.pdf'))
    
    if not pdf_files:
        print(f"⚠️ No PDF files found in {source_dir}")
        return 0, 0
    
    print(f"📁 Found {len(pdf_files)} PDF files")
    print("-" * 50)
    
    success = 0
    failed = 0
    
    for pdf_path in pdf_files:
        output_path = get_output_path(pdf_path, sources_root, converted_root)
        
        if convert_single_file(pdf_path, output_path, normalize_names):
            success += 1
        else:
            failed += 1
    
    return success, failed


def main():
    parser = argparse.ArgumentParser(
        description='Convert PDF documents to Markdown using Docling',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    parser.add_argument(
        'input',
        type=str,
        help='Path to PDF file or directory containing PDFs'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='Output path (file for single file, directory for batch)'
    )
    
    parser.add_argument(
        '--normalize', '-n',
        action='store_true',
        help='Normalize output filenames (lowercase, no spaces)'
    )
    
    parser.add_argument(
        '--sources-root',
        type=str,
        default=None,
        help='Root of sources directory (for mirroring structure)'
    )
    
    parser.add_argument(
        '--converted-root',
        type=str,
        default=None,
        help='Root of converted directory'
    )
    
    # Chunking arguments for large documents
    parser.add_argument(
        '--chunk', '-c',
        action='store_true',
        help='Enable chunking for large documents (600+ pages)'
    )
    
    parser.add_argument(
        '--chunk-size',
        type=int,
        default=2000,
        help='Maximum chunk size in characters (default: 2000, ~500 tokens)'
    )
    
    parser.add_argument(
        '--overlap',
        type=int,
        default=200,
        help='Overlap between chunks in characters (default: 200, ~10%%)'
    )
    
    # Enhancement argument
    parser.add_argument(
        '--enhance', '-e',
        action='store_true',
        help='Auto cleanup OCR artifacts and extract metadata after conversion'
    )
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    
    if not input_path.exists():
        print(f"❌ Error: Path not found: {input_path}")
        sys.exit(1)
    
    # Determine knowledge-base root
    # Determine knowledge-base root
    kb_root = Path(__file__).parent.parent
    
    if args.sources_root:
        sources_root = Path(args.sources_root)
    else:
        # Smart detection for sources root
        # If input is inside standard sources/ folder, use sources/ as root
        # If input is external, use the input directory itself as root (to preserve relative structure)
        default_sources = kb_root / 'sources'
        try:
            # Check if input path is related to default sources
            # Use resolve() to handle absolute/relative path mixing
            abs_input = input_path.resolve()
            abs_default_sources = default_sources.resolve()
            
            if abs_input.is_relative_to(abs_default_sources):
                sources_root = default_sources
            else:
                # External path
                sources_root = input_path if input_path.is_dir() else input_path.parent
        except (AttributeError, ValueError):
            # Fallback for older python or path errors
            try:
                # Pre-3.9 fallback for is_relative_to
                input_path.resolve().relative_to(default_sources.resolve())
                sources_root = default_sources
            except ValueError:
                sources_root = input_path if input_path.is_dir() else input_path.parent

    converted_root = Path(args.converted_root) if args.converted_root else kb_root / 'converted'
    
    print("=" * 50)
    print("📚 BPS Knowledge Base Converter")
    if args.chunk:
        print(f"📦 Chunking enabled: size={args.chunk_size}, overlap={args.overlap}")
    if args.enhance:
        print("🔧 Enhancement enabled: OCR cleanup + metadata extraction")
    print("=" * 50)
    
    if input_path.is_file():
        # Single file conversion
        if args.output:
            output_path = Path(args.output)
        else:
            output_path = get_output_path(input_path, sources_root, converted_root)
        
        success = convert_single_file(input_path, output_path, args.normalize)
        
        # Apply chunking if requested
        if success and args.chunk:
            try:
                from chunking import hybrid_chunk, save_chunks_as_individual_files
                
                print(f"\n📦 Chunking {output_path.name}...")
                markdown_content = output_path.read_text(encoding='utf-8')
                
                chunks = hybrid_chunk(
                    markdown_content,
                    source_file=input_path.name,
                    max_chunk_size=args.chunk_size,
                    overlap=args.overlap
                )
                
                # Save chunks to separate folder
                chunks_dir = output_path.parent / f"{output_path.stem}_chunks"
                save_chunks_as_individual_files(chunks, chunks_dir)
                
                print(f"📊 Created {len(chunks)} chunks")
                
            except ImportError:
                print("⚠️ Chunking module not found. Skipping chunking.")
            except Exception as e:
                print(f"⚠️ Error during chunking: {e}")
        
        # Apply enhancement if requested
        if success and args.enhance:
            try:
                from enhance import process_markdown_file, cleanup_ocr_artifacts
                import json
                
                print(f"\n🔧 Enhancing {output_path.name}...")
                
                # Process main file
                cleaned, metadata = process_markdown_file(output_path)
                output_path.write_text(cleaned, encoding='utf-8')
                
                # Save metadata
                meta_path = output_path.with_suffix('.meta.json')
                meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding='utf-8')
                
                print(f"✅ Enhanced and saved metadata to {meta_path.name}")
                
                # Process chunks if they exist
                chunks_dir = output_path.parent / f"{output_path.stem}_chunks"
                if chunks_dir.exists():
                    chunk_files = list(chunks_dir.glob('*.md'))
                    for chunk_file in chunk_files:
                        content = chunk_file.read_text(encoding='utf-8')
                        cleaned = cleanup_ocr_artifacts(content)
                        chunk_file.write_text(cleaned, encoding='utf-8')
                    print(f"✅ Enhanced {len(chunk_files)} chunks")
                
            except ImportError:
                print("⚠️ Enhancement module not found. Skipping enhancement.")
            except Exception as e:
                print(f"⚠️ Error during enhancement: {e}")
        
        sys.exit(0 if success else 1)
        
    elif input_path.is_dir():
        # Directory conversion
        success, failed = convert_directory(
            input_path, 
            sources_root, 
            converted_root,
            args.normalize
        )
        
        print("-" * 50)
        print(f"📊 Results: {success} success, {failed} failed")
        
        if args.chunk:
            print("\n⚠️ Note: --chunk option is only for single file conversion.")
            print("   For batch chunking, convert first then run chunking separately.")
        
        # Apply enhancement to all converted files
        if args.enhance and success > 0:
            try:
                from enhance import enhance_converted_folder
                
                print(f"\n🔧 Enhancing all converted files...")
                enhance_converted_folder(converted_root)
                
            except ImportError:
                print("⚠️ Enhancement module not found. Skipping enhancement.")
            except Exception as e:
                print(f"⚠️ Error during enhancement: {e}")
        
        sys.exit(0 if failed == 0 else 1)


if __name__ == '__main__':
    main()


