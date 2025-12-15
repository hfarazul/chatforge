"""
Pytest configuration and fixtures for RAG Chatbot Framework tests.
"""
import pytest
import os
import sys

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return {
        "app": {
            "name": "Test RAG Assistant",
            "description": "Test instance"
        },
        "llm": {
            "provider": "openai",
            "openai": {
                "model": "gpt-4",
                "temperature": 0.7,
                "max_tokens": 2048
            }
        },
        "data": {
            "pixeltable_dir": "./test_data/pixeltable",
            "tables": []
        },
        "rag": {
            "top_k": 5,
            "similarity_threshold": 0.7
        }
    }


@pytest.fixture
def sample_messages():
    """Sample conversation messages for testing."""
    return [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": "Hi! How can I help you today?"},
    ]


@pytest.fixture
def sample_product_data():
    """Sample product data for testing."""
    return [
        {
            "sku": "TEST001",
            "name": "Test Product 1",
            "description": "A test product for unit testing",
            "price": 99.99,
            "category": "Testing"
        },
        {
            "sku": "TEST002",
            "name": "Test Product 2",
            "description": "Another test product",
            "price": 149.99,
            "category": "Testing"
        }
    ]
