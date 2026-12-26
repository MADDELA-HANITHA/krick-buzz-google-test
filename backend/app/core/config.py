from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Krikbuzz Live"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "sqlite:///./krikbuzz.db"
    JWT_SECRET: str = "krikbuzz-dev-secret-change-in-production-32chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    FRONTEND_URL: str = "http://localhost:5173"
    EXTRA_CORS_ORIGINS: str = ""

    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    REDIS_URL: str = ""

    SIMULATOR_INTERVAL_SECONDS: float = 3.0
    SIMULATOR_AUTO_START: bool = True
    DEFAULT_MATCH_ID: str = "demo"
    DEFAULT_OVERS_PER_INNINGS: int = 20

    ADMIN_BOOTSTRAP_EMAIL: str = "admin@krikbuzz.local"
    ADMIN_BOOTSTRAP_PASSWORD: str = "123456"
    ADMIN_BOOTSTRAP_NAME: str = "Admin"

    @property
    def cors_origins(self) -> list[str]:
        origins = {
            self.FRONTEND_URL.rstrip("/"),
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
        }
        if self.EXTRA_CORS_ORIGINS:
            for item in self.EXTRA_CORS_ORIGINS.split(","):
                item = item.strip().rstrip("/")
                if item:
                    origins.add(item)
        return sorted(origins)


@lru_cache
def get_settings() -> Settings:
    return Settings()
