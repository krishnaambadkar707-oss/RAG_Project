from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_VERCEL = os.getenv("VERCEL") == "1"

if IS_VERCEL:
    DATA_DIR = "/tmp/atlas_data"
    DEFAULT_DB_FILE = "/tmp/atlas_knowledge.db"
else:
    DATA_DIR = os.path.join(BASE_DIR, "data")
    DEFAULT_DB_FILE = os.path.join(BASE_DIR, "atlas_knowledge.db").replace("\\", "/")

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    HOST: str = "127.0.0.1"
    PORT: int = 8000
    ENVIRONMENT: str = "development"
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]

    SECRET_KEY: str = "atlas-knowledge-secret-key-development-mode-secure-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{DEFAULT_DB_FILE}"
    STORAGE_PATH: str = os.path.join(DATA_DIR, "storage")
    VECTOR_STORE_PATH: str = os.path.join(DATA_DIR, "vector_store")

    EMBEDDING_PROVIDER: str = "mock"
    LLM_PROVIDER: str = "mock"

    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"

    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    GEMINI_CHAT_MODEL: str = "gemini-1.5-flash"

    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100
    TOP_K_RETRIEVAL: int = 4
    SIMILARITY_THRESHOLD: float = 0.18
    MAX_CONTEXT_TOKENS: int = 3500

settings = Settings()

if not os.path.isabs(settings.STORAGE_PATH):
    settings.STORAGE_PATH = os.path.abspath(os.path.join(BASE_DIR, settings.STORAGE_PATH))
if not os.path.isabs(settings.VECTOR_STORE_PATH):
    settings.VECTOR_STORE_PATH = os.path.abspath(os.path.join(BASE_DIR, settings.VECTOR_STORE_PATH))

os.makedirs(settings.STORAGE_PATH, exist_ok=True)
os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)
