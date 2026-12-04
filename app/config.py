from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./biblioteca.db"
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    open_library_contact: str = "contato@example.com"
    open_library_timeout: float = 5.0
    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()