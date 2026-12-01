from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://kneesetu:kneesetu@localhost:5432/kneesetu"
    jwt_secret: str = "dev-only-change-me"
    jwt_exp_minutes: int = 60 * 12
    seed_demo: bool = True
    data_dir: str = "./data"
    ml_url: str = "http://localhost:8001"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
