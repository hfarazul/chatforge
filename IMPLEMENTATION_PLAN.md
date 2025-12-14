# RAG Chatbot Framework - Implementation Plan

## Overview

An extensible RAG chatbot framework with:
- **Chainlit** frontend for chat UI
- **Pixeltable** backend for data/embeddings/RAG
- **Multi-LLM support** (OpenAI, Anthropic, Gemini)
- **YAML configuration** for easy customization
- **CLI + Admin Web UI** for data management

---

## Phased Implementation

### Phase 1: Foundation + Basic Chat
**Test:** Chat works with hardcoded data

| File | Purpose |
|------|---------|
| `requirements.txt` | Dependencies |
| `.env.example` | Environment template |
| `config/config.yaml` | Basic configuration |
| `src/config.py` | Config loader |
| `src/llm/base.py` | LLM interface |
| `src/llm/openai_llm.py` | OpenAI provider |
| `src/data/manager.py` | Basic Pixeltable setup |
| `app.py` | Chainlit entry point |

### Phase 2: Multi-LLM Support
**Test:** Switch providers via config, all respond correctly

| File | Purpose |
|------|---------|
| `src/llm/anthropic_llm.py` | Anthropic provider |
| `src/llm/gemini_llm.py` | Google Gemini provider |
| `src/llm/__init__.py` | Provider factory |

### Phase 3: RAG Engine
**Test:** Semantic search returns relevant results

| File | Purpose |
|------|---------|
| `src/data/schemas.py` | Data type definitions |
| `src/rag/engine.py` | RAG query engine |
| `src/chat/handlers.py` | Enhanced Chainlit handlers |

### Phase 4: CLI Admin
**Test:** Load data via CLI, verify results in chat

| File | Purpose |
|------|---------|
| `admin/cli.py` | CLI commands |
| `src/data/loaders.py` | CSV, JSON, PDF loaders |

**Commands:**
```bash
python -m admin.cli init                    # Initialize tables
python -m admin.cli load <table> <file>     # Load data
python -m admin.cli list <table>            # List records
python -m admin.cli delete <table> <id>     # Delete record
python -m admin.cli rebuild-index <table>   # Rebuild embeddings
```

### Phase 5: Web Admin UI
**Test:** Full CRUD operations via Streamlit

| File | Purpose |
|------|---------|
| `admin/web/app.py` | Streamlit admin UI |

**Features:**
- Data browser (view/search tables)
- Data editor (add/edit/delete records)
- File uploader (bulk import)
- Config viewer

---

## Final Project Structure

```
RAG_Chatbot_Framework/
├── config/
│   └── config.yaml              # Main configuration
├── src/
│   ├── __init__.py
│   ├── config.py                # Config loader
│   ├── llm/
│   │   ├── __init__.py          # Provider factory
│   │   ├── base.py              # Abstract LLM interface
│   │   ├── openai_llm.py        # OpenAI provider
│   │   ├── anthropic_llm.py     # Anthropic provider
│   │   └── gemini_llm.py        # Google Gemini provider
│   ├── data/
│   │   ├── __init__.py
│   │   ├── manager.py           # Pixeltable data manager
│   │   ├── schemas.py           # Data type definitions
│   │   └── loaders.py           # File loaders
│   ├── rag/
│   │   ├── __init__.py
│   │   └── engine.py            # RAG query engine
│   └── chat/
│       ├── __init__.py
│       └── handlers.py          # Chainlit handlers
├── admin/
│   ├── __init__.py
│   ├── cli.py                   # CLI admin tools
│   └── web/
│       ├── __init__.py
│       └── app.py               # Streamlit admin UI
├── app.py                       # Chainlit entry point
├── requirements.txt
├── .env.example
└── IMPLEMENTATION_PLAN.md       # This file
```

---

## Configuration Example (config/config.yaml)

```yaml
app:
  name: "My RAG Assistant"
  description: "An extensible RAG chatbot"

llm:
  provider: "openai"  # openai | anthropic | gemini
  openai:
    model: "gpt-4"
    temperature: 0.7
  anthropic:
    model: "claude-sonnet-4-20250514"
    temperature: 0.7
  gemini:
    model: "gemini-pro"
    temperature: 0.7

data:
  pixeltable_dir: "./data/pixeltable"
  tables:
    - name: "products"
      type: "structured"
      schema:
        sku: string
        name: string
        description: string
        price: float
        category: string
      embedding_columns: ["description"]

    - name: "faqs"
      type: "documents"
      schema:
        question: string
        answer: string
        topic: string
      embedding_columns: ["answer"]

rag:
  top_k: 5
  system_prompt: |
    You are a helpful assistant. Use the following context to answer questions.
    If you don't know the answer, say so.

    Context:
    {context}

embeddings:
  provider: "sentence-transformers"
  model: "all-MiniLM-L6-v2"
```

---

## Commands Reference

```bash
# Start chat UI
chainlit run app.py

# Start admin UI
streamlit run admin/web/app.py

# CLI commands
python -m admin.cli init
python -m admin.cli load products ./data/products.csv
python -m admin.cli load faqs ./data/faqs.json
python -m admin.cli list products
python -m admin.cli delete products SKU001
```

---

## Dependencies (requirements.txt)

```
pixeltable>=0.5.0
chainlit>=1.0.0
openai>=1.0.0
anthropic>=0.18.0
google-generativeai>=0.4.0
streamlit>=1.30.0
pyyaml>=6.0
python-dotenv>=1.0.0
pandas>=2.0.0
sentence-transformers>=2.2.0
```

---

## Key Design Principles

1. **Config-driven** - Change behavior via YAML, not code
2. **Provider abstraction** - All LLMs implement same interface
3. **Incremental** - Pixeltable handles embedding updates automatically
4. **Testable phases** - Each phase is independently verifiable
5. **Separation of concerns** - Chat, data, admin are decoupled
6. **Chat API (not completions)** - Maintain conversation history with messages list

---

## LLM Interface Design

All providers use **chat completions** with message history:

```python
from abc import ABC, abstractmethod
from typing import List, Dict, AsyncIterator

class BaseLLM(ABC):
    """Chat-based LLM interface with conversation history"""

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],  # [{"role": "user/assistant/system", "content": "..."}]
        **kwargs
    ) -> str:
        """Send conversation history, get response"""
        pass

    @abstractmethod
    async def chat_stream(
        self,
        messages: List[Dict[str, str]],
        **kwargs
    ) -> AsyncIterator[str]:
        """Stream response token by token"""
        pass
```

**Message format (standard across all providers):**
```python
messages = [
    {"role": "system", "content": "You are a helpful assistant..."},
    {"role": "user", "content": "What products do you have?"},
    {"role": "assistant", "content": "We have several products..."},
    {"role": "user", "content": "Tell me more about the first one"}
]
```
