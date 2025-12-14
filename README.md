# RAG Chatbot Framework

An extensible RAG (Retrieval-Augmented Generation) chatbot framework with multi-LLM support, built with Pixeltable and Chainlit.

## Features

- **Multi-LLM Support** - Switch between OpenAI, Anthropic (Claude), and Google Gemini via config
- **RAG with Pixeltable** - Semantic search + structured filters in one system
- **YAML Configuration** - Change settings without touching code
- **CLI Admin Tools** - 9 commands for data management
- **Web Admin UI** - Streamlit interface for CRUD operations
- **Conversation Memory** - Chat history maintained across turns

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and add your API keys
```

### 3. Initialize & Load Data

```bash
python -m admin.cli init
python scripts/load_sample_data.py
```

### 4. Start the Chatbot

```bash
chainlit run app.py
```

Open http://localhost:8000

## Admin Tools

### CLI

```bash
python -m admin.cli tables              # List all tables
python -m admin.cli list products       # View records
python -m admin.cli load products data.csv  # Import data
python -m admin.cli --help              # All commands
```

### Web UI

```bash
streamlit run admin/web/app.py
```

Open http://localhost:8501

## Configuration

Edit `config/config.yaml`:

```yaml
llm:
  provider: "openai"  # openai | anthropic | gemini

data:
  tables:
    - name: "products"
      schema:
        sku: string
        name: string
        description: string
        price: float
      embedding_columns:
        - description
```

## Project Structure

```
├── config/config.yaml      # Main configuration
├── app.py                  # Chainlit chatbot entry
├── admin/
│   ├── cli.py              # CLI admin tool
│   └── web/app.py          # Streamlit admin UI
├── src/
│   ├── config.py           # Config loader
│   ├── llm/                # LLM providers
│   ├── data/               # Pixeltable manager
│   └── rag/                # RAG engine
└── docs/                   # Documentation
```

## Switching LLM Providers

1. Edit `config/config.yaml`:
   ```yaml
   llm:
     provider: "anthropic"
   ```

2. Ensure API key is in `.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```

3. Restart the chatbot

## License

MIT
