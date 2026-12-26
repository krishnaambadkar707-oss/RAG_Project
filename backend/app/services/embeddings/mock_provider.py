import math
import re
import hashlib
from collections import Counter
from typing import List
from app.services.embeddings.base import EmbeddingProvider

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "into",
    "and", "or", "but", "if", "then", "than", "that", "this", "these", "those",
    "what", "which", "who", "whom", "whose", "when", "where", "why", "how",
    "do", "does", "did", "can", "could", "should", "would", "may", "might",
    "will", "shall", "have", "has", "had", "not", "no", "it", "its", "my",
    "your", "our", "their", "his", "her", "we", "you", "they", "me", "us",
    "about", "tell", "give", "show", "explain"
}

class MockEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic semantic feature-hashing embedding provider for local development,
    offline demos, and CI/CD testing with 0 external API dependencies.
    Filters stop words and applies sublinear TF weighting for higher-precision retrieval.
    """
    def __init__(self, dim: int = 384):
        self._dim = dim
        self._model_name = "atlas-mock-embed-v1 (384d)"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        return self._dim

    def _hash_token(self, token: str) -> int:
        return int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % self._dim

    def _sign_token(self, token: str) -> float:
        digest = hashlib.md5((token + "_sign").encode("utf-8")).digest()
        return 1.0 if (digest[0] & 1) == 0 else -1.0

    def embed_text(self, text: str) -> List[float]:
        vec = [0.0] * self._dim
        raw_tokens = re.findall(r"[a-z0-9#]+", text.lower())
        if not raw_tokens:
            return vec

        tokens = [t for t in raw_tokens if t not in STOP_WORDS and len(t) > 1]
        if not tokens:
            tokens = raw_tokens

        counts = Counter(tokens)
        for token, freq in counts.items():
            weight = 1.0 + math.log(freq)
            idx = self._hash_token(token)
            vec[idx] += weight * self._sign_token(token)

        # Bigrams capture exact phrase intent (e.g., "remote work", "brand colors")
        bigram_counts = Counter(f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1))
        for bigram, freq in bigram_counts.items():
            weight = 0.8 * (1.0 + math.log(freq))
            idx = self._hash_token(bigram)
            vec[idx] += weight * self._sign_token(bigram)

        # L2 normalize vector
        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [round(x / norm, 6) for x in vec]
        return vec

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]
