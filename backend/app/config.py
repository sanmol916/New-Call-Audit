from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: str = ""
    openai_transcribe_model: str = "whisper-1"
    openai_analyze_model: str = "gpt-4o-mini"

    business_context: str = (
        "Generic B2B products. Replace BUSINESS_CONTEXT in .env with your "
        "real product line for sharper red-flag detection."
    )

    storage_dir: str = "./storage/audio"
    database_url: str = "sqlite:///./call_audit.db"
    frontend_origin: str = "http://localhost:3000"

    @property
    def mock_mode(self) -> bool:
        return not self.openai_api_key.strip()


settings = Settings()
