"""
RAG Chatbot Framework - Streamlit Admin UI

Run with: streamlit run admin/web/app.py
"""

import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pandas as pd
import streamlit as st
import pixeltable as pxt

from src.config import get_config
from src.data.manager import get_data_manager
from src.data.loaders import load_file
from src.data.document_converter import prepare_for_pixeltable, needs_conversion


# Page config
st.set_page_config(
    page_title="RAG Admin",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize
@st.cache_resource
def init_resources():
    """Initialize config and data manager (cached)"""
    config = get_config()
    data_manager = get_data_manager()
    data_manager.initialize()
    return config, data_manager


config, data_manager = init_resources()


def get_table_names():
    """Get list of table names"""
    return data_manager.list_tables()


def main():
    """Main app"""
    st.title("🔧 RAG Chatbot Admin")

    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Go to",
        ["📊 Data Browser", "➕ Add Records", "📤 Import Data", "📄 Upload Documents", "⚙️ Settings"],
        label_visibility="collapsed"
    )

    if page == "📊 Data Browser":
        page_data_browser()
    elif page == "➕ Add Records":
        page_add_records()
    elif page == "📤 Import Data":
        page_import_data()
    elif page == "📄 Upload Documents":
        page_upload_documents()
    elif page == "⚙️ Settings":
        page_settings()


def page_data_browser():
    """Data browser page - view, search, delete records"""
    st.header("📊 Data Browser")

    tables = get_table_names()

    if not tables:
        st.warning("No tables found. Run `python -m admin.cli init` to create tables.")
        return

    # Table selector
    col1, col2 = st.columns([2, 1])
    with col1:
        selected_table = st.selectbox("Select Table", tables)
    with col2:
        limit = st.number_input("Rows to display", min_value=5, max_value=500, value=50)

    if selected_table:
        # Get table info
        try:
            table = pxt.get_table(selected_table)
            total_rows = table.count()

            st.info(f"**{selected_table}** - {total_rows} total rows")

            # Get data
            df = data_manager.query(selected_table, limit=limit)

            if df.empty:
                st.warning("Table is empty")
            else:
                # Display data with selection
                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True
                )

                # Delete section
                st.subheader("Delete Records")
                col1, col2, col3 = st.columns([1, 1, 1])

                columns = list(df.columns)
                with col1:
                    del_column = st.selectbox("Column", columns, key="del_col")
                with col2:
                    del_value = st.text_input("Value to match", key="del_val")
                with col3:
                    st.write("")  # Spacer
                    st.write("")  # Spacer
                    if st.button("🗑️ Delete Matching", type="secondary"):
                        if del_value:
                            try:
                                count = data_manager.delete(selected_table, {del_column: del_value})
                                st.success(f"Deleted {count} record(s)")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {e}")
                        else:
                            st.warning("Enter a value to match")

                # Clear table button
                st.divider()
                if st.button("⚠️ Clear All Data", type="secondary"):
                    st.session_state.confirm_clear = selected_table

                if st.session_state.get("confirm_clear") == selected_table:
                    st.warning(f"Are you sure you want to delete ALL data from '{selected_table}'?")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("Yes, Clear All", type="primary"):
                            try:
                                table.delete()
                                st.success("Table cleared!")
                                st.session_state.confirm_clear = None
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error: {e}")
                    with col2:
                        if st.button("Cancel"):
                            st.session_state.confirm_clear = None
                            st.rerun()

        except Exception as e:
            st.error(f"Error loading table: {e}")


