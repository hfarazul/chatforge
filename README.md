# ChatForge

An extensible Retrieval-Augmented Generation (RAG) chatbot framework with multi-LLM support, built with **Pixeltable** for vector search and **Chainlit** for the chat interface.

Build intelligent chatbots that can answer questions from your product catalogs, documents, FAQs, and more - all through natural conversation.

[![GitHub](https://img.shields.io/github/license/hfarazul/chatforge)](https://github.com/hfarazul/chatforge)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

---

## Features

| Feature | Description |
|---------|-------------|
| **Multi-LLM Support** | Switch between OpenAI GPT-4, Anthropic Claude, and Google Gemini via config |
| **RAG with Semantic Search** | Pixeltable-powered vector search across all your data |
| **Document Processing** | Upload PDFs, DOCX, Markdown, and text files with automatic chunking |
| **Structured Data** | Import products, FAQs, or any schema from CSV/JSON |
| **YAML Configuration** | Define tables, schemas, and settings without code |
| **CLI Admin Tools** | 13+ commands for data management |
| **Web Admin UI** | Streamlit dashboard for visual data management |
| **Streaming Responses** | Real-time token streaming for responsive chat |
| **Conversation Memory** | Maintains chat history across turns |
| **Multi-Table RAG** | Search across multiple data sources simultaneously |

---

## Prerequisites

- **Python 3.10+**
- **API Key** for at least one LLM provider:
  - OpenAI API key, or
  - Anthropic API key, or
  - Google AI API key

---

## Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/hfarazul/chatforge.git
cd chatforge

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env and add your API key(s)
```

**.env file:**
```bash
# Add at least one API key
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=...
```

### 3. Configure LLM Provider

Edit `config/config.yaml`:
```yaml
llm:
  provider: "openai"  # Options: openai | anthropic | gemini
```

### 4. Initialize Database

```bash
python -m admin.cli init
```

### 5. Load Sample Data (Optional)

```bash
python -m admin.cli load products examples/sample_products.csv
```

### 6. Start the Chatbot

```bash
chainlit run app.py
```

Open **http://localhost:8000** in your browser.

---

## Detailed Setup Guide

### Step 1: Understanding the Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 Chainlit Web Interface                      │
│                (User Chat @ localhost:8000)                 │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                       app.py                                │
│  1. User sends message                                      │
│  2. RAG searches all tables for relevant context            │
│  3. Context + message sent to LLM                           │
│  4. Response streamed back to user                          │
└────────────┬────────────────────────────────┬───────────────┘
             │                                │
┌────────────▼────────────┐    ┌──────────────▼──────────────┐
│   LLM Provider Layer    │    │       Pixeltable            │
│  (OpenAI/Anthropic/     │    │  - Vector embeddings        │
│      Gemini)            │    │  - Semantic search          │
└─────────────────────────┘    │  - Document chunking        │
                               └──────────────────────────────┘
```

### Step 2: Define Your Data Schema

Edit `config/config.yaml` to define your tables. The framework supports two table types:

#### Structured Tables (Products, FAQs, etc.)

```yaml
data:
  tables:
    - name: "products"
      type: "structured"
      schema:
        sku: string           # Unique identifier
        name: string          # Product name
        description: string   # Detailed description
        price: float          # Price
        category: string      # Category
      embedding_columns:
        - description         # Which columns to search semantically
```

#### Document Tables (PDFs, Policies, Manuals)

```yaml
    - name: "documents"
      type: "document"
      schema:
        doc: document         # The actual file
        title: string         # Document title
        category: string      # Category (policy, manual, etc.)
        source: string        # Origin/department
        uploaded_at: string   # Timestamp
      chunking:
        separators: "token_limit"
        limit: 200            # Tokens per chunk
        overlap: 0
      embedding_columns:
        - text                # Auto-created from document chunks
```

### Step 3: Supported Data Types

| Type | YAML Value | Description |
|------|------------|-------------|
| String | `string` | Text data |
| Integer | `int` | Whole numbers |
| Float | `float` | Decimal numbers |
| Boolean | `bool` | True/False |
| Document | `document` | File (PDF, DOCX, TXT, MD) |
| Image | `image` | Image file |
| JSON | `json` | JSON object |
| Array | `array` | List of values |

### Step 4: Initialize Tables

```bash
# Create all tables defined in config.yaml
python -m admin.cli init

# Verify tables were created
python -m admin.cli tables
```

---

## Adding Data

### Method 1: CLI (Recommended for Bulk Data)

#### Load from CSV

```bash
# Load products from CSV
python -m admin.cli load products data/products.csv

# Load FAQs from JSON
python -m admin.cli load faqs data/faqs.json
```

**CSV Format Example (`products.csv`):**
```csv
sku,name,description,price,category
SKU001,Laptop Pro,High-performance laptop with 16GB RAM,1299.99,Electronics
SKU002,Wireless Mouse,Ergonomic wireless mouse with long battery,49.99,Accessories
```

**JSON Format Example (`faqs.json`):**
```json
[
  {
    "question": "What is your return policy?",
    "answer": "We offer 30-day returns for all products in original condition.",
    "topic": "Returns"
  },
  {
    "question": "How do I track my order?",
    "answer": "You can track your order using the tracking link sent to your email.",
    "topic": "Shipping"
  }
]
```

#### Upload Documents

```bash
# Upload a single document
python -m admin.cli upload-doc documents ./policies/return_policy.pdf \
  --title "Return Policy" \
  --category "policy" \
  --source "Legal Department"

# Upload multiple documents from a directory
python -m admin.cli upload-docs documents ./manuals/ \
  --category "manual" \
  --source "Product Team"
```

**Supported Document Formats:**
- PDF (`.pdf`)
- Microsoft Word (`.docx`)
- Markdown (`.md`)
- Plain Text (`.txt`)

### Method 2: Web Admin UI

```bash
# Start the admin dashboard
streamlit run admin/web/app.py
```

Open **http://localhost:8501** and use the interface to:

1. **Data Browser** - View, search, and delete records
2. **Add Records** - Manually add individual records
3. **Import Data** - Upload CSV/JSON files
4. **Upload Documents** - Drag-and-drop document upload
5. **Settings** - View current configuration

### Method 3: Python API

```python
from src.data import get_data_manager

# Initialize
manager = get_data_manager()
manager.initialize()

# Insert structured data
products = [
    {"sku": "SKU001", "name": "Laptop", "description": "...", "price": 999.99, "category": "Electronics"},
    {"sku": "SKU002", "name": "Mouse", "description": "...", "price": 29.99, "category": "Accessories"},
]
manager.insert("products", products)

# Upload a document
manager.insert_document(
    table_name="documents",
    file_path="./policy.pdf",
    metadata={
        "title": "Company Policy",
        "category": "policy",
        "source": "HR"
    }
)

# Search
results = manager.search("products", "gaming laptop", "description", top_k=5)
```

---

## CLI Reference

```bash
python -m admin.cli <command> [options]
```

| Command | Description | Example |
|---------|-------------|---------|
| `init` | Initialize tables from config | `python -m admin.cli init` |
| `tables` | List all tables with row counts | `python -m admin.cli tables` |
| `show <table>` | Show table schema | `python -m admin.cli show products` |
| `list <table>` | List records | `python -m admin.cli list products -n 20` |
| `load <table> <file>` | Load CSV/JSON data | `python -m admin.cli load products data.csv` |
| `delete <table> <col> <val>` | Delete records | `python -m admin.cli delete products sku SKU001` |
| `clear <table>` | Clear all records | `python -m admin.cli clear products` |
| `drop <table>` | Drop entire table | `python -m admin.cli drop products` |
| `rebuild-index <table>` | Rebuild embeddings | `python -m admin.cli rebuild-index products` |
| `upload-doc <table> <file>` | Upload single document | `python -m admin.cli upload-doc documents policy.pdf` |
| `upload-docs <table> <dir>` | Upload directory | `python -m admin.cli upload-docs documents ./docs/` |
| `list-chunks <table>` | List document chunks | `python -m admin.cli list-chunks documents` |

For full documentation: `python -m admin.cli --help`

---

## Configuration Reference

### Full `config/config.yaml` Example

```yaml
# Application Settings
app:
  name: "My RAG Assistant"
  description: "AI assistant for product support"

# LLM Provider Configuration
llm:
  provider: "anthropic"  # openai | anthropic | gemini

  openai:
    model: "gpt-4"              # or gpt-3.5-turbo
    temperature: 0.7            # 0.0 = deterministic, 1.0 = creative
    max_tokens: 2048

  anthropic:
    model: "claude-sonnet-4-20250514"
    temperature: 0.7
    max_tokens: 2048

  gemini:
    model: "gemini-pro"
    temperature: 0.7
    max_tokens: 2048

# Data Configuration
data:
  pixeltable_dir: "./data/pixeltable"  # Database location

  tables:
    # Example: Product Catalog
    - name: "products"
      type: "structured"
      schema:
        sku: string
        name: string
        description: string
        price: float
        category: string
        image_url: string
      embedding_columns:
        - description

    # Example: FAQ Database
    - name: "faqs"
      type: "structured"
      schema:
        question: string
        answer: string
        topic: string
      embedding_columns:
        - answer

    # Example: Document Repository
    - name: "documents"
      type: "document"
      schema:
        doc: document
        title: string
        category: string
        source: string
        uploaded_at: string
      chunking:
        separators: "token_limit"
        limit: 200
        overlap: 0
      embedding_columns:
        - text

# RAG Settings
rag:
  top_k: 5                      # Number of results per search
  similarity_threshold: 0.7     # Minimum similarity score

  system_prompt: |
    You are a helpful assistant for our company.
    Use the following context to answer questions accurately.
    If you don't find relevant information, say so honestly.

    Context:
    {context}

# Embedding Model
embeddings:
  provider: "sentence-transformers"
  model: "all-MiniLM-L6-v2"     # Fast, good quality embeddings
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key | If using OpenAI |
| `ANTHROPIC_API_KEY` | Anthropic API key | If using Anthropic |
| `GOOGLE_API_KEY` | Google AI API key | If using Gemini |
| `LLM_PROVIDER` | Override config provider | No |
| `PIXELTABLE_DIR` | Override data directory | No |

---

## Customization

### Custom System Prompt

Edit `config/config.yaml`:

```yaml
rag:
  system_prompt: |
    You are TechBot, a helpful assistant for TechCorp.

    Guidelines:
    - Always be polite and professional
    - If you don't know something, say so
    - Suggest related products when appropriate
    - For pricing questions, always mention our price-match guarantee

    Use this context to answer:
    {context}
```

### Custom Welcome Message

Edit `chainlit.md`:

```markdown
# Welcome to TechBot!

I'm your AI assistant. I can help you with:

- **Product Information** - Ask about any product in our catalog
- **Policies** - Return policy, shipping info, warranties
- **FAQs** - Common questions answered instantly

Just type your question below to get started!
```

### Adding a New Table

1. Define in `config/config.yaml`:
```yaml
tables:
  - name: "support_tickets"
    type: "structured"
    schema:
      ticket_id: string
      issue: string
      resolution: string
      status: string
    embedding_columns:
      - issue
      - resolution
```

2. Reinitialize:
```bash
python -m admin.cli init
```

3. Load data:
```bash
python -m admin.cli load support_tickets ./tickets.csv
```

---

## Project Structure

```
chatforge/
├── app.py                      # Chainlit entry point
├── config/
│   ├── config.yaml             # Main configuration
│   └── config.yaml.template    # Template for new setups
├── src/
│   ├── config.py               # Configuration loader
│   ├── llm/
│   │   ├── base.py             # Abstract LLM interface
│   │   ├── openai_llm.py       # OpenAI provider
│   │   ├── anthropic_llm.py    # Anthropic provider
│   │   └── gemini_llm.py       # Google Gemini provider
│   └── data/
│       ├── manager.py          # Pixeltable data manager
│       ├── loaders.py          # CSV/JSON loaders
│       └── document_converter.py  # DOCX/MD converters
├── admin/
│   ├── cli.py                  # CLI admin tool
│   ├── scripts/
│   │   └── rebuild_indexes.py  # Index rebuild utility
│   └── web/
│       └── app.py              # Streamlit admin UI
├── examples/
│   ├── sample_products.csv     # Sample product data
│   ├── sample_products.json    # Sample JSON data
│   └── load_sample_data.py     # Demo data loader
├── tests/
│   ├── conftest.py             # Pytest fixtures
│   ├── unit/                   # Unit tests
│   └── integration/            # Integration tests
├── docs/
│   └── ADMIN_CLI.md            # CLI documentation
├── requirements.txt            # Production dependencies
├── requirements-dev.txt        # Development dependencies
├── .env.example                # Environment template
└── README.md                   # This file
```

---

## Development

### Install Dev Dependencies

```bash
pip install -r requirements-dev.txt
```

### Run Tests

```bash
pytest tests/ -v
```

### Code Quality

```bash
# Linting
ruff check src/

# Type checking
mypy src/

# Security scan
bandit -r src/
```

---

## Troubleshooting

### Common Issues

**1. "API key not found" error**
```bash
# Ensure .env file exists and has valid key
cat .env
# Should show: OPENAI_API_KEY=sk-... (or other provider)
```

**2. "Table not found" error**
```bash
# Initialize tables first
python -m admin.cli init
python -m admin.cli tables  # Verify tables exist
```

**3. Chatbot returns generic answers**
```bash
# Check if data is loaded
python -m admin.cli list products -n 5

# If empty, load data
python -m admin.cli load products examples/sample_products.csv
```

**4. Document upload fails**
```bash
# Check supported formats: PDF, DOCX, MD, TXT
# For DOCX, ensure python-docx is installed
pip install python-docx
```

**5. Slow responses**
- Reduce `top_k` in config (fewer search results)
- Use a faster model (e.g., `gpt-3.5-turbo` instead of `gpt-4`)
- Ensure Pixeltable indexes are built: `python -m admin.cli rebuild-index <table>`

### Reset Everything

```bash
# Clear all data and start fresh
rm -rf data/pixeltable
python -m admin.cli init
```

---

## Use Cases

| Use Case | Tables Needed | Example Query |
|----------|---------------|---------------|
| **E-commerce Support** | products, faqs | "Do you have gaming laptops under $1000?" |
| **HR Assistant** | documents (policies), faqs | "What's the vacation policy?" |
| **Technical Support** | documents (manuals), faqs | "How do I reset my router?" |
| **Knowledge Base** | documents, faqs | "Explain the onboarding process" |

---

## License

MIT

---

## Support

- **Issues**: [GitHub Issues](https://github.com/hfarazul/chatforge/issues)
- **Documentation**: See `docs/` directory
