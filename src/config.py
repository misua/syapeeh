"""Configuration management for Shopee Monitor."""
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class MonitoringConfig(BaseSettings):
    """Monitoring configuration settings."""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
    check_interval_minutes: int = Field(default=30, ge=1, le=1440)
    shop_id: str = Field(default="41735247")
    state_file_path: str = Field(default="./data/state.json")
    products_config_path: str = Field(default="./config/products.json")
    log_level: str = Field(default="INFO")


class SMTPConfig(BaseSettings):
    """SMTP configuration for email notifications."""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
    smtp_host: str = Field(default="smtp.gmail.com")
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_user: str
    smtp_password: str
    notification_email: str
    
    @field_validator("notification_email")
    @classmethod
    def validate_emails(cls, v: str) -> str:
        """Validate email addresses."""
        if not v or "@" not in v:
            raise ValueError("Invalid email address")
        return v


class ShopeeAPIConfig(BaseSettings):
    """Shopee API configuration."""
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
    shopee_base_url: str = Field(default="https://shopee.ph")
    api_timeout_seconds: int = Field(default=30, ge=5, le=120)


class StealthConfig(BaseSettings):
    """Stealth randomization configuration for avoiding bot detection."""
    
    model_config = SettingsConfigDict(env_prefix="STEALTH_", env_file=".env", env_file_encoding="utf-8", extra="ignore")
    
    enabled: bool = Field(default=True)
    base_interval_minutes: int = Field(default=20, ge=5, le=60)
    interval_jitter_percent: int = Field(default=40, ge=0, le=100)
    inter_product_delay_min: float = Field(default=2.0, ge=0.5)
    inter_product_delay_max: float = Field(default=8.0, le=30.0)
    page_load_wait_min: float = Field(default=6.0, ge=3.0)
    page_load_wait_max: float = Field(default=12.0, le=30.0)
    shuffle_product_order: bool = Field(default=True)
    random_browse_enabled: bool = Field(default=False)
    random_browse_probability: float = Field(default=0.15, ge=0.0, le=1.0)


class ProductConfig:
    """Product configuration model."""
    
    def __init__(self, item_id: str, name: str, slug: str):
        self.item_id = item_id
        self.name = name
        self.slug = slug
        
    def is_valid(self) -> bool:
        """Check if product configuration is valid."""
        return self.item_id not in ["TBD", "", None]
    
    def __repr__(self) -> str:
        return f"ProductConfig(item_id={self.item_id}, name={self.name})"


class AppConfig:
    """Main application configuration."""
    
    def __init__(self):
        self.monitoring = MonitoringConfig()
        self.smtp = SMTPConfig()
        self.api = ShopeeAPIConfig()
        self.stealth = StealthConfig()
        
    @classmethod
    def load(cls) -> "AppConfig":
        """Load and validate configuration."""
        return cls()