def page_add_records():
    """Add records page - manual data entry"""
    st.header("➕ Add Records")

    tables = get_table_names()

    if not tables:
        st.warning("No tables found.")
        return

    selected_table = st.selectbox("Select Table", tables, key="add_table")

    if selected_table:
        # Get table schema from config
        table_config = config.get_table_config(selected_table)

        if not table_config:
            st.warning(f"Table '{selected_table}' not found in config")
            return

        schema = table_config.get("schema", {})

        st.subheader(f"Add to '{selected_table}'")

        # Create form fields for each column
        with st.form("add_record_form"):
            record = {}

            for col_name, col_type in schema.items():
                if col_type in ["string", "str"]:
                    if col_name in ["description", "answer", "content"]:
                        record[col_name] = st.text_area(col_name, key=f"add_{col_name}")
                    else:
                        record[col_name] = st.text_input(col_name, key=f"add_{col_name}")
                elif col_type in ["int", "integer"]:
                    record[col_name] = st.number_input(col_name, step=1, key=f"add_{col_name}")
                elif col_type in ["float", "double"]:
                    record[col_name] = st.number_input(col_name, step=0.01, format="%.2f", key=f"add_{col_name}")
                elif col_type in ["bool", "boolean"]:
                    record[col_name] = st.checkbox(col_name, key=f"add_{col_name}")
                else:
                    record[col_name] = st.text_input(f"{col_name} ({col_type})", key=f"add_{col_name}")

            submitted = st.form_submit_button("Add Record", type="primary")

            if submitted:
                # Filter out empty strings
                record = {k: v for k, v in record.items() if v != "" and v is not None}

                if record:
                    try:
                        data_manager.insert(selected_table, [record])
                        st.success("Record added successfully!")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Error: {e}")
                else:
                    st.warning("Please fill in at least one field")


def page_import_data():
    """Import data page - bulk upload from files"""
    st.header("📤 Import Data")

    tables = get_table_names()

    if not tables:
        st.warning("No tables found.")
        return

    selected_table = st.selectbox("Select Target Table", tables, key="import_table")

    st.subheader("Upload File")
    st.info("Supported formats: CSV, JSON, JSONL")

    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["csv", "json", "jsonl"],
        key="file_upload"
    )

    if uploaded_file:
        # Preview file
        st.subheader("Preview")

        try:
            # Save temp file
            temp_path = f"/tmp/{uploaded_file.name}"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            # Load and preview
            data = load_file(temp_path)
            df_preview = pd.DataFrame(data[:10])

            st.write(f"**{len(data)} records** found in file")
            st.dataframe(df_preview, use_container_width=True, hide_index=True)

            # Import button
            col1, col2 = st.columns([1, 3])
            with col1:
                if st.button("📥 Import All", type="primary"):
                    try:
                        with st.spinner(f"Importing {len(data)} records..."):
                            count = data_manager.insert(selected_table, data)
                        st.success(f"Successfully imported {count} records!")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Import failed: {e}")

        except Exception as e:
            st.error(f"Error reading file: {e}")

    # Show expected schema
    st.divider()
    st.subheader("Expected Schema")

    table_config = config.get_table_config(selected_table)
    if table_config:
        schema = table_config.get("schema", {})
        schema_df = pd.DataFrame([
            {"Column": k, "Type": v} for k, v in schema.items()
        ])
        st.table(schema_df)

    # Example templates
    st.subheader("Example File Formats")

    with st.expander("CSV Example"):
        st.code("""sku,name,description,price,category,image_url
PROD-001,Widget,A useful widget,29.99,tools,
PROD-002,Gadget,A cool gadget,49.99,electronics,""", language="csv")

    with st.expander("JSON Example"):
        st.code("""[
  {"sku": "PROD-001", "name": "Widget", "description": "A useful widget", "price": 29.99, "category": "tools"},
  {"sku": "PROD-002", "name": "Gadget", "description": "A cool gadget", "price": 49.99, "category": "electronics"}
]""", language="json")


def page_upload_documents():
    """Upload and manage documents for RAG"""
    from datetime import datetime
    import tempfile

    st.header("📄 Upload Documents")

    # Get document tables only
    all_tables = get_table_names()
    doc_tables = [t for t in all_tables if data_manager.is_document_table(t)]

    if not doc_tables:
        st.warning(
            "No document tables configured. Add a table with `type: document` in config.yaml"
        )
        st.info("""
**Example config:**
```yaml
- name: "documents"
  type: "document"
  schema:
    doc: document
    title: string
    category: string
  chunking:
    separators: "sentence,token_limit"
    limit: 500
  embedding_columns:
    - text
```
        """)
        return

    selected_table = st.selectbox("Select Document Table", doc_tables)

    if selected_table:
        # Show metrics
        try:
            table = pxt.get_table(selected_table)
            doc_count = table.count()

            view_name = f"{selected_table}_chunks"
            try:
                view = pxt.get_table(view_name)
                chunk_count = view.count()
            except Exception:
                chunk_count = 0

            col1, col2 = st.columns(2)
            col1.metric("📄 Documents", doc_count)
            col2.metric("🧩 Chunks", chunk_count)

        except Exception as e:
            st.error(f"Error loading table: {e}")
            return

        st.divider()

        # Upload section
        st.subheader("Upload Documents")
        st.info("Supported formats: PDF, DOCX, TXT, MD. DOCX and MD files are auto-converted.")

        uploaded_files = st.file_uploader(
            "Choose documents",
            type=["pdf", "docx", "txt", "md"],
            accept_multiple_files=True,
            key="doc_upload"
        )

        col1, col2 = st.columns(2)
        with col1:
            category = st.selectbox(
                "Category (for all files)",
                ["general", "policy", "manual", "regulation", "technical", "other"],
                key="doc_category"
            )
        with col2:
            source = st.text_input(
                "Source (optional)",
                key="doc_source",
                placeholder="e.g., HR Department, Legal Team"
            )

        if uploaded_files:
            # Show selected files
            total_size_kb = sum(f.size for f in uploaded_files) / 1024
            st.info(f"Selected **{len(uploaded_files)}** file(s) ({total_size_kb:.1f} KB total)")

            with st.expander("View selected files", expanded=len(uploaded_files) <= 5):
                for f in uploaded_files:
                    st.write(f"- {f.name} ({f.size/1024:.1f} KB)")

            if st.button("📤 Upload All Documents", type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                success_count = 0
                failed_files = []

                for i, uploaded_file in enumerate(uploaded_files):
                    status_text.text(f"Uploading {uploaded_file.name}...")

                    # Save to temp location
                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=Path(uploaded_file.name).suffix
                    ) as tmp:
                        tmp.write(uploaded_file.getbuffer())
                        tmp_path = tmp.name

                    converted_path = None
                    try:
                        # Convert DOCX/MD to TXT if needed
                        if needs_conversion(tmp_path):
                            status_text.text(f"Converting {uploaded_file.name}...")
                            converted_path = prepare_for_pixeltable(tmp_path)
                            final_path = converted_path
                        else:
                            final_path = tmp_path

                        metadata = {
                            "title": Path(uploaded_file.name).stem,
                            "category": category,
                            "source": source or "",
                            "uploaded_at": datetime.now().isoformat()
                        }

                        data_manager.insert_document(selected_table, final_path, metadata)
                        success_count += 1

                    except Exception as e:
                        failed_files.append((uploaded_file.name, str(e)))
                    finally:
                        # Clean up temp files
                        Path(tmp_path).unlink(missing_ok=True)
                        if converted_path:
                            Path(converted_path).unlink(missing_ok=True)

                    progress_bar.progress((i + 1) / len(uploaded_files))

                status_text.empty()
                progress_bar.empty()

                if success_count > 0:
                    st.success(f"Successfully uploaded {success_count} document(s)!")
                    st.balloons()

                if failed_files:
                    st.error(f"Failed to upload {len(failed_files)} file(s):")
                    for name, error in failed_files:
                        st.write(f"- {name}: {error}")

                if success_count > 0:
                    st.rerun()

        # Show existing documents
        st.divider()
        st.subheader("Existing Documents")

        tab1, tab2 = st.tabs(["📄 Documents", "🧩 Chunks"])

        with tab1:
            try:
                df = data_manager.query(selected_table, limit=50)
                if not df.empty:
                    # Hide the doc column (file path) from display
                    display_cols = [c for c in df.columns if c != 'doc']
                    st.dataframe(df[display_cols], use_container_width=True, hide_index=True)
                else:
                    st.info("No documents uploaded yet")
            except Exception as e:
                st.error(f"Error loading documents: {e}")

        with tab2:
            try:
                view_name = f"{selected_table}_chunks"
                view = pxt.get_table(view_name)
                chunks_df = view.limit(50).collect().to_pandas()

                if not chunks_df.empty:
                    # Truncate text for display
                    if 'text' in chunks_df.columns:
                        chunks_df['text_preview'] = chunks_df['text'].apply(
                            lambda x: (str(x)[:150] + '...') if len(str(x)) > 150 else str(x)
                        )
                        display_cols = ['title', 'text_preview', 'category']
                        display_cols = [c for c in display_cols if c in chunks_df.columns]
                        st.dataframe(chunks_df[display_cols], use_container_width=True, hide_index=True)
                    else:
                        st.dataframe(chunks_df, use_container_width=True, hide_index=True)
                else:
                    st.info("No chunks yet. Upload documents to generate chunks.")
            except Exception as e:
                st.error(f"Error loading chunks: {e}")


