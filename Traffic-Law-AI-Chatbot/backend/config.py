"""
Configuration settings for Sri Lanka Traffic Law AI Chatbot.
Loads settings from environment variables or .env file.
"""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))


class Settings(BaseSettings):
    APP_NAME: str = "Sri Lanka Traffic Law AI Chatbot"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # AI Model Settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")

    # WhatsApp Cloud API Settings
    WHATSAPP_TOKEN: str = os.getenv("WHATSAPP_TOKEN", "")
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_VERIFY_TOKEN: str = os.getenv("WHATSAPP_VERIFY_TOKEN", "traffic_law_verify_token_2026")

    # Storage Paths
    PROJECT_ROOT: str = PROJECT_ROOT
    CHROMA_DB_DIR: str = os.path.join(PROJECT_ROOT, "knowledge-base", "chroma_db")
    EXTRACTED_DIR: str = os.path.join(PROJECT_ROOT, "knowledge-base", "extracted-text")
    PROCESSED_DIR: str = os.path.join(PROJECT_ROOT, "knowledge-base", "processed-data")

    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
