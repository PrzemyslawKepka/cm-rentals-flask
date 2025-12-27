"""Error handlers for the application."""
from flask import render_template, Blueprint

errors_bp = Blueprint('errors', __name__)


@errors_bp.app_errorhandler(404)
def not_found_error(error):
    """Handle 404 errors (page not found).

    Args:
        error: The error instance

    Returns:
        Tuple of (template, status_code)
    """
    return render_template('errors/404.html'), 404


@errors_bp.app_errorhandler(500)
def internal_error(error):
    """Handle 500 errors (internal server error).

    Args:
        error: The error instance

    Returns:
        Tuple of (template, status_code)
    """
    return render_template('errors/500.html'), 500


@errors_bp.app_errorhandler(Exception)
def handle_exception(error):
    """Handle unexpected exceptions.

    In production, logs the error and shows a generic error page.

    Args:
        error: The exception instance

    Returns:
        Tuple of (template, status_code)
    """
    # In production, you would log the error here
    # For now, we'll just show the 500 error page
    return render_template('errors/500.html'), 500