def page_settings():
    """Settings page - view config and system info"""
    st.header("⚙️ Settings")

    # Current config
    st.subheader("Current Configuration")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**App Settings**")
        st.json({
            "name": config.get("app.name"),
            "description": config.get("app.description")
        })

        st.write("**LLM Settings**")
        provider = config.get("llm.provider")
        provider_config = config.get(f"llm.{provider}", {})
        st.json({
            "provider": provider,
            "model": provider_config.get("model"),
            "temperature": provider_config.get("temperature")
        })

    with col2:
        st.write("**RAG Settings**")
        st.json({
            "top_k": config.get("rag.top_k"),
            "embedding_model": config.get("embeddings.model")
        })

        st.write("**Data Directory**")
        st.code(config.get("data.pixeltable_dir", "~/.pixeltable"))

    # Tables info
    st.divider()
    st.subheader("Tables Overview")

    tables = get_table_names()

    if tables:
        table_info = []
        for table_name in tables:
            try:
                table = pxt.get_table(table_name)
                count = table.count()
                table_info.append({
                    "Table": table_name,
                    "Rows": count,
                    "Status": "✅ OK"
                })
            except Exception as e:
                table_info.append({
                    "Table": table_name,
                    "Rows": "?",
                    "Status": f"❌ Error: {e}"
                })

        st.table(pd.DataFrame(table_info))
    else:
        st.warning("No tables found")

    # Rebuild indexes
    st.divider()
    st.subheader("Maintenance")

    selected_table = st.selectbox("Select table to rebuild index", tables, key="rebuild_table")

    if st.button("🔄 Rebuild Embedding Index"):
        with st.spinner(f"Rebuilding index for '{selected_table}'..."):
            try:
                from pixeltable.functions.huggingface import sentence_transformer

                embedding_model = config.get("embeddings.model", "all-MiniLM-L6-v2")
                embed_fn = sentence_transformer.using(model_id=f"sentence-transformers/{embedding_model}")

                table_config = config.get_table_config(selected_table)
                embedding_columns = table_config.get("embedding_columns", []) if table_config else []

                table = pxt.get_table(selected_table)

                for col_name in embedding_columns:
                    try:
                        table.drop_embedding_index(column=col_name)
                    except:
                        pass
                    table.add_embedding_index(col_name, embedding=embed_fn)

                st.success(f"Index rebuilt for '{selected_table}'!")
            except Exception as e:
                st.error(f"Error: {e}")


if __name__ == "__main__":
    main()
