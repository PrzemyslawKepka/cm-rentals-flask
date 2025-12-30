"""Application configuration."""

import os
from typing import Optional


class Config:
    """Base configuration."""

    # Flask settings
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-production"

    # Supabase settings
    SUPABASE_URL: Optional[str] = os.environ.get("SUPABASE_URL")
    SUPABASE_KEY: Optional[str] = os.environ.get("SUPABASE_KEY")
    SUPABASE_SCHEMA: str = os.environ.get("SUPABASE_SCHEMA", "public")
    SUPABASE_PROPERTIES_TABLE: str = os.environ.get(
        "SUPABASE_PROPERTIES_TABLE", "properties_CM_pub"
    )
    SUPABASE_DEFAULT_LOCATION_TABLE: str = os.environ.get(
        "SUPABASE_DEFAULT_LOCATION_TABLE", "default_location_CM_pub"
    )
    SUPABASE_AVAILABILITY_TABLE: str = os.environ.get(
        "SUPABASE_AVAILABILITY_TABLE", "availability_CM_pub"
    )

    # Map settings
    SHOW_DEFAULT_LOCATION_ON_MAP: bool = os.environ.get(
        "SHOW_DEFAULT_LOCATION_ON_MAP", "false"
    ).lower() in ("true", "1", "yes")

    # Cache settings
    PROPERTY_SERVICE_CACHE_TTL: int = int(
        os.environ.get("PROPERTY_SERVICE_CACHE_TTL", "300")
    )

    # Availability settings
    AVAILABILITY_EXPIRATION_PERIOD: int = int(
        os.environ.get("AVAILABILITY_EXPIRATION_PERIOD", "3")
    )  # In months - if the most recent availability is older than this, status becomes TBD

    # Static assets
    APP_LOGO_EXISTS: bool = True  # Set to True when logo is added


class DevelopmentConfig(Config):
    """Development configuration."""

    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration."""

    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration."""

    DEBUG = True
    TESTING = True
    PROPERTY_SERVICE_CACHE_TTL = 0  # Disable cache for tests


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}


def get_config(config_name: str = "default") -> type[Config]:
    """Get configuration class by name.

    Args:
        config_name: Name of the configuration ('development', 'production', 'testing', 'default')

    Returns:
        Configuration class
    """
    return config_by_name.get(config_name, DevelopmentConfig)
