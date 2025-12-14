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

Usage:
    python -m admin.cli <command> [args]

Examples:
    python -m admin.cli init
    python -m admin.cli load products ./data/products.csv
    python -m admin.cli list products
    python -m admin.cli delete products sku SKU001
    python -m admin.cli rebuild-index products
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
    }

    handler = commands.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
