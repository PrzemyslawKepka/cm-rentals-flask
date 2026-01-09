from __future__ import annotations

from typing import Iterable, List, Tuple

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    render_template,
    request,
    url_for,
)

from .services.properties import Property, PropertyService
from .utils.map_builder import build_map_html

bp = Blueprint("main", __name__)


def _property_service() -> PropertyService:
    """Get property service from app extensions."""
    service = current_app.extensions.get("property_service")
    if not service:
        raise RuntimeError("Property service is not configured on the Flask app.")
    return service


@bp.route("/")
def index():
    service = _property_service()
    all_properties = service.list_properties()

    price_min, price_max = _get_price_range(all_properties)

    # Only fetch and show default location if enabled in config
    default_location = None
    if current_app.config.get("SHOW_DEFAULT_LOCATION_ON_MAP", False):
        default_location = service.get_default_location()

    query_min = _parse_int(request.args.get("price_min"))
    query_max = _parse_int(request.args.get("price_max"))
    selected_statuses = request.args.getlist("status")

    # Validate price range (reasonable limits: 0 to 1,000,000 THB)
    query_min = _validate_price(query_min, 0, 1000000)
    query_max = _validate_price(query_max, 0, 1000000)

    # Get valid status options and validate selected statuses
    status_options = sorted(
        {prop.status_label for prop in all_properties if prop.status_label}
    )
    selected_statuses = _validate_statuses(selected_statuses, set(status_options))

    filtered_properties = service.filter_properties(
        min_price=query_min or price_min,
        max_price=query_max or price_max,
        statuses=selected_statuses,
    )

    detail_urls = {
        prop.slug: url_for("main.listing_detail", slug=prop.slug)
        for prop in filtered_properties
    }
    map_data = build_map_html(
        filtered_properties,
        property_service=service,
        default_location=default_location,
        detail_url_by_slug=detail_urls,
    )

    return render_template(
        "index.html",
        map_head=map_data["head"],
        map_html=map_data["body"],
        properties=filtered_properties,
        status_options=status_options,
        selected_statuses=selected_statuses,
        price_min=price_min,
        price_max=price_max,
        selected_price_min=query_min or price_min,
        selected_price_max=query_max or price_max,
    )


@bp.route("/listing/<slug>")
def listing_detail(slug: str):
    service = _property_service()
    listing = service.get_property_by_slug(slug)
    if not listing:
        abort(404)

    # Only fetch and show default location if enabled in config
    default_location = None
    if current_app.config.get("SHOW_DEFAULT_LOCATION_ON_MAP", False):
        default_location = service.get_default_location()

    detail_urls = {listing.slug: url_for("main.listing_detail", slug=listing.slug)}

    map_data = build_map_html(
        [listing],
        property_service=service,
        default_location=default_location,
        detail_url_by_slug=detail_urls,
        highlighted_slug=listing.slug,
        height="500px",
    )

    return render_template(
        "listing_detail.html",
        listing=listing,
        map_head=map_data["head"],
        map_html=map_data["body"],
    )


@bp.route("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.route("/robots.txt")
def robots():
    return current_app.send_static_file("robots.txt")


@bp.route("/sitemap.xml")
def sitemap():
    """Generate dynamic sitemap with all property listings."""
    service = _property_service()
    all_properties = service.list_properties()

    # Build sitemap XML
    xml_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        '',
        '  <!-- Homepage -->',
        '  <url>',
        '    <loc>https://cm-rentals.com/</loc>',
        '    <changefreq>daily</changefreq>',
        '    <priority>1.0</priority>',
        '  </url>',
        '',
        '  <!-- Privacy Policy -->',
        '  <url>',
        '    <loc>https://cm-rentals.com/privacy</loc>',
        '    <changefreq>monthly</changefreq>',
        '    <priority>0.3</priority>',
        '  </url>',
        '',
        '  <!-- Property Listings -->',
    ]

    # Add all property listings
    for prop in all_properties:
        xml_lines.extend([
            '  <url>',
            f'    <loc>https://cm-rentals.com/listing/{prop.slug}</loc>',
            '    <changefreq>weekly</changefreq>',
            '    <priority>0.8</priority>',
            '  </url>',
        ])

    xml_lines.extend([
        '',
        '</urlset>',
    ])

    sitemap_xml = '\n'.join(xml_lines)

    return Response(sitemap_xml, mimetype='application/xml')


def _get_price_range(properties: Iterable[Property]) -> Tuple[int, int]:
    prices: List[int] = [
        prop.price for prop in properties if isinstance(prop.price, int)
    ]
    if not prices:
        return (0, 0)
    return (min(prices), max(prices))


def _parse_int(value: str | None) -> int | None:
    """Parse string to integer, returning None if invalid.

    Args:
        value: String value to parse

    Returns:
        Integer value or None if parsing fails
    """
    if value in (None, "", "None"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _validate_price(value: int | None, min_val: int, max_val: int) -> int | None:
    """Validate price is within acceptable range.

    Args:
        value: Price value to validate
        min_val: Minimum allowed price
        max_val: Maximum allowed price

    Returns:
        Validated price clamped to valid range, or None if value is None
    """
    if value is None:
        return None
    # Clamp to valid range
    return max(min_val, min(value, max_val))


def _validate_statuses(statuses: list[str], valid_options: set[str]) -> list[str]:
    """Filter out invalid status values.

    Args:
        statuses: List of status values to validate
        valid_options: Set of valid status options

    Returns:
        List containing only valid status values
    """
    return [s for s in statuses if s.lower() in {opt.lower() for opt in valid_options}]
