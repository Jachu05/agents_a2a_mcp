import os
from db.vector_utils import ChromaWrapper


CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_store")


def seed_vectors():
    os.makedirs(CHROMA_DIR, exist_ok=True)
    chroma = ChromaWrapper(CHROMA_DIR)
    ids = ["p1", "p2", "p3"]
    texts = [
        "iPhone 15 is a smartphone by Apple with advanced camera",
        "Sony WH-1000XM5 are over-ear noise-canceling headphones",
        "MacBook Air M3 is a lightweight laptop from Apple",
    ]
    chroma.upsert(ids, texts)


if __name__ == "__main__":
    seed_vectors()
    print("Seeded Chroma vector store.")


