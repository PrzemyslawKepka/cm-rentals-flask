from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd
from dotenv import load_dotenv
from slugify import slugify
from supabase import Client, create_client

load_dotenv()


DEFAULT_SCHEMA = os.getenv("SUPABASE_SCHEMA", "public")
DEFAULT_DATA_TABLE = os.getenv("SUPABASE_PROPERTIES_TABLE", "properties_CM_pub")
DEFAULT_DEFAULT_LOCATION_TABLE = os.getenv(
    "SUPABASE_DEFAULT_LOCATION_TABLE", "default_location_CM_pub"
)
CACHE_TTL_SECONDS = int(os.getenv("PROPERTY_SERVICE_CACHE_TTL", "300"))


STATUS_LABELS = {
    0: "Full",
    1: "Free rooms",
    2: "TBD",
}
STATUS_COLORS = {0: "red", 1: "green", 2: "orange"}


@dataclass(slots=True)
class DefaultLocation:
    latitude: float
    longitude: float
    title: str = "Default location"
    description: str | None = None


@dataclass(slots=True)
class Property:
    id: Any
    title: str
    listing_url: str
    google_maps_url: str
    latitude: float
    longitude: float
    price: int
    description: str | None
    status_code: int | None
    status_label: str | None
    status_details: str | None
    image_url: str | None
    gallery_images: tuple[str, ...]
    contract_length: int | None
    has_a_desk: bool | None
    date_added: str | None
    slug: str


