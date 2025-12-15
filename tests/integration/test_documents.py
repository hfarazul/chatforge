#!/usr/bin/env python3
"""
Test script for document table functionality.

Usage: python scripts/test_documents.py
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import tempfile
from datetime import datetime

from src.config import get_config
from src.data.manager import get_data_manager


def create_sample_documents():
    """Create sample test documents"""
    docs = []

    # Sample policy document
    policy_content = """
Employee Leave Policy

1. Annual Leave
All employees are entitled to 20 days of paid annual leave per year.
Leave must be approved by your manager at least 2 weeks in advance.

2. Sick Leave
Employees may take up to 10 days of sick leave per year.
A medical certificate is required for absences longer than 2 consecutive days.

3. Parental Leave
New parents are entitled to 12 weeks of paid parental leave.
This can be taken within the first year of the child's birth or adoption.

4. Public Holidays
The company observes all national public holidays.
If you are required to work on a public holiday, you will receive compensatory time off.
"""

    # Sample manual document
    manual_content = """
System User Manual

Getting Started
Welcome to our system. This guide will help you navigate the main features.

Login Process
1. Go to the login page at https://app.example.com
2. Enter your email address
3. Enter your password
4. Click "Sign In"

Dashboard Overview
The dashboard shows your recent activity, pending tasks, and notifications.
You can customize the widgets by clicking the gear icon in the top right.

Creating Reports
1. Navigate to Reports > New Report
2. Select the report type
3. Choose the date range
4. Click Generate
5. Download as PDF or Excel

Getting Help
Contact support@example.com for technical assistance.
"""

    # Create temp files
    for name, content, category in [
        ("leave-policy.txt", policy_content, "policy"),
        ("user-manual.txt", manual_content, "manual"),
    ]:
        temp_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.txt',
            delete=False,
            prefix=name.replace('.txt', '_')
        )
        temp_file.write(content)
        temp_file.close()
        docs.append({
            "path": temp_file.name,
            "title": name.replace('.txt', '').replace('-', ' ').title(),
            "category": category
        })

    return docs


def main():
    print("=" * 60)
    print("Document Table Test")
    print("=" * 60)

    # Initialize
    print("\n1. Initializing data manager...")
    config = get_config()
    data_manager = get_data_manager()
    data_manager.initialize()
    print("   ✓ Data manager initialized")

    # Check if documents table exists
    print("\n2. Checking document table...")
    if not data_manager.is_document_table("documents"):
        print("   ✗ 'documents' is not configured as a document table")
        print("   Run 'python -m admin.cli init' first")
        sys.exit(1)
    print("   ✓ Document table configured")

    # Create sample documents
    print("\n3. Creating sample documents...")
    docs = create_sample_documents()
    for doc in docs:
        print(f"   Created: {doc['title']}")

    # Upload documents
    print("\n4. Uploading documents...")
    for doc in docs:
        try:
            metadata = {
                "title": doc["title"],
                "category": doc["category"],
                "source": "test_script",
                "uploaded_at": datetime.now().isoformat()
            }
            data_manager.insert_document("documents", doc["path"], metadata)
            print(f"   ✓ Uploaded: {doc['title']}")
        except Exception as e:
            print(f"   ✗ Failed to upload {doc['title']}: {e}")

    # Clean up temp files
    for doc in docs:
        Path(doc["path"]).unlink(missing_ok=True)

    # Check chunks
    print("\n5. Checking generated chunks...")
    try:
        import pixeltable as pxt
        chunks_view = pxt.get_table("documents_chunks")
        chunk_count = chunks_view.count()
        print(f"   ✓ Generated {chunk_count} chunks")

        # Show sample chunks
        if chunk_count > 0:
            print("\n   Sample chunks:")
            df = chunks_view.limit(3).collect().to_pandas()
            for idx, row in df.iterrows():
                title = row.get('title', 'Unknown')
                text = str(row.get('text', ''))[:100]
                print(f"   - [{title}] {text}...")
    except Exception as e:
        print(f"   ✗ Error checking chunks: {e}")

    # Test search
    print("\n6. Testing semantic search...")
    test_queries = [
        "How many days of annual leave?",
        "How do I create a report?",
        "Contact support"
    ]

    for query in test_queries:
        try:
            results = data_manager.search(
                table_name="documents",
                query=query,
                column="text",
                top_k=2
            )

            if not results.empty:
                print(f"\n   Query: '{query}'")
                for idx, row in results.iterrows():
                    title = row.get('title', 'Unknown')
                    text = str(row.get('text', ''))[:80]
                    print(f"   → [{title}] {text}...")
            else:
                print(f"   Query: '{query}' - No results")
        except Exception as e:
            print(f"   ✗ Search failed for '{query}': {e}")

    print("\n" + "=" * 60)
    print("Test Complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("  1. Run 'chainlit run app.py' to test the chatbot")
    print("  2. Run 'streamlit run admin/web/app.py' to test web admin")
    print("  3. Ask questions about leave policy or the user manual")


if __name__ == "__main__":
    main()
