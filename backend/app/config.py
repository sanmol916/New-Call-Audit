from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # AI
    openai_api_key: str = ""
    openai_transcribe_model: str = "whisper-1"
    openai_analyze_model: str = "gpt-4o-mini"

    business_context: str = (
        "Generic B2B products. Replace BUSINESS_CONTEXT in .env with your "
        "real product line for sharper red-flag detection."
    )

    # Storage
    storage_backend: str = "local"  # local|s3
    storage_dir: str = "./storage/audio"  # used when backend=local
    s3_bucket: str = ""
    s3_endpoint_url: str = ""  # e.g. https://<account>.r2.cloudflarestorage.com
    s3_region: str = "auto"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""

    # DB
    database_url: str = "sqlite:///./call_audit.db"

    # CORS / cookies
    frontend_origin: str = "http://localhost:3000"

    # Auth
    owner_password: str = ""  # set this to enable login
    session_secret: str = "dev-secret-change-me"  # cookie signing key

    @property
    def mock_mode(self) -> bool:
        return not self.openai_api_key.strip()

    @property
    def auth_enabled(self) -> bool:
        return bool(self.owner_password.strip())


settings = Settings()
