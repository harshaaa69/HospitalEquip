from functools import lru_cache
from pathlib import Path
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "HospitalEquip"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = False

    db_host: str = "127.0.0.1"
    db_port: int = 5432
    db_name: str
    db_test_name: str
    db_user: str
    db_password: SecretStr

    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    frontend_url: str = "http://localhost:3000"
    timezone: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore")

    def get_database_url(self, testing: bool = False) -> URL:
        return URL.create(drivername="postgresql+psycopg", username=self.db_user, password=self.db_password.get_secret_value(), host=self.db_host, port=self.db_port, database=self.db_test_name if testing else self.db_name)


@lru_cache
def get_settings() -> Settings:
    return Settings.model_validate({})


settings = get_settings()
