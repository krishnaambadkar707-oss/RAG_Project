from app.config import settings
from app.services.embeddings.base import EmbeddingProvider
from app.services.embeddings.mock_provider import MockEmbeddingProvider
from app.services.embeddings.openai_provider import OpenAIEmbeddingProvider
from app.services.embeddings.gemini_provider import GeminiEmbeddingProvider

_provider_instance = None

def get_embedding_provider() -> EmbeddingProvider:
    global _provider_instance
    if _provider_instance is not None:
        return _provider_instance

    choice = settings.EMBEDDING_PROVIDER.lower()
    if choice == "openai" and settings.OPENAI_API_KEY:
        _provider_instance = OpenAIEmbeddingProvider()
    elif choice in ["gemini", "google"] and settings.GEMINI_API_KEY:
        _provider_instance = GeminiEmbeddingProvider()
    else:
        # Defaults smoothly to local deterministic provider
        _provider_instance = MockEmbeddingProvider()

    return _provider_instance
