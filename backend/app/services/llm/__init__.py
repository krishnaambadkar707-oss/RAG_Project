from app.config import settings
from app.services.llm.base import LLMProvider
from app.services.llm.mock_provider import MockLLMProvider
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.gemini_provider import GeminiProvider

_llm_instance = None

def get_llm_provider() -> LLMProvider:
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    choice = settings.LLM_PROVIDER.lower()
    if choice == "openai" and settings.OPENAI_API_KEY:
        _llm_instance = OpenAIProvider()
    elif choice in ["gemini", "google"] and settings.GEMINI_API_KEY:
        _llm_instance = GeminiProvider()
    else:
        _llm_instance = MockLLMProvider()

    return _llm_instance
