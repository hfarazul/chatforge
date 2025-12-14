"""Pixeltable Data Manager for RAG Chatbot Framework"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import pixeltable as pxt

from ..config import get_config


# Type mapping from config strings to Pixeltable types
TYPE_MAP = {
    "string": pxt.String,
    "str": pxt.String,
    "int": pxt.Int,
    "integer": pxt.Int,
    "float": pxt.Float,
    "double": pxt.Float,
    "bool": pxt.Bool,
    "boolean": pxt.Bool,
    "image": pxt.Image,
    "video": pxt.Video,
    "audio": pxt.Audio,
    "document": pxt.Document,
    "json": pxt.Json,
    "array": pxt.Array,
}


class DataManager:
    """
    Manages Pixeltable tables and data operations.

    Provides a high-level interface for:
    - Creating tables from config
    - Inserting/updating/deleting data
    - Similarity search with embeddings
    - Hybrid queries (filters + semantic search)
    """

    _instance: Optional["DataManager"] = None

    def __new__(cls) -> "DataManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.config = get_config()
        self._tables: Dict[str, pxt.Table] = {}
        self._initialized = True

    def initialize(self) -> None:
        """Initialize Pixeltable and create tables from config"""
        # Set custom data directory if specified
        data_dir = self.config.get("data.pixeltable_dir")
        if data_dir:
            data_path = Path(data_dir).resolve()
            data_path.mkdir(parents=True, exist_ok=True)
            # Pixeltable uses this env var for data directory
            os.environ["PIXELTABLE_HOME"] = str(data_path)

        # Create tables defined in config
        tables_config = self.config.get("data.tables", [])
        for table_config in tables_config:
            self._ensure_table_exists(table_config)

    def _ensure_table_exists(self, table_config: Dict[str, Any]) -> pxt.Table:
        """Create table if it doesn't exist, or get existing table"""
        table_name = table_config["name"]

        try:
            # Try to get existing table
            table = pxt.get_table(table_name)
            self._tables[table_name] = table
            return table
        except Exception:
            # Table doesn't exist, create it
            pass

        # Build schema from config
        schema = {}
        for col_name, col_type in table_config.get("schema", {}).items():
            pxt_type = TYPE_MAP.get(col_type.lower())
            if pxt_type is None:
                raise ValueError(f"Unknown column type: {col_type}")
            schema[col_name] = pxt_type

        # Create the table
        table = pxt.create_table(table_name, schema)
        self._tables[table_name] = table

        # Add embedding indexes for specified columns
        embedding_columns = table_config.get("embedding_columns", [])
        for col_name in embedding_columns:
            if col_name in schema:
                self._add_embedding_index(table, col_name)

        return table

    def _add_embedding_index(self, table: pxt.Table, column_name: str) -> None:
        """Add embedding index to a column for similarity search"""
        embedding_config = self.config.get("embeddings", {})
        model_name = embedding_config.get("model", "all-MiniLM-L6-v2")

        try:
            # Use sentence-transformers for embeddings
            from pixeltable.functions.huggingface import sentence_transformer

            table.add_embedding_index(
                column_name,
                embedding=sentence_transformer.using(model_id=f"sentence-transformers/{model_name}")
            )
        except Exception as e:
            print(f"Warning: Could not add embedding index for {column_name}: {e}")

    def get_table(self, table_name: str) -> Optional[pxt.Table]:
        """Get a table by name"""
        if table_name in self._tables:
            return self._tables[table_name]

        try:
            table = pxt.get_table(table_name)
            self._tables[table_name] = table
            return table
        except Exception:
            return None

    def insert(self, table_name: str, data: List[Dict[str, Any]] | pd.DataFrame) -> int:
        """
        Insert data into a table.

        Args:
            table_name: Name of the table
            data: List of dicts or pandas DataFrame

        Returns:
            Number of rows inserted
        """
        table = self.get_table(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found")

        if isinstance(data, pd.DataFrame):
            data = data.to_dict(orient="records")

        table.insert(data)
        return len(data)

    def search(
        self,
        table_name: str,
        query: str,
        column: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> pd.DataFrame:
        """
        Semantic similarity search on a table.

        Args:
            table_name: Name of the table to search
            query: Search query string
            column: Column to search (must have embedding index)
            top_k: Number of results to return
            filters: Optional dict of column:value filters

        Returns:
            DataFrame with search results
        """
        table = self.get_table(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found")

        # Get similarity score
        col = getattr(table, column)
        sim = col.similarity(query)

        # Apply filters if provided
        q = table
        if filters:
            for filter_col, filter_val in filters.items():
                filter_column = getattr(table, filter_col)
                q = q.where(filter_column == filter_val)

        # Order by similarity and limit results
        q = q.order_by(sim, asc=False).limit(top_k)

        # Collect all columns (default behavior) plus similarity score
        # Adding computed column for similarity
        result = q.collect()
        df = result.to_pandas()

        # Add similarity scores by re-running similarity computation
        # (This is a workaround - Pixeltable returns all columns by default)
        return df

    def query(
        self,
        table_name: str,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
        limit: int = 100
    ) -> pd.DataFrame:
        """
        Query table with optional filters.

        Args:
            table_name: Name of the table
            filters: Dict of column:value equality filters
            order_by: Column to sort by
            limit: Max rows to return

        Returns:
            DataFrame with results
        """
        table = self.get_table(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found")

        q = table.limit(limit)

        # Apply filters
        if filters:
            for col_name, value in filters.items():
                col = getattr(table, col_name)
                q = q.where(col == value)

        # Apply ordering
        if order_by:
            order_col = getattr(table, order_by.lstrip("-"))
            asc = not order_by.startswith("-")
            q = q.order_by(order_col, asc=asc)

        return q.collect().to_pandas()

    def delete(self, table_name: str, filters: Dict[str, Any]) -> int:
        """
        Delete rows matching filters.

        Args:
            table_name: Name of the table
            filters: Dict of column:value filters (rows matching ALL will be deleted)

        Returns:
            Number of rows deleted
        """
        table = self.get_table(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found")

        # Build filter condition
        condition = None
        for col_name, value in filters.items():
            col = getattr(table, col_name)
            if condition is None:
                condition = col == value
            else:
                condition = condition & (col == value)

        if condition is not None:
            # Get count before delete
            count = table.where(condition).count()
            table.delete(where=condition)
            return count

        return 0

    def list_tables(self) -> List[str]:
        """List all available tables"""
        return list(pxt.list_tables())

    def drop_table(self, table_name: str) -> bool:
        """Drop a table"""
        try:
            pxt.drop_table(table_name)
            self._tables.pop(table_name, None)
            return True
        except Exception:
            return False


# Convenience function
def get_data_manager() -> DataManager:
    """Get the global DataManager instance"""
    return DataManager()
