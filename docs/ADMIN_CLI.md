# Admin CLI Documentation

The RAG Chatbot Framework includes a powerful command-line interface (CLI) for managing your data without writing code.

## Quick Start

```bash
# Run any command
python -m admin.cli <command> [arguments]

# Get help
python -m admin.cli --help
python -m admin.cli <command> --help
```

---

## Commands Reference

### `tables` - List All Tables

**Use Case:** Get an overview of all your data tables and their row counts.

```bash
python -m admin.cli tables
```

**Output:**
```
Tables (2):
  products: 12 rows
  faqs: 12 rows
```

**When to use:**
- Quick health check of your data
- Verify data was loaded correctly
- See which tables exist in your system

---

### `list` - View Table Records

**Use Case:** Browse and inspect data in a table.

```bash
# List first 20 records (default)
python -m admin.cli list <table>

# Limit number of records
python -m admin.cli list <table> -n <limit>
```

**Examples:**
```bash
python -m admin.cli list products
python -m admin.cli list faqs -n 5
python -m admin.cli list products -n 100
```

**When to use:**
- Inspect data content before going live
- Debug issues with chatbot responses
- Verify imported data looks correct
- Quick data exploration

---

### `show` - Table Schema & Info

**Use Case:** View table structure, column types, and embedding indexes.

```bash
python -m admin.cli show <table>
```

**Example:**
```bash
python -m admin.cli show products
```

**Output:**
```
Table: products
----------------------------------------
 Column Name    Type
         sku  String
        name  String
 description  String
       price   Float
    category  String

 Index Name       Column  Metric  Embedding
       idx6  description  cosine  sentence_transformer...

Total rows: 12
```

**When to use:**
- Understand table structure before loading data
- Verify embedding indexes are configured
- Debug schema mismatches
- Documentation purposes

---

### `init` - Initialize Tables

**Use Case:** Create all tables defined in `config/config.yaml`.

```bash
python -m admin.cli init
```

**When to use:**
- First-time setup on a new machine
- After modifying table schemas in config
- Setting up a fresh environment
- CI/CD deployment scripts

**Note:** This is safe to run multiple times - existing tables won't be recreated.

---

### `load` - Import Data from File

**Use Case:** Bulk load data from CSV or JSON files.

```bash
python -m admin.cli load <table> <file_path>
```

**Supported formats:**
- `.csv` - Comma-separated values
- `.json` - JSON array or object with data array
- `.jsonl` - JSON Lines (one JSON object per line)

**Examples:**
```bash
# Load from CSV
python -m admin.cli load products ./data/products.csv

# Load from JSON
python -m admin.cli load faqs ./data/faqs.json

# Load from remote team's export
python -m admin.cli load products ~/Downloads/new_inventory.csv
```

**CSV Format:**
```csv
sku,name,description,price,category,image_url
PROD-001,Widget,A useful widget,29.99,tools,
PROD-002,Gadget,A cool gadget,49.99,electronics,
```

**JSON Format:**
```json
[
  {"sku": "PROD-001", "name": "Widget", "description": "A useful widget", "price": 29.99, "category": "tools"},
  {"sku": "PROD-002", "name": "Gadget", "description": "A cool gadget", "price": 49.99, "category": "electronics"}
]
```

**When to use:**
- Initial data population
- Bulk updates from external systems
- Importing product catalogs
- Loading FAQ documents
- Migration from other systems

---

### `delete` - Remove Specific Records

**Use Case:** Delete records matching a specific condition.

```bash
python -m admin.cli delete <table> <column> <value>
```

**Examples:**
```bash
# Delete a specific product by SKU
python -m admin.cli delete products sku SKU-001

# Delete all FAQs about shipping
python -m admin.cli delete faqs topic shipping

# Delete by category
python -m admin.cli delete products category discontinued
```

**When to use:**
- Remove outdated products
- Delete incorrect entries
- Clean up test data
- Remove specific FAQ entries

---

### `clear` - Empty a Table

**Use Case:** Remove ALL data from a table while keeping the table structure.

```bash
# With confirmation prompt
python -m admin.cli clear <table>

# Skip confirmation (for scripts)
python -m admin.cli clear <table> -y
```

