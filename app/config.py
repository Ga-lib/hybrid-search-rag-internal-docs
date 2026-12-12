from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    api_key: str = Field(default="change-me", min_length=8)
    google_api_key: str = ""
    gemini_chat_model: str = "gemini-2.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    embedding_dimension: int = 3072
    pinecone_api_key: str = ""
    pinecone_index_name: str = "internal-docs-hybrid"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"
    pinecone_create_index: bool = False
    cohere_api_key: str = ""
    cohere_rerank_model: str = "rerank-v5.0-fast"
    chunk_size: int = 1000
    chunk_overlap: int = 150
    dense_top_k: int = 20
    bm25_top_k: int = 20
    rerank_top_k: int = 8
    default_top_k: int = 5
    rrf_k: int = 60
    max_upload_mb: int = 20
    bm25_store_path: str = "data/bm25_corpus.json"

@lru_cache
def get_settings() -> Settings:
    return Settings()