class PropertyService:
    def __init__(
        self,
        supabase_url: str | None = None,
        supabase_key: str | None = None,
        schema: str = DEFAULT_SCHEMA,
        data_table: str = DEFAULT_DATA_TABLE,
        default_location_table: str = DEFAULT_DEFAULT_LOCATION_TABLE,
    ) -> None:
        self.supabase_url = supabase_url or os.getenv("SUPABASE_URL")
        self.supabase_key = supabase_key or os.getenv("SUPABASE_KEY")
        if not self.supabase_url or not self.supabase_key:
            raise RuntimeError(
                "Supabase credentials are not configured. "
                "Set SUPABASE_URL and SUPABASE_KEY environment variables."
            )

        self.schema = schema
        self.data_table = data_table
        self.default_location_table = default_location_table
        self._client: Optional[Client] = None
        self._cache: Dict[str, tuple[float, Any]] = {}

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = create_client(self.supabase_url, self.supabase_key)
        return self._client

    def _get_cached(self, key: str) -> Any | None:
        cached = self._cache.get(key)
        if not cached:
            return None
        timestamp, value = cached
        if time.time() - timestamp > CACHE_TTL_SECONDS:
            self._cache.pop(key, None)
            return None
        return value

    def _set_cached(self, key: str, value: Any) -> None:
        self._cache[key] = (time.time(), value)

    def list_properties(self, *, refresh: bool = False) -> List[Property]:
        cache_key = "properties"
        if not refresh:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        response = self.client.table(self.data_table).select("*").execute()
        records = response.data or []
        properties = [self._build_property(row) for row in records]
        properties.sort(key=lambda prop: prop.title.lower())
        self._set_cached(cache_key, properties)
        return properties

    def get_property_by_slug(self, slug: str) -> Property | None:
        for prop in self.list_properties():
            if prop.slug == slug:
                return prop
        return None

    def get_default_location(self, *, refresh: bool = False) -> DefaultLocation | None:
        cache_key = "default_location"
        if not refresh:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        response = self.client.table(self.default_location_table).select("*").execute()
        records = response.data or []
        location = None
        if records:
            row = records[0]
            location = DefaultLocation(
                latitude=float(row.get("latitude", 0.0)),
                longitude=float(row.get("longitude", 0.0)),
                title=row.get("title", "Default location"),
                description=row.get("description"),
            )
        self._set_cached(cache_key, location)
        return location

    def filter_properties(
        self,
        *,
        min_price: int | None = None,
        max_price: int | None = None,
        statuses: Iterable[str] | None = None,
    ) -> List[Property]:
        properties = self.list_properties()
        filtered: List[Property] = []
        statuses_set = {status.lower() for status in statuses or []}

        for prop in properties:
            if min_price is not None and prop.price is not None and prop.price < min_price:
                continue
            if max_price is not None and prop.price is not None and prop.price > max_price:
                continue
            if statuses_set:
                label = (prop.status_label or "").lower()
                if label not in statuses_set:
                    continue
            filtered.append(prop)
        return filtered

    @staticmethod
    def status_color(status_code: int | None) -> str:
        return STATUS_COLORS.get(status_code, "blue")

    def _build_property(self, row: Dict[str, Any]) -> Property:
        status_code = self._coerce_status_code(row)
        status_label = STATUS_LABELS.get(status_code)

        gallery_images = self._extract_gallery(row)
        slug = self._build_slug(row)
        date_added = None
        if row.get("date_added"):
            try:
                date_added = pd.to_datetime(row["date_added"]).date().isoformat()
            except (TypeError, ValueError):
                date_added = str(row["date_added"])

        return Property(
            id=row.get("id"),
            title=row.get("title", "Untitled"),
            listing_url=row.get("listing_url", ""),
            google_maps_url=row.get("google_maps_url", ""),
            latitude=float(row.get("latitude") or 0.0),
            longitude=float(row.get("longitude") or 0.0),
            price=self._safe_int(row.get("price")),
            description=row.get("description"),
            status_code=status_code,
            status_label=status_label,
            status_details=row.get("mid_Sep_status"),
            image_url=row.get("image_url"),
            gallery_images=tuple(gallery_images),
            contract_length=self._safe_int(row.get("contract_length")),
            has_a_desk=self._safe_bool(row.get("has_a_desk")),
            date_added=date_added,
            slug=slug,
        )

    def _build_slug(self, row: Dict[str, Any]) -> str:
        base_title = row.get("slug") or row.get("title") or "listing"
        base_slug = slugify(base_title)
        identifier = row.get("slug_id") or row.get("id")
        if identifier is None:
            identifier = str(abs(hash(base_slug)) % 1_000_000)
        return f"{base_slug}-{identifier}"

    @staticmethod
    def _extract_gallery(row: Dict[str, Any]) -> List[str]:
        gallery_candidates = [
            row.get("image_gallery"),
            row.get("gallery_images"),
            row.get("additional_images"),
            row.get("images"),
        ]
        images: List[str] = []
        for candidate in gallery_candidates:
            if not candidate:
                continue
            if isinstance(candidate, list):
                images.extend([str(item) for item in candidate if item])
            elif isinstance(candidate, str):
                parts = [
                    part.strip()
                    for part in candidate.replace(";", ",").split(",")
                    if part.strip()
                ]
                images.extend(parts)
        # Remove duplicates while preserving order
        seen = set()
        deduped: List[str] = []
        for img in images:
            if img not in seen:
                deduped.append(img)
                seen.add(img)
        # Ensure the primary image is first if not already
        primary = row.get("image_url")
        if primary and primary not in deduped:
            deduped.insert(0, primary)
        return deduped or ([primary] if primary else [])

    @staticmethod
    def _safe_int(value: Any) -> Optional[int]:
        if value is None or value == "":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return None

    @staticmethod
    def _safe_bool(value: Any) -> Optional[bool]:
        if value is None:
            return None
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            lowered = value.lower()
            if lowered in {"true", "yes", "1"}:
                return True
            if lowered in {"false", "no", "0"}:
                return False
        return None

    @staticmethod
    def _coerce_status_code(row: Dict[str, Any]) -> Optional[int]:
        if "mid_Sep_flag" in row:
            try:
                return int(row["mid_Sep_flag"])
            except (TypeError, ValueError):
                pass
        status_label = row.get("status") or row.get("mid_Sep_status")
        if isinstance(status_label, str):
            lowered = status_label.strip().lower()
            for code, label in STATUS_LABELS.items():
                if label.lower() in lowered:
                    return code
        return None

