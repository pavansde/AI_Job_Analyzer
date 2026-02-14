import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./ai_job_analyzer.db"
    SECRET_KEY: str = "changeme"
    OPENAI_API_KEY: str

    class Config:
        env_file = ".env"

settings = Settings()
