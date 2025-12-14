"""File loaders for importing data into Pixeltable tables"""

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd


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
