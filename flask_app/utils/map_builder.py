from __future__ import annotations

import re
from typing import Iterable, Optional

import folium

from flask_app.constants import DEFAULT_LATITUDE, DEFAULT_LONGITUDE, DEFAULT_MAP_ZOOM
from flask_app.services.properties import DefaultLocation, Property, PropertyService


def build_map_html(
    properties: Iterable[Property],
    *,
    property_service: PropertyService,
    default_location: DefaultLocation | None,
    detail_url_by_slug: dict[str, str],
    highlighted_slug: str | None = None,
    width: str = "100%",
    height: str = "600px",
) -> dict[str, str]:
    """Build Folium map and extract HTML components.

    Generates an interactive Folium map with property markers and extracts
    the necessary HTML/CSS/JS components to embed in a Flask template.

    Args:
        properties: Properties to display on the map
        property_service: Service for accessing property data and utilities
        default_location: Optional default location to mark on map
        detail_url_by_slug: Mapping of property slugs to their detail page URLs
        highlighted_slug: Optional slug of property to highlight with special icon
        width: Map width (CSS dimension)
        height: Map height (CSS dimension)

    Returns:
        Dictionary with 'head' (CSS/JS to inject in <head>) and 'body' (map HTML/scripts)
    """
    properties = list(properties)
    if properties:
        center_lat = sum(prop.latitude for prop in properties) / len(properties)
        center_lon = sum(prop.longitude for prop in properties) / len(properties)
    elif default_location is not None:
        center_lat = default_location.latitude
        center_lon = default_location.longitude
    else:
        center_lat, center_lon = DEFAULT_LATITUDE, DEFAULT_LONGITUDE

    fmap = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=DEFAULT_MAP_ZOOM,
        control_scale=True,
    )

    if default_location:
        folium.Marker(
            location=[default_location.latitude, default_location.longitude],
            popup=default_location.title,
            tooltip=default_location.description or default_location.title,
            icon=folium.Icon(color="purple", icon="star"),
        ).add_to(fmap)

    for prop in properties:
        popup_html = _build_popup_html(prop, detail_url_by_slug.get(prop.slug))
        tooltip_html = (
            f"{prop.title} — {prop.price:,} THB" if prop.price else prop.title
        )
        marker_color = property_service.status_color(prop.status_code)

        if highlighted_slug and prop.slug == highlighted_slug:
            icon = folium.Icon(color=marker_color, icon="info-sign")
        else:
            icon = folium.Icon(color=marker_color, icon="home")

        folium.Marker(
            location=[prop.latitude, prop.longitude],
            popup=folium.Popup(popup_html, max_width=360),
            tooltip=tooltip_html,
            icon=icon,
        ).add_to(fmap)

    # Set map dimensions
    fmap.get_root().width = width
    fmap.get_root().height = height

    # Get the full HTML
    full_html = fmap.get_root().render()

    # Extract head content (CSS and JS links) - needed for Leaflet, jQuery, Bootstrap
    head_match = re.search(r"<head>(.*?)</head>", full_html, re.DOTALL)
    head_content = head_match.group(1) if head_match else ""

    # Inject additional CSS to force map containment and override Folium's positioning
    # Using aggressive !important rules to override any inline styles from Folium
    containment_css = f"""
    <style>
        .map-embed {{
            position: relative !important;
            display: block !important;
            width: 100% !important;
            height: {height} !important;
            max-height: {height} !important;
            overflow: hidden !important;
            contain: layout size !important;
        }}
        .map-embed > div {{
            position: relative !important;
            width: 100% !important;
            height: 100% !important;
        }}
        .map-embed .folium-map {{
            width: 100% !important;
            height: 100% !important;
            max-height: {height} !important;
        }}
        .map-embed .leaflet-container {{
            width: 100% !important;
            height: 100% !important;
            max-height: {height} !important;
        }}
        .map-section {{
            position: relative !important;
            display: block !important;
        }}

        /* Mobile responsive: reduce map height */
        @media (max-width: 960px) {{
            .map-embed {{
                height: 400px !important;
                max-height: 400px !important;
            }}
            .map-embed .folium-map {{
                max-height: 400px !important;
            }}
            .map-embed .leaflet-container {{
                max-height: 400px !important;
            }}
        }}
    </style>
    """
    head_content += containment_css

    # Extract body content (map div) and scripts that come after </body>
    # Folium puts initialization scripts after </body>, so we need to get both
    body_match = re.search(r"<body>(.*?)</body>", full_html, re.DOTALL)
    body_div = body_match.group(1) if body_match else ""

    # Get everything after </body> which contains the initialization scripts
    # But stop before </html> if it exists
    body_end_pos = full_html.find("</body>")
    if body_end_pos != -1:
        html_end_pos = full_html.find("</html>", body_end_pos)
        if html_end_pos != -1:
            # Get content between </body> and </html>
            scripts_after_body = full_html[body_end_pos + 7 : html_end_pos]
        else:
            # No </html> tag, get everything after </body>
            scripts_after_body = full_html[body_end_pos + 7 :]
    else:
        scripts_after_body = ""

    # Combine body div and scripts
    body_content = body_div + scripts_after_body

    # Return both: head content (to inject in template head) and body content (to embed)
    return {"head": head_content, "body": body_content}


def _build_popup_html(prop: Property, detail_url: Optional[str]) -> str:
    image_html = ""
    if prop.image_url:
        image_html = f'<img src="{prop.image_url}" alt="{prop.title}" style="width:180px;height:auto;border-radius:8px;margin-top:8px;">'

    detail_button = ""
    if detail_url:
        detail_button = f"""
        <div style="margin-top:12px;">
            <a href="{detail_url}" style="display:inline-block;padding:8px 12px;background:#2563eb;color:#fff;text-decoration:none;border-radius:6px;font-weight:600;">
                See details
            </a>
        </div>
        """

    price_line = ""
    if prop.price is not None:
        price_line = f"<strong>Monthly price:</strong> {prop.price:,} THB<br>"

    status_line = ""
    if prop.status_label:
        status_details = f" — {prop.status_details}" if prop.status_details else ""
        status_line = (
            f"<strong>Status:</strong> {prop.status_label}{status_details}<br>"
        )

    description_line = ""
    if prop.description:
        description_line = f"<em>{prop.description}</em><br>"

    links = [
        f'<a href="{prop.listing_url}" target="_blank">Website</a>'
        if prop.listing_url
        else "",
        f'<a href="{prop.google_maps_url}" target="_blank">Google Maps</a>'
        if prop.google_maps_url
        else "",
    ]
    links_html = " | ".join(link for link in links if link)
    if links_html:
        links_html = f"<div style='margin-top:8px;'>{links_html}</div>"

    return f"""
    <div style="font-size:14px; line-height:1.5;">
        <strong>{prop.title}</strong><br>
        {price_line}
        {status_line}
        {description_line}
        {links_html}
        {image_html}
        {detail_button}
    </div>
    """
