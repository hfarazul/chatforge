"""
Rebuild embedding indexes on existing tables.

Run with: python scripts/rebuild_indexes.py
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import pixeltable as pxt
from pixeltable.functions.huggingface import sentence_transformer

from src.config import get_config
from src.data.manager import get_data_manager


def main():
    print("Rebuilding embedding indexes...\n")

    # Initialize
    config = get_config()
    data_manager = get_data_manager()
    data_manager.initialize()

    # Get embedding model from config
    embedding_model = config.get("embeddings.model", "all-MiniLM-L6-v2")
    embed_fn = sentence_transformer.using(model_id=f"sentence-transformers/{embedding_model}")

    print(f"Using embedding model: sentence-transformers/{embedding_model}\n")

    # Process each table from config
    tables_config = config.get("data.tables", [])

    for table_config in tables_config:
        table_name = table_config.get("name")
        embedding_columns = table_config.get("embedding_columns", [])

        if not embedding_columns:
            print(f"Table '{table_name}': No embedding columns configured, skipping")
            continue

        print(f"Table '{table_name}':")

        try:
            table = pxt.get_table(table_name)
        except Exception as e:
            print(f"  Error: Could not get table - {e}")
            continue

        for col_name in embedding_columns:
            print(f"  Adding embedding index on '{col_name}'...")

            try:
                # Check if index already exists by trying to drop it first
                try:
                    table.drop_embedding_index(column=col_name)
                    print(f"    Dropped existing index")
                except Exception:
                    pass  # Index didn't exist

                # Add the embedding index
                table.add_embedding_index(col_name, embedding=embed_fn)
                print(f"    Successfully created embedding index!")

            except Exception as e:
                print(f"    Error: {e}")

    print("\nDone! You can now run: chainlit run app.py")


if __name__ == "__main__":
    main()
