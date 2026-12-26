import httpx
from typing import List
from app.services.embeddings.base import EmbeddingProvider
from app.config import settings

class GeminiEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str = settings.GEMINI_API_KEY, model: str = settings.GEMINI_EMBEDDING_MODEL):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or "text-embedding-004"
        self._dim = 768

    @property
    def model_name(self) -> str:
        return f"google/{self.model}"

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_text(self, text: str) -> List[float]:
        return self.embed_batch([text])[0]

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY is not configured in .env")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:batchEmbedContents?key={self.api_key}"
        requests_payload = [{"model": f"models/{self.model}", "content": {"parts": [{"text": t}]}} for t in texts]

        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json={"requests": requests_payload})
            resp.raise_for_status()
            data = resp.json()
            return [emb["values"] for emb in data.get("embeddings", [])]
