from __future__ import annotations

from typing import Iterable, List, Tuple

from flask import (
    Blueprint,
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
    service = current_app.config.get("PROPERTY_SERVICE")
    if not service:
        raise RuntimeError("Property service is not configured on the Flask app.")
    return service


@bp.route("/")
def index():
    service = _property_service()
    all_properties = service.list_properties()

    price_min, price_max = _get_price_range(all_properties)
    default_location = service.get_default_location()

    query_min = _parse_int(request.args.get("price_min"))
    query_max = _parse_int(request.args.get("price_max"))
    selected_statuses = request.args.getlist("status")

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

    status_options = sorted(
        {prop.status_label for prop in all_properties if prop.status_label}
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


def _get_price_range(properties: Iterable[Property]) -> Tuple[int, int]:
    prices: List[int] = [prop.price for prop in properties if isinstance(prop.price, int)]
    if not prices:
        return (0, 0)
    return (min(prices), max(prices))


def _parse_int(value: str | None) -> int | None:
    if value in (None, "", "None"):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None

