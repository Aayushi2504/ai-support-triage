from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_embedding_model: str = "nomic-embed-text"
    database_url: str = "postgresql://user:password@localhost:5432/support_triage"
    dev_mode: bool = False
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    faiss_index_path: str = "data/faiss_index.bin"
    faiss_metadata_path: str = "data/faiss_metadata.json"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
