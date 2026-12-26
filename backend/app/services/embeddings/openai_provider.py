import httpx
from typing import List
from app.services.embeddings.base import EmbeddingProvider
from app.config import settings

class OpenAIEmbeddingProvider(EmbeddingProvider):
    def __init__(self, api_key: str = settings.OPENAI_API_KEY, model: str = settings.OPENAI_EMBEDDING_MODEL):
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or "text-embedding-3-small"
        self._dim = 1536

    @property
    def model_name(self) -> str:
        return f"openai/{self.model}"

    @property
    def dimension(self) -> int:
        return self._dim

    def embed_text(self, text: str) -> List[float]:
        return self.embed_batch([text])[0]

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is not configured in .env")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "input": texts,
            "model": self.model
        }

        with httpx.Client(timeout=30.0) as client:
            resp = client.post("https://api.openai.com/v1/embeddings", json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            return [item["embedding"] for item in data["data"]]
