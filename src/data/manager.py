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
        self._views: Dict[str, pxt.Table] = {}  # Track chunk views for document tables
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
        table_type = table_config.get("type", "structured")

        try:
            # Try to get existing table
            table = pxt.get_table(table_name)
            self._tables[table_name] = table

            # For document tables, also try to get the chunks view
            if table_type == "document":
                view_name = f"{table_name}_chunks"
                try:
                    view = pxt.get_table(view_name)
                    self._views[table_name] = view
                except Exception:
                    # View doesn't exist, will be created if needed
                    pass

            return table
        except Exception:
            # Table doesn't exist, create it
            pass

        # Route to appropriate creation method based on type
        if table_type == "document":
            return self._create_document_table(table_config)
        else:
            return self._create_structured_table(table_config)

    def _create_structured_table(self, table_config: Dict[str, Any]) -> pxt.Table:
        """Create a standard structured table with embedding indexes"""
        table_name = table_config["name"]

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

    def _create_document_table(self, table_config: Dict[str, Any]) -> pxt.Table:
        """
        Create a document table with chunked view for RAG.

        Creates:
        1. Base table: stores document files and metadata
        2. Chunks view: auto-splits documents using DocumentSplitter
        3. Embedding index on chunks for semantic search
        """
        from pixeltable.iterators import DocumentSplitter

        table_name = table_config["name"]
        view_name = f"{table_name}_chunks"

        # Build schema from config
        schema = {}
        doc_column_name = None
        for col_name, col_type in table_config.get("schema", {}).items():
            pxt_type = TYPE_MAP.get(col_type.lower())
            if pxt_type is None:
                raise ValueError(f"Unknown column type: {col_type}")
            schema[col_name] = pxt_type

            # Track the document column
            if col_type.lower() == "document":
                doc_column_name = col_name

        if not doc_column_name:
            raise ValueError(
                f"Document table '{table_name}' must have a column with type 'document'"
            )

        # Create base document table
        table = pxt.create_table(table_name, schema)
        self._tables[table_name] = table

        # Get chunking config with defaults
        chunking = table_config.get("chunking", {})
        separators = chunking.get("separators", "sentence,token_limit")
        limit = chunking.get("limit", 500)
        overlap = chunking.get("overlap", 50)

        # Create chunks view with DocumentSplitter iterator
        doc_col = getattr(table, doc_column_name)
        chunks_view = pxt.create_view(
            view_name,
            table,
            iterator=DocumentSplitter.create(
                document=doc_col,
                separators=separators,
                limit=limit,
                overlap=overlap
            )
        )
        self._views[table_name] = chunks_view

        # Add embedding index on chunks view (typically 'text' column)
        embedding_columns = table_config.get("embedding_columns", [])
        for col_name in embedding_columns:
            self._add_embedding_index(chunks_view, col_name)

        print(f"Created document table '{table_name}' with chunks view '{view_name}'")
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

        For document tables, automatically searches the chunks view.

        Args:
            table_name: Name of the table to search
            query: Search query string
            column: Column to search (must have embedding index)
            top_k: Number of results to return
            filters: Optional dict of column:value filters

        Returns:
            DataFrame with search results
        """
        # Use chunks view for document tables, otherwise use the table directly
        if table_name in self._views:
            target = self._views[table_name]
        else:
            target = self.get_table(table_name)
            if target is None:
                raise ValueError(f"Table '{table_name}' not found")

        # Get similarity score
        col = getattr(target, column)
        sim = col.similarity(query)

        # Apply filters if provided
        q = target
        if filters:
            for filter_col, filter_val in filters.items():
                filter_column = getattr(target, filter_col)
                q = q.where(filter_column == filter_val)

        # Order by similarity and limit results
        q = q.order_by(sim, asc=False).limit(top_k)

        # Collect results
        result = q.collect()
        df = result.to_pandas()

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
            # For document tables, also drop the chunks view
            if table_name in self._views:
                view_name = f"{table_name}_chunks"
                try:
                    pxt.drop_table(view_name)
                except Exception:
                    pass
                self._views.pop(table_name, None)

            pxt.drop_table(table_name)
            self._tables.pop(table_name, None)
            return True
        except Exception:
            return False

    def is_document_table(self, table_name: str) -> bool:
        """Check if a table is a document table with chunks view"""
        table_config = self.config.get_table_config(table_name)
        if table_config:
            return table_config.get("type") == "document"
        return False

    def get_table_type(self, table_name: str) -> str:
        """Get the type of a table ('structured' or 'document')"""
        table_config = self.config.get_table_config(table_name)
        if table_config:
            return table_config.get("type", "structured")
        return "structured"

    def get_chunks_view(self, table_name: str) -> Optional[pxt.Table]:
        """Get the chunks view for a document table"""
        return self._views.get(table_name)

    def _get_document_column(self, table_name: str) -> Optional[str]:
        """Get the name of the document column for a document table"""
        table_config = self.config.get_table_config(table_name)
        if table_config:
            for col_name, col_type in table_config.get("schema", {}).items():
                if col_type.lower() == "document":
                    return col_name
        return None

    def insert_document(
        self,
        table_name: str,
        file_path: str,
        metadata: Dict[str, Any]
    ) -> int:
        """
        Insert a document file into a document table.

        Args:
            table_name: Name of the document table
            file_path: Path to the document file (PDF, DOCX, TXT, etc.)
            metadata: Additional fields (title, category, etc.)

        Returns:
            Number of rows inserted (always 1 for single doc)
        """
        table = self.get_table(table_name)
        if table is None:
            raise ValueError(f"Table '{table_name}' not found")

        if not self.is_document_table(table_name):
            raise ValueError(f"Table '{table_name}' is not a document table")

        doc_column = self._get_document_column(table_name)
        if not doc_column:
            raise ValueError(f"Could not find document column in table '{table_name}'")

        # Prepare record with file path and metadata
        record = {doc_column: file_path, **metadata}
        table.insert([record])

        return 1


# Convenience function
def get_data_manager() -> DataManager:
    """Get the global DataManager instance"""
    return DataManager()
