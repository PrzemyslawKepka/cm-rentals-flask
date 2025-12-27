"""Error handlers for the application."""

from flask import Blueprint, render_template
from werkzeug.exceptions import HTTPException

errors_bp = Blueprint("errors", __name__)


@errors_bp.app_errorhandler(404)
def not_found_error(error):
    """Handle 404 errors (page not found).

    Args:
        error: The error instance

    Returns:
        Tuple of (template, status_code)
    """
    return render_template("errors/404.html"), 404


@errors_bp.app_errorhandler(500)
def internal_error(error):
    """Handle 500 errors (internal server error).

    Args:
        error: The error instance

    Returns:
        Tuple of (template, status_code)
    """
    return render_template("errors/500.html"), 500


@errors_bp.app_errorhandler(Exception)
def handle_exception(error):
    """Handle unexpected exceptions.

    Preserves HTTP status codes for HTTP exceptions (403, 401, 405, etc.)
    and returns 500 only for non-HTTP exceptions.

    Args:
        error: The exception instance

    Returns:
        Tuple of (template, status_code)
    """
    # If this is an HTTP exception, preserve its status code
    if isinstance(error, HTTPException):
        # For known HTTP errors with custom templates, render them
        if error.code == 404:
            return render_template("errors/404.html"), 404
        elif error.code == 500:
            return render_template("errors/500.html"), 500
        else:
            # For other HTTP errors (403, 401, 405, etc.), return the original response
            # This preserves the correct status code and default error message
            return error

    # For non-HTTP exceptions (actual server errors), log and return 500
    # In production, you would log the error here
    return render_template("errors/500.html"), 500