**Examples:**
```bash
python -m admin.cli clear products
python -m admin.cli clear faqs -y
```

**When to use:**
- Reset table for fresh data load
- Clear test data before production
- Start over with new data format
- Automated cleanup scripts

**Warning:** This deletes ALL data in the table. Use with caution!

---

### `drop` - Delete Entire Table

**Use Case:** Completely remove a table and all its data.

```bash
# With confirmation prompt
python -m admin.cli drop <table>

# Skip confirmation
python -m admin.cli drop <table> -y
```

**Examples:**
```bash
python -m admin.cli drop old_products
python -m admin.cli drop test_table -y
```

**When to use:**
- Remove tables no longer needed
- Clean up after schema changes
- Reset everything and start fresh
- Remove test tables

**Warning:** This cannot be undone! The table and all data will be permanently deleted.

---

### `rebuild-index` - Rebuild Embedding Indexes

**Use Case:** Regenerate vector embeddings for similarity search.

```bash
python -m admin.cli rebuild-index <table>
```

**Examples:**
```bash
python -m admin.cli rebuild-index products
python -m admin.cli rebuild-index faqs
```

**When to use:**
- After changing embedding model in config
- If search results seem incorrect
- After bulk data updates
- Troubleshooting RAG retrieval issues
- After upgrading sentence-transformers

**Note:** This may take time for large tables as it recomputes all embeddings.

---

## Common Workflows

### Initial Setup

```bash
# 1. Initialize tables from config
python -m admin.cli init

# 2. Load your product data
python -m admin.cli load products ./data/products.csv

# 3. Load FAQ data
python -m admin.cli load faqs ./data/faqs.json

# 4. Build embedding indexes
python -m admin.cli rebuild-index products
python -m admin.cli rebuild-index faqs

# 5. Verify
python -m admin.cli tables
```

### Daily Data Update

```bash
# Load new products from daily export
python -m admin.cli load products ./exports/daily_products.csv

# Verify import
python -m admin.cli list products -n 10
```

### Troubleshooting Poor Search Results

```bash
# Check table has data
python -m admin.cli list products -n 5

# Verify embedding index exists
python -m admin.cli show products

# Rebuild index if needed
python -m admin.cli rebuild-index products
```

### Complete Reset

```bash
# Clear all data (keeps table structure)
python -m admin.cli clear products -y
python -m admin.cli clear faqs -y

# Or drop and recreate
python -m admin.cli drop products -y
python -m admin.cli drop faqs -y
python -m admin.cli init
```

---

## File Format Examples

### Products CSV (`products.csv`)

```csv
sku,name,description,price,category,image_url
ELEC-001,Wireless Headphones,Premium over-ear wireless headphones with noise cancellation,149.99,electronics,https://example.com/img/headphones.jpg
ELEC-002,USB-C Charger,65W fast charger for laptops and phones,39.99,electronics,
HOME-001,Desk Lamp,LED desk lamp with adjustable brightness,59.99,home,
```

### FAQs JSON (`faqs.json`)

```json
[
  {
    "question": "What is your return policy?",
    "answer": "We offer 30-day returns for unused items in original packaging.",
    "topic": "returns"
  },
  {
    "question": "How long does shipping take?",
    "answer": "Standard shipping takes 5-7 business days. Express is 2-3 days.",
    "topic": "shipping"
  }
]
```

### Products JSON Lines (`products.jsonl`)

```jsonl
{"sku": "ELEC-001", "name": "Wireless Headphones", "description": "Premium headphones", "price": 149.99, "category": "electronics", "image_url": ""}
{"sku": "ELEC-002", "name": "USB-C Charger", "description": "Fast charger", "price": 39.99, "category": "electronics", "image_url": ""}
```

---

## Tips

1. **Always verify after import:** Run `list` after `load` to confirm data looks correct.

2. **Use `-n` for large tables:** Avoid dumping thousands of rows with `list products -n 20`.

3. **Backup before destructive operations:** Export data before `clear` or `drop`.

4. **Rebuild indexes after bulk changes:** If you load lots of new data, rebuild indexes for better search.

5. **Use `-y` in scripts:** Skip confirmation prompts with `-y` flag for automation.
