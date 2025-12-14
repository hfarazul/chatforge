"""
Load sample data for testing the RAG Chatbot Framework.

Run with: python scripts/load_sample_data.py
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.config import get_config
from src.data.manager import get_data_manager


# Sample product data
SAMPLE_PRODUCTS = [
    {
        "sku": "ELEC-001",
        "name": "Wireless Bluetooth Headphones",
        "description": "Premium over-ear wireless headphones with active noise cancellation, 30-hour battery life, and comfortable memory foam ear cushions. Perfect for music lovers and professionals.",
        "price": 149.99,
        "category": "electronics",
        "image_url": ""
    },
    {
        "sku": "ELEC-002",
        "name": "USB-C Fast Charger",
        "description": "65W USB-C fast charger compatible with laptops, tablets, and smartphones. Compact design with foldable prongs for travel.",
        "price": 39.99,
        "category": "electronics",
        "image_url": ""
    },
    {
        "sku": "HOME-001",
        "name": "Smart LED Desk Lamp",
        "description": "Adjustable LED desk lamp with touch controls, 5 brightness levels, and 3 color temperature modes. USB charging port included.",
        "price": 59.99,
        "category": "home",
        "image_url": ""
    },
    {
        "sku": "CLOTH-001",
        "name": "Cotton Casual T-Shirt",
        "description": "Soft 100% organic cotton t-shirt in classic fit. Available in multiple colors. Machine washable and pre-shrunk.",
        "price": 24.99,
        "category": "clothing",
        "image_url": ""
    },
    {
        "sku": "CLOTH-002",
        "name": "Running Shoes Pro",
        "description": "Lightweight running shoes with responsive cushioning and breathable mesh upper. Great for marathon training and daily runs.",
        "price": 119.99,
        "category": "clothing",
        "image_url": ""
    }
]

# Sample FAQ data
SAMPLE_FAQS = [
    {
        "question": "What is your return policy?",
        "answer": "We offer a 30-day return policy for all unused items in original packaging. Simply contact our support team to initiate a return. Refunds are processed within 5-7 business days after we receive the item.",
        "topic": "returns"
    },
    {
        "question": "How long does shipping take?",
        "answer": "Standard shipping takes 5-7 business days. Express shipping (2-3 days) is available for an additional $9.99. Free shipping on orders over $50.",
        "topic": "shipping"
    },
    {
        "question": "Do you ship internationally?",
        "answer": "Yes, we ship to over 50 countries. International shipping typically takes 10-15 business days. Customs duties and taxes may apply depending on your country.",
        "topic": "shipping"
    },
    {
        "question": "How can I track my order?",
        "answer": "Once your order ships, you'll receive an email with a tracking number. You can track your package on our website or directly on the carrier's site.",
        "topic": "shipping"
    },
    {
        "question": "What payment methods do you accept?",
        "answer": "We accept Visa, MasterCard, American Express, PayPal, and Apple Pay. All transactions are secured with SSL encryption.",
        "topic": "payments"
    },
    {
        "question": "How do I contact customer support?",
        "answer": "You can reach our support team via email at support@example.com, by phone at 1-800-123-4567 (Mon-Fri 9am-6pm EST), or through the live chat on our website.",
        "topic": "support"
    }
]


def main():
    print("Loading sample data into RAG Chatbot Framework...\n")

    # Initialize
    config = get_config()
    data_manager = get_data_manager()

    print("Initializing Pixeltable tables...")
    data_manager.initialize()

    # Load products
    print(f"\nLoading {len(SAMPLE_PRODUCTS)} sample products...")
    try:
        count = data_manager.insert("products", SAMPLE_PRODUCTS)
        print(f"  Inserted {count} products")
    except Exception as e:
        print(f"  Warning: {e}")

    # Load FAQs
    print(f"\nLoading {len(SAMPLE_FAQS)} sample FAQs...")
    try:
        count = data_manager.insert("faqs", SAMPLE_FAQS)
        print(f"  Inserted {count} FAQs")
    except Exception as e:
        print(f"  Warning: {e}")

    print("\nSample data loaded successfully!")
    print("\nYou can now run the chatbot with: chainlit run app.py")
    print("\nTry asking questions like:")
    print('  - "What headphones do you have?"')
    print('  - "What is your return policy?"')
    print('  - "Do you have any running shoes?"')
    print('  - "How much is shipping?"')


if __name__ == "__main__":
    main()
