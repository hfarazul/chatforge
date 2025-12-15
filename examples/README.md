# Examples

This directory contains sample data and scripts for demonstrating the RAG Chatbot Framework.

## Contents

| File | Description |
|------|-------------|
| `sample_products.csv` | Sample product catalog in CSV format |
| `sample_products.json` | Sample product catalog in JSON format |
| `load_sample_data.py` | Script to load sample products into the database |

## Usage

### Load Sample Products

```bash
# From the project root directory
python examples/load_sample_data.py
```

Or use the CLI:

```bash
python -m admin.cli load products examples/sample_products.csv
```

### Sample Data Schema

The sample products follow this schema:

```yaml
- sku: string        # Product SKU
- name: string       # Product name
- description: string # Product description (used for semantic search)
- price: float       # Product price
- category: string   # Product category
- image_url: string  # Product image URL (optional)
```

## Creating Your Own Data

1. Copy `sample_products.csv` as a template
2. Modify the data for your use case
3. Update `config/config.yaml` to match your schema
4. Load with: `python -m admin.cli load <table_name> <your_file.csv>`
