from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    data_dir: Path = ROOT / "data"
    app_secret_key: str = ""            # Fernet key; auto-generated into data/.secret if empty
    row_limit: int = 500                # max rows returned to the UI
    export_row_limit: int = 10000       # max rows in CSV export
    query_timeout_seconds: int = 15
    max_sql_retries: int = 2
    allow_local_sqlite_paths: bool = False  # if False, SQLite files must live in DATA_DIR
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"


settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
