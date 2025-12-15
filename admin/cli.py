#!/usr/bin/env python3
"""
RAG Chatbot Framework - CLI Admin Tool

Commands:
    init                    Initialize Pixeltable tables from config
    load <table> <file>     Load data from CSV/JSON file into table
    list <table>            List records in a table
    show <table>            Show table schema and info
    delete <table> <column> <value>   Delete records matching condition
    clear <table>           Clear all data from a table
    drop <table>            Drop a table entirely
    rebuild-index <table>   Rebuild embedding indexes
    tables                  List all tables

    # Document commands
    upload-doc <table> <file>   Upload a single document (PDF, DOCX, TXT)
    upload-docs <table> <dir>   Upload all documents from a directory
    list-chunks <table>         List chunks from a document table

Usage:
    python -m admin.cli <command> [args]

Examples:
    python -m admin.cli init
    python -m admin.cli load products ./data/products.csv
    python -m admin.cli list products
    python -m admin.cli delete products sku SKU001
    python -m admin.cli rebuild-index products

    # Document examples
    python -m admin.cli upload-doc documents ./policies/leave-policy.pdf -t "Leave Policy"
    python -m admin.cli upload-docs documents ./docs/ -c policy
    python -m admin.cli list-chunks documents
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse

import pixeltable as pxt
from tabulate import tabulate

from src.config import get_config
from src.data.loaders import load_file
from src.data.manager import get_data_manager
from src.data.document_converter import (
    prepare_for_pixeltable,
    needs_conversion,
    ALL_SUPPORTED_FORMATS
)


def cmd_init(args):
    """Initialize Pixeltable tables from config"""
    print("Initializing tables from config...\n")

    config = get_config()
    data_manager = get_data_manager()
    data_manager.initialize()

    tables_config = config.get("data.tables", [])
    for table_config in tables_config:
        table_name = table_config.get("name")
        print(f"  Table '{table_name}': OK")

    print(f"\nInitialized {len(tables_config)} table(s)")


def cmd_load(args):
    """Load data from file into table"""
    table_name = args.table
    file_path = args.file

    print(f"Loading data from '{file_path}' into '{table_name}'...\n")

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    # Load file
    try:
        data = load_file(file_path)
        print(f"  Read {len(data)} records from file")
    except Exception as e:
        print(f"  Error reading file: {e}")
        sys.exit(1)

    # Insert into table
    try:
        count = data_manager.insert(table_name, data)
        print(f"  Inserted {count} records into '{table_name}'")
    except Exception as e:
        print(f"  Error inserting data: {e}")
        sys.exit(1)

    print("\nDone!")


def cmd_list(args):
    """List records in a table"""
    table_name = args.table
    limit = args.limit

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    # Query table
    try:
        df = data_manager.query(table_name, limit=limit)

        if df.empty:
            print(f"Table '{table_name}' is empty")
        else:
            print(f"\nTable '{table_name}' ({len(df)} records):\n")
            print(tabulate(df, headers="keys", tablefmt="simple", showindex=False))
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_show(args):
    """Show table schema and info"""
    table_name = args.table

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    try:
        table = pxt.get_table(table_name)
        print(f"\nTable: {table_name}")
        print("-" * 40)
        print(table)

        # Count rows
        count = table.count()
        print(f"\nTotal rows: {count}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_delete(args):
    """Delete records matching condition"""
    table_name = args.table
    column = args.column
    value = args.value

    print(f"Deleting from '{table_name}' where {column} = '{value}'...\n")

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    try:
        count = data_manager.delete(table_name, {column: value})
        print(f"  Deleted {count} record(s)")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_clear(args):
    """Clear all data from a table"""
    table_name = args.table

    if not args.yes:
        confirm = input(f"Are you sure you want to clear all data from '{table_name}'? [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled")
            return

    print(f"Clearing all data from '{table_name}'...\n")

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    try:
        table = pxt.get_table(table_name)
        count = table.count()
        table.delete()
        print(f"  Cleared {count} record(s)")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_drop(args):
    """Drop a table entirely"""
    table_name = args.table

    if not args.yes:
        confirm = input(f"Are you sure you want to DROP table '{table_name}'? This cannot be undone. [y/N]: ")
        if confirm.lower() != 'y':
            print("Cancelled")
            return

    print(f"Dropping table '{table_name}'...\n")

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    try:
        success = data_manager.drop_table(table_name)
        if success:
            print(f"  Table '{table_name}' dropped")
        else:
            print(f"  Failed to drop table '{table_name}'")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_rebuild_index(args):
    """Rebuild embedding indexes for a table"""
    table_name = args.table

    print(f"Rebuilding embedding indexes for '{table_name}'...\n")

    # Initialize
    config = get_config()
    data_manager = get_data_manager()
    data_manager.initialize()

    # Get embedding config
    from pixeltable.functions.huggingface import sentence_transformer

    embedding_model = config.get("embeddings.model", "all-MiniLM-L6-v2")
    embed_fn = sentence_transformer.using(model_id=f"sentence-transformers/{embedding_model}")

    # Get table config
    table_config = config.get_table_config(table_name)
    if not table_config:
        print(f"Error: Table '{table_name}' not found in config")
        sys.exit(1)

    embedding_columns = table_config.get("embedding_columns", [])
    if not embedding_columns:
        print(f"No embedding columns configured for '{table_name}'")
        return

    try:
        table = pxt.get_table(table_name)

        for col_name in embedding_columns:
            print(f"  Rebuilding index on '{col_name}'...")

            # Drop existing index
            try:
                table.drop_embedding_index(column=col_name)
                print(f"    Dropped existing index")
            except Exception:
                pass

            # Create new index
            table.add_embedding_index(col_name, embedding=embed_fn)
            print(f"    Created new index")

        print("\nDone!")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def cmd_tables(args):
    """List all tables"""
    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    tables = data_manager.list_tables()

    if not tables:
        print("No tables found")
    else:
        print(f"\nTables ({len(tables)}):\n")
        for table_name in tables:
            try:
                table = pxt.get_table(table_name)
                count = table.count()
                print(f"  {table_name}: {count} rows")
            except Exception:
                print(f"  {table_name}: (error reading)")


# ============================================================================
# Document Commands
# ============================================================================

# Use ALL_SUPPORTED_FORMATS from document_converter


def cmd_upload_doc(args):
    """Upload a single document to a document table"""
    from datetime import datetime

    table_name = args.table
    file_path = args.file
    title = args.title or Path(file_path).stem
    category = args.category or "general"
    source = args.source or ""

    print(f"Uploading document to '{table_name}'...\n")

    # Validate file
    path = Path(file_path)
    if not path.exists():
        print(f"  Error: File not found: {file_path}")
        sys.exit(1)

    if path.suffix.lower() not in ALL_SUPPORTED_FORMATS:
        print(f"  Error: Unsupported file type: {path.suffix}")
        print(f"  Supported: {', '.join(sorted(ALL_SUPPORTED_FORMATS))}")
        sys.exit(1)

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    # Check table type
    if not data_manager.is_document_table(table_name):
        print(f"  Error: '{table_name}' is not a document table")
        print("  Document tables must have type: 'document' in config")
        sys.exit(1)

    # Upload document
    converted_path = None
    try:
        # Convert DOCX/MD to TXT if needed
        if needs_conversion(str(path)):
            print(f"  Converting {path.suffix} to TXT...")
            converted_path = prepare_for_pixeltable(str(path.resolve()))
            final_path = converted_path
        else:
            final_path = str(path.resolve())

        metadata = {
            "title": title,
            "category": category,
            "source": source,
            "uploaded_at": datetime.now().isoformat()
        }
        data_manager.insert_document(table_name, final_path, metadata)

        print(f"  File: {path.name}")
        print(f"  Title: {title}")
        print(f"  Category: {category}")
        if source:
            print(f"  Source: {source}")
        print("\nDocument uploaded! Chunks will be generated automatically.")
    except Exception as e:
        print(f"  Error: {e}")
        sys.exit(1)
    finally:
        # Clean up converted file
        if converted_path:
            Path(converted_path).unlink(missing_ok=True)


def cmd_upload_docs(args):
    """Upload all documents from a directory"""
    from datetime import datetime

    table_name = args.table
    directory = args.directory
    category = args.category or "general"

    print(f"Scanning '{directory}' for documents...\n")

    # Validate directory
    dir_path = Path(directory)
    if not dir_path.exists():
        print(f"  Error: Directory not found: {directory}")
        sys.exit(1)

    if not dir_path.is_dir():
        print(f"  Error: Not a directory: {directory}")
        sys.exit(1)

    # Find documents
    documents = []
    for ext in ALL_SUPPORTED_FORMATS:
        for file_path in dir_path.glob(f"**/*{ext}"):
            documents.append(file_path)

    if not documents:
        print(f"  No documents found (supported: {', '.join(sorted(ALL_SUPPORTED_FORMATS))})")
        return

    print(f"  Found {len(documents)} document(s)\n")

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    # Check table type
    if not data_manager.is_document_table(table_name):
        print(f"  Error: '{table_name}' is not a document table")
        sys.exit(1)

    # Upload each document
    uploaded = 0
    for doc_path in documents:
        converted_path = None
        try:
            # Convert DOCX/MD to TXT if needed
            if needs_conversion(str(doc_path)):
                converted_path = prepare_for_pixeltable(str(doc_path.resolve()))
                final_path = converted_path
            else:
                final_path = str(doc_path.resolve())

            metadata = {
                "title": doc_path.stem,
                "category": category,
                "source": str(doc_path.parent.name),
                "uploaded_at": datetime.now().isoformat()
            }
            data_manager.insert_document(table_name, final_path, metadata)
            print(f"  + {doc_path.name}")
            uploaded += 1
        except Exception as e:
            print(f"  ! {doc_path.name}: {e}")
        finally:
            # Clean up converted file
            if converted_path:
                Path(converted_path).unlink(missing_ok=True)

    print(f"\nUploaded {uploaded}/{len(documents)} document(s)")


def cmd_list_chunks(args):
    """List chunks from a document table's view"""
    table_name = args.table
    limit = args.limit

    # Initialize
    data_manager = get_data_manager()
    data_manager.initialize()

    # Check table type
    if not data_manager.is_document_table(table_name):
        print(f"  Error: '{table_name}' is not a document table")
        sys.exit(1)

    # Get chunks view
    view_name = f"{table_name}_chunks"
    try:
        view = pxt.get_table(view_name)
        count = view.count()

        print(f"\nChunks view: {view_name}")
        print(f"Total chunks: {count}\n")

        if count == 0:
            print("No chunks yet. Upload documents to generate chunks.")
            return

        # Get sample chunks
        df = view.limit(limit).collect().to_pandas()

        # Truncate text for display
        if 'text' in df.columns:
            df['text'] = df['text'].apply(lambda x: (x[:80] + '...') if len(str(x)) > 80 else x)

        # Select display columns
        display_cols = ['title', 'text', 'category'] if 'title' in df.columns else df.columns.tolist()
        display_cols = [c for c in display_cols if c in df.columns]

        print(tabulate(df[display_cols], headers="keys", tablefmt="simple", showindex=False))

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="RAG Chatbot Framework - CLI Admin Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init
    subparsers.add_parser("init", help="Initialize tables from config")

    # load
    load_parser = subparsers.add_parser("load", help="Load data from file")
    load_parser.add_argument("table", help="Target table name")
    load_parser.add_argument("file", help="Path to CSV/JSON file")

    # list
    list_parser = subparsers.add_parser("list", help="List records in a table")
    list_parser.add_argument("table", help="Table name")
    list_parser.add_argument("-n", "--limit", type=int, default=20, help="Max rows to show (default: 20)")

    # show
    show_parser = subparsers.add_parser("show", help="Show table schema and info")
    show_parser.add_argument("table", help="Table name")

    # delete
    delete_parser = subparsers.add_parser("delete", help="Delete records matching condition")
    delete_parser.add_argument("table", help="Table name")
    delete_parser.add_argument("column", help="Column to filter on")
    delete_parser.add_argument("value", help="Value to match")

    # clear
    clear_parser = subparsers.add_parser("clear", help="Clear all data from a table")
    clear_parser.add_argument("table", help="Table name")
    clear_parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation")

    # drop
    drop_parser = subparsers.add_parser("drop", help="Drop a table")
    drop_parser.add_argument("table", help="Table name")
    drop_parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation")

    # rebuild-index
    rebuild_parser = subparsers.add_parser("rebuild-index", help="Rebuild embedding indexes")
    rebuild_parser.add_argument("table", help="Table name")

    # tables
    subparsers.add_parser("tables", help="List all tables")

    # ---- Document commands ----

    # upload-doc
    upload_doc_parser = subparsers.add_parser("upload-doc", help="Upload a single document")
    upload_doc_parser.add_argument("table", help="Target document table")
    upload_doc_parser.add_argument("file", help="Path to document file (PDF, DOCX, TXT)")
    upload_doc_parser.add_argument("-t", "--title", help="Document title (default: filename)")
    upload_doc_parser.add_argument("-c", "--category", help="Category (default: general)")
    upload_doc_parser.add_argument("-s", "--source", help="Source/origin")

    # upload-docs
    upload_docs_parser = subparsers.add_parser("upload-docs", help="Upload documents from directory")
    upload_docs_parser.add_argument("table", help="Target document table")
    upload_docs_parser.add_argument("directory", help="Directory containing documents")
    upload_docs_parser.add_argument("-c", "--category", help="Category for all documents (default: general)")

    # list-chunks
    list_chunks_parser = subparsers.add_parser("list-chunks", help="List chunks from document table")
    list_chunks_parser.add_argument("table", help="Document table name")
    list_chunks_parser.add_argument("-n", "--limit", type=int, default=20, help="Max chunks to show (default: 20)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Route to command handler
    commands = {
        "init": cmd_init,
        "load": cmd_load,
        "list": cmd_list,
        "show": cmd_show,
        "delete": cmd_delete,
        "clear": cmd_clear,
        "drop": cmd_drop,
        "rebuild-index": cmd_rebuild_index,
        "tables": cmd_tables,
        "upload-doc": cmd_upload_doc,
        "upload-docs": cmd_upload_docs,
        "list-chunks": cmd_list_chunks,
    }

    handler = commands.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
