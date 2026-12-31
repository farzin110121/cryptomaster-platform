import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    api_token: str = os.getenv("FM_API_TOKEN", "")
    database_path: str = os.getenv("FM_DATABASE_PATH", "./data/finance_manager.sqlite3")
    mode: str = os.getenv("FM_MODE", "research")

settings = Settings()
