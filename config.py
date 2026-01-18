"""
Configuration management for VIP Telegram Subscription Bot.
Loads settings from environment variables with validation.
"""

import os
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Telegram Bot
    telegram_bot_token: str = Field(..., env="TELEGRAM_BOT_TOKEN")
    
    # Supabase
    supabase_url: str = Field(..., env="SUPABASE_URL")
    supabase_key: str = Field(..., env="SUPABASE_KEY")
    supabase_service_key: str = Field(..., env="SUPABASE_SERVICE_KEY")
    
    # Admin Configuration
    authorized_admin_ids: str = Field(default="", env="AUTHORIZED_ADMIN_IDS")
    
    # Application Settings
    environment: str = Field(default="development", env="ENVIRONMENT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Payment Settings
    payment_verification_timeout_hours: int = Field(default=24, env="PAYMENT_VERIFICATION_TIMEOUT_HOURS")
    
    # Community Settings
    community_name: str = Field(default="VIP Community", env="COMMUNITY_NAME")
    support_email: str = Field(default="support@example.com", env="SUPPORT_EMAIL")
    support_telegram: str = Field(default="@Support", env="SUPPORT_TELEGRAM")

    # Stripe Connect Settings
    stripe_api_key: str = Field(default="", env="STRIPE_API_KEY")
    stripe_client_id: str = Field(default="", env="STRIPE_CLIENT_ID")
    base_url: str = Field(default="http://localhost:8000", env="BASE_URL")
    stripe_publishable_key: str = Field(default="", env="STRIPE_PUBLISHABLE_KEY")
    stripe_webhook_secret: str = Field(default="", env="STRIPE_WEBHOOK_SECRET")
    
    @property
    def admin_ids(self) -> List[int]:
        """Parse comma-separated admin IDs into list of integers."""
        if not self.authorized_admin_ids:
            return []
        return [int(id.strip()) for id in self.authorized_admin_ids.split(",") if id.strip()]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Global settings instance
settings = Settings()
