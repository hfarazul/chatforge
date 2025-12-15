"""
Document format conversion utilities for Pixeltable.

Pixeltable's DocumentSplitter only supports: PDF, TXT, HTML
Other formats (DOCX, MD) need to be converted before processing.
"""

import tempfile
from pathlib import Path
from typing import Optional, Set


# Formats natively supported by Pixeltable DocumentSplitter
PIXELTABLE_NATIVE_FORMATS: Set[str] = {".pdf", ".txt", ".html"}

# Formats that need conversion
CONVERT_FORMATS: Set[str] = {".docx", ".md"}

# All supported formats (for user-facing UI)
ALL_SUPPORTED_FORMATS: Set[str] = PIXELTABLE_NATIVE_FORMATS | CONVERT_FORMATS


def convert_docx_to_txt(file_path: str, output_path: Optional[str] = None) -> str:
    """
    Convert a DOCX file to plain text.

    Args:
        file_path: Path to the DOCX file
        output_path: Optional output path for TXT file

    Returns:
        Path to the created TXT file
    """
    from docx import Document

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"DOCX file not found: {file_path}")

    # Read DOCX content
    doc = Document(file_path)
    text_parts = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            text_parts.append(text)

    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_text.append(cell_text)
            if row_text:
                text_parts.append(" | ".join(row_text))

    full_text = "\n\n".join(text_parts)

    # Write to output file
    if output_path is None:
        temp_dir = tempfile.gettempdir()
        output_path = str(Path(temp_dir) / f"{path.stem}.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(full_text)

    return output_path


def convert_md_to_txt(file_path: str, output_path: Optional[str] = None) -> str:
    """
    Convert a Markdown file to plain text.

    Strips markdown formatting while preserving content structure.

    Args:
        file_path: Path to the MD file
        output_path: Optional output path for TXT file

    Returns:
        Path to the created TXT file
    """
    import re

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Markdown file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Strip common markdown formatting
    # Remove headers (keep text)
    content = re.sub(r'^#+\s*', '', content, flags=re.MULTILINE)

    # Remove bold/italic markers
    content = re.sub(r'\*\*([^*]+)\*\*', r'\1', content)
    content = re.sub(r'\*([^*]+)\*', r'\1', content)
    content = re.sub(r'__([^_]+)__', r'\1', content)
    content = re.sub(r'_([^_]+)_', r'\1', content)

    # Remove inline code markers
    content = re.sub(r'`([^`]+)`', r'\1', content)

    # Remove link formatting (keep link text)
    content = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', content)

    # Remove image formatting
    content = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', content)

    # Remove blockquotes marker
    content = re.sub(r'^>\s*', '', content, flags=re.MULTILINE)

    # Remove horizontal rules
    content = re.sub(r'^[-*_]{3,}\s*$', '', content, flags=re.MULTILINE)

    # Clean up extra whitespace
    content = re.sub(r'\n{3,}', '\n\n', content)
    content = content.strip()

    # Write to output file
    if output_path is None:
        temp_dir = tempfile.gettempdir()
        output_path = str(Path(temp_dir) / f"{path.stem}.txt")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    return output_path


def prepare_for_pixeltable(file_path: str) -> str:
    """
    Prepare a document for Pixeltable by converting unsupported formats to TXT.

    Args:
        file_path: Path to the document file

    Returns:
        Path to the file ready for Pixeltable (may be a converted file)
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext in PIXELTABLE_NATIVE_FORMATS:
        return file_path

    if ext == ".docx":
        return convert_docx_to_txt(file_path)

    if ext == ".md":
        return convert_md_to_txt(file_path)

    raise ValueError(
        f"Unsupported document format: {ext}. "
        f"Supported: {', '.join(sorted(ALL_SUPPORTED_FORMATS))}"
    )


def needs_conversion(file_path: str) -> bool:
    """Check if a document needs conversion before Pixeltable can process it."""
    path = Path(file_path)
    return path.suffix.lower() in CONVERT_FORMATS


def is_supported(file_path: str) -> bool:
    """Check if a file format is supported (directly or via conversion)."""
    path = Path(file_path)
    return path.suffix.lower() in ALL_SUPPORTED_FORMATS
