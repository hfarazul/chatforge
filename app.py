"""
RAG Chatbot Framework - Chainlit Entry Point

Run with: chainlit run app.py
"""

from typing import Dict, List

import chainlit as cl

from src.config import get_config
from src.data.manager import get_data_manager
from src.llm import get_llm_provider


# Initialize on startup
config = get_config()
llm = None
data_manager = None


@cl.on_chat_start
async def on_chat_start():
    """Initialize resources when a new chat session starts"""
    global llm, data_manager

    # Initialize LLM provider
    llm = get_llm_provider(config.raw)

    # Initialize data manager
    data_manager = get_data_manager()
    try:
        data_manager.initialize()
    except Exception as e:
        print(f"Warning: Could not initialize data manager: {e}")

    # Initialize conversation history in session
    cl.user_session.set("messages", [])

    # Send welcome message
    app_name = config.app_name
    await cl.Message(
        content=f"Welcome to {app_name}! How can I help you today?"
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    """Handle incoming user messages"""
    global llm, data_manager

    user_query = message.content

    # Get conversation history from session
    messages: List[Dict[str, str]] = cl.user_session.get("messages", [])

    # Build context from RAG search (if data is available)
    context = ""
    if data_manager:
        context = await build_context(user_query)

    # Build system prompt with context
    system_prompt = config.get("rag.system_prompt", "You are a helpful assistant.")
    if context:
        system_prompt = system_prompt.format(context=context)
    else:
        # Remove context placeholder if no context
        system_prompt = system_prompt.replace("\n\n    Context:\n    {context}", "")
        system_prompt = system_prompt.replace("{context}", "")

    # Build messages list for LLM
    llm_messages = [{"role": "system", "content": system_prompt}]
    llm_messages.extend(messages)
    llm_messages.append({"role": "user", "content": user_query})

    # Stream response
    response_message = cl.Message(content="")
    await response_message.send()

    full_response = ""
    async for token in llm.chat_stream(llm_messages):
        full_response += token
        await response_message.stream_token(token)

    await response_message.update()

    # Update conversation history
    messages.append({"role": "user", "content": user_query})
    messages.append({"role": "assistant", "content": full_response})

    # Keep last N turns to avoid context overflow
    max_turns = 10
    if len(messages) > max_turns * 2:
        messages = messages[-(max_turns * 2):]

    cl.user_session.set("messages", messages)


async def build_context(query: str) -> str:
    """
    Build context from RAG search across configured tables.

    For document tables, searches the chunks view and includes source attribution.
    For structured tables, searches directly and formats all columns.

    Args:
        query: User's search query

    Returns:
        Formatted context string
    """
    global data_manager

    if not data_manager:
        return ""

    context_parts = []
    top_k = config.get("rag.top_k", 5)

    # Search each table's embedding columns
    tables_config = config.get("data.tables", [])

    for table_config in tables_config:
        table_name = table_config.get("name")
        table_type = table_config.get("type", "structured")
        embedding_columns = table_config.get("embedding_columns", [])

        for col_name in embedding_columns:
            try:
                results = data_manager.search(
                    table_name=table_name,
                    query=query,
                    column=col_name,
                    top_k=top_k
                )

                if not results.empty:
                    if table_type == "document":
                        # Format document chunks with source attribution
                        context_parts.append(f"--- DOCUMENTS ---")
                        for _, row in results.iterrows():
                            title = row.get("title", "Unknown Document")
                            text = row.get("text", "")
                            category = row.get("category", "")
                            source_info = f"[Source: {title}"
                            if category:
                                source_info += f" | {category}"
                            source_info += "]"
                            context_parts.append(source_info)
                            context_parts.append(text)
                            context_parts.append("")  # Empty line between entries
                    else:
                        # Original formatting for structured tables
                        context_parts.append(f"--- {table_name.upper()} ---")
                        for _, row in results.iterrows():
                            # Include all columns except similarity score and internal fields
                            row_data = row.drop("similarity", errors="ignore").to_dict()
                            formatted = "\n".join(
                                f"{k}: {v}" for k, v in row_data.items()
                                if v and not str(k).startswith("_")
                            )
                            context_parts.append(formatted)
                            context_parts.append("")  # Empty line between entries

            except Exception as e:
                print(f"Warning: Search failed for {table_name}.{col_name}: {e}")
                continue

    return "\n".join(context_parts) if context_parts else ""


if __name__ == "__main__":
    # This allows running with `python app.py` for debugging
    # but normally you'd use `chainlit run app.py`
    print("Run this app with: chainlit run app.py")
