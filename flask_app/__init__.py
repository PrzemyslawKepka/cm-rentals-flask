from flask import Flask

from .services.properties import PropertyService


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    property_service = PropertyService()

    from .views import bp as main_bp

    app.register_blueprint(main_bp)
    app.config["PROPERTY_SERVICE"] = property_service

    @app.context_processor
    def inject_globals():
        from datetime import datetime

        return {
            "property_service": property_service,
            "current_year": datetime.utcnow().year,
        }

    return app
