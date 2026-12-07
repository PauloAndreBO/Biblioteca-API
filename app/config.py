from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./biblioteca.db"
    secret_key: str = Field(min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    open_library_contact: str = "contato@example.com"
    open_library_timeout: float = 5.0
    cors_origins: list[str] = []
    login_max_attempts: int = 5
    login_window_seconds: int = 900

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()