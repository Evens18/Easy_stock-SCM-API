from pydantic_settings import BaseSettings
from typing import List
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    DEBUG: bool = os.getenv("DEBUG")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    
    # Application
    PROJECT_NAME: str = os.getenv("PROJECT_NAME")
    VERSION: str = os.getenv("VERSION")
    DESCRIPTION: str = os.getenv("DESCRIPTION")
    DOCS_URL: str = "/docs"
    REDOC_URL: str = "/redoc"
    API_MESSAGE: str = "Supply Chain Management API"
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["*"]

    class Config:
        env_file = ".env"
        case_sensitive = True
        env_split_delimiter = ","

settings = Settings()