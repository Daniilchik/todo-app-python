from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    app_name: str = "Todo App"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./todo.db"
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = "change-me-in-production-please-32-bytes"
    access_token_minutes: int = 30
    refresh_token_days: int = 7


settings = Settings()
