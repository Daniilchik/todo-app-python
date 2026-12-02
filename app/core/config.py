from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    app_name: str = "Todo App"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./todo.db"


settings = Settings()
