from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "sentinela"
    environment: str = "dev"
    # Preenchido pelo deploy (SHA do commit) para saber qual versão está no ar.
    version: str = "dev"

    aws_region: str = "us-east-2"
    results_table: str = "sentinela-dev-results"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="SENTINELA_", extra="ignore")


settings = Settings()
