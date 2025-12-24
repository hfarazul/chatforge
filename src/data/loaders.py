"""File loaders for importing data into Pixeltable tables"""

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

import pandas as pd


# Supported document extensions for upload (user-facing)
SUPPORTED_DOC_EXTENSIONS: Set[str] = {".pdf", ".docx", ".txt", ".md", ".html"}

# Formats natively supported by Pixeltable DocumentSplitter
PIXELTABLE_NATIVE_FORMATS: Set[str] = {".pdf", ".txt", ".md", ".html"}

# Formats that need conversion to TXT before Pixeltable can process them
CONVERT_TO_TXT_FORMATS: Set[str] = {".docx"}


def load_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    Load data from a CSV file.

    Args:
        file_path: Path to CSV file

    Returns:
        List of dictionaries (one per row)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    df = pd.read_csv(file_path)

    # Convert NaN to empty string for object (string) columns
    # and to None for other columns
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].fillna("")
        else:
            df[col] = df[col].where(pd.notna(df[col]), None)

    return df.to_dict(orient="records")


def load_json(file_path: str) -> List[Dict[str, Any]]:
    """
    Load data from a JSON file.

    Supports both:
    - Array of objects: [{"key": "value"}, ...]
    - Single object with array values: {"data": [...]}

    Args:
        file_path: Path to JSON file

    Returns:
        List of dictionaries (one per row)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")

    with open(file_path, "r") as f:
        data = json.load(f)

    # Handle different JSON structures
    if isinstance(data, list):
        return data
    elif isinstance(data, dict):
        # Look for common keys that contain arrays
        for key in ["data", "items", "records", "rows"]:
            if key in data and isinstance(data[key], list):
                return data[key]
        # If it's a single object, wrap it in a list
        return [data]
    else:
        raise ValueError(f"Unsupported JSON structure in {file_path}")


def load_jsonl(file_path: str) -> List[Dict[str, Any]]:
    """
    Load data from a JSONL (JSON Lines) file.

    Args:
        file_path: Path to JSONL file

    Returns:
        List of dictionaries (one per line)
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"JSONL file not found: {file_path}")

    records = []
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    return records


def load_file(file_path: str) -> List[Dict[str, Any]]:
    """
    Auto-detect file type and load data.

    Supports: .csv, .json, .jsonl

    Args:
        file_path: Path to data file

    Returns:
        List of dictionaries
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return load_csv(file_path)
    elif suffix == ".json":
        return load_json(file_path)
    elif suffix == ".jsonl":
        return load_jsonl(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Supported: .csv, .json, .jsonl")


# ============================================================================
# Document Utilities (for document tables with pxt.Document type)
# ============================================================================


def validate_document(file_path: str) -> bool:
    """
    Validate that a file is a supported document type.

    Args:
        file_path: Path to the document file

    Returns:
        True if valid

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file type is not supported
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    if path.suffix.lower() not in SUPPORTED_DOC_EXTENSIONS:
        raise ValueError(
            f"Unsupported document type: {path.suffix}. "
            f"Supported: {', '.join(sorted(SUPPORTED_DOC_EXTENSIONS))}"
        )

    return True


def get_document_metadata(file_path: str) -> Dict[str, Any]:
    """
    Extract basic metadata from a document file.

    Args:
        file_path: Path to the document file

    Returns:
        Dict with filename, title, extension, size_bytes, modified_at
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    stat = path.stat()

    return {
        "filename": path.name,
        "title": path.stem,
        "extension": path.suffix.lower(),
        "size_bytes": stat.st_size,
        "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
    }


def scan_documents(
    directory: str,
    extensions: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """
    Scan directory for documents and return metadata for each.

    Args:
        directory: Path to directory containing documents
        extensions: List of extensions to include (default: all supported)

    Returns:
        List of dicts with path, title, filename, extension, size_bytes
    """
    dir_path = Path(directory)

    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")

    if not dir_path.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    if extensions is None:
        extensions = list(SUPPORTED_DOC_EXTENSIONS)

    documents = []
    for ext in extensions:
        # Normalize extension format
        if not ext.startswith("."):
            ext = f".{ext}"

        for file_path in dir_path.glob(f"**/*{ext}"):
            metadata = get_document_metadata(str(file_path))
            documents.append({
                "path": str(file_path.resolve()),
                **metadata
            })

    return documents


def is_supported_document(file_path: str) -> bool:
    """
    Check if a file is a supported document type.

    Args:
        file_path: Path to the file

    Returns:
        True if the file extension is supported
    """
    path = Path(file_path)
    return path.suffix.lower() in SUPPORTED_DOC_EXTENSIONS
