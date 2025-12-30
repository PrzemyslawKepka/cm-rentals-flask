"""Flask application factory."""

import os

from dotenv import load_dotenv
from flask import Flask

# Load environment variables BEFORE importing config
# This ensures .env values are available when Config class attributes are evaluated
load_dotenv()

from .config import get_config  # noqa: E402
from .services.properties import PropertyService  # noqa: E402


def create_app(config_name: str = None) -> Flask:
    """Create and configure the Flask application.

    Args:
        config_name: Configuration name ('development', 'production', 'testing', 'default')

    Returns:
        Configured Flask application instance
    """

    # Determine configuration
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    # Load configuration
    config_class = get_config(config_name)
    app.config.from_object(config_class)

    # Initialize services with config values
    property_service = PropertyService(
        supabase_url=app.config.get("SUPABASE_URL"),
        supabase_key=app.config.get("SUPABASE_KEY"),
        schema=app.config.get("SUPABASE_SCHEMA"),
        data_table=app.config.get("SUPABASE_PROPERTIES_TABLE"),
        default_location_table=app.config.get("SUPABASE_DEFAULT_LOCATION_TABLE"),
        availability_table=app.config.get("SUPABASE_AVAILABILITY_TABLE"),
        cache_ttl=app.config.get("PROPERTY_SERVICE_CACHE_TTL"),
        availability_expiration_period=app.config.get("AVAILABILITY_EXPIRATION_PERIOD"),
    )

    # Store service in app extensions (proper Flask pattern)
    app.extensions = app.extensions or {}
    app.extensions["property_service"] = property_service

    # Register blueprints
    from .errors import errors_bp
    from .views import bp as main_bp

    app.register_blueprint(main_bp, url_prefix="/")
    app.register_blueprint(errors_bp)

    # Context processors
    @app.context_processor
    def inject_globals():
        from datetime import datetime, timezone

        return {
            "property_service": property_service,
            "current_year": datetime.now(timezone.utc).year,
        }

    return app
