from typing import List, Tuple, Any, Dict, Optional
import chromadb
from chromadb.api import ClientAPI
from chromadb.config import Settings


class SimpleHashingEmbedding:
    def __init__(self, dim: int = 384):
        self.dim = dim

    # Chroma expects parameter name 'input' in the EmbeddingFunction.__call__ signature
    def __call__(self, input: List[str]) -> List[List[float]]:  # type: ignore[override]
        embeddings: List[List[float]] = []
        for text in input:
            vec = [0.0] * self.dim
            for i, ch in enumerate(text.encode("utf-8")):
                vec[i % self.dim] += (float(ch) - 127.0) / 127.0
            norm = sum(v * v for v in vec) ** 0.5 or 1.0
            embeddings.append([v / norm for v in vec])
        return embeddings


class ChromaWrapper:
    def __init__(self, persist_directory: str, collection_name: str = "demo"):
        # Disable Chroma anonymized telemetry to avoid noisy PostHog errors in console
        self.client: ClientAPI = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False),
        )
        self.embedding_fn = SimpleHashingEmbedding()
        self.collection = self.client.get_or_create_collection(
            collection_name, embedding_function=self.embedding_fn
        )

    def upsert(self, ids: List[str], texts: List[str], metadatas: Optional[List[Dict[str, Any]]] = None):
        self.collection.upsert(ids=ids, documents=texts, metadatas=metadatas)

    def query(self, text: str, n_results: int = 3) -> List[Tuple[str, float]]:
        res = self.collection.query(query_texts=[text], n_results=n_results)
        docs = res.get("documents", [[]])[0]
        dists = res.get("distances", [[]])[0]
        return list(zip(docs, dists))


