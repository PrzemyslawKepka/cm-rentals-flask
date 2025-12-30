from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd
from slugify import slugify
from supabase import Client, create_client

from flask_app.constants import STATUS_COLORS, STATUS_LABELS

# Default configuration values (can be overridden via constructor)
DEFAULT_SCHEMA = "public"
DEFAULT_DATA_TABLE = "properties_CM_pub"
DEFAULT_DEFAULT_LOCATION_TABLE = "default_location_CM_pub"
DEFAULT_AVAILABILITY_TABLE = "availability_CM_pub"
DEFAULT_CACHE_TTL = 300  # 5 minutes
DEFAULT_AVAILABILITY_EXPIRATION_PERIOD = 6  # In months


@dataclass(slots=True)
class DefaultLocation:
    latitude: float
    longitude: float
    title: str = "Default location"
    description: str | None = None


@dataclass(slots=True)
class AvailabilityRecord:
    """Represents a single availability status record for a property."""

    avail_id: int
    listing_id: int
    avail_flag: int  # 0 = Full, 1 = Free rooms
    description: str | None
    created_at: str
    status_dte: str  # Date when this status became effective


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
    contract_length: int | None
    has_a_desk: bool | None
    date_added: str | None
    slug: str
    availability_records: List[
        AvailabilityRecord
    ]  # All availability records for this property


class PropertyService:
    """Service for managing property data from Supabase.

    Handles fetching, caching, and filtering property listings.
    Implements a simple time-based cache to reduce database calls.
    """

    def __init__(
        self,
        supabase_url: str | None = None,
        supabase_key: str | None = None,
        schema: str = DEFAULT_SCHEMA,
        data_table: str = DEFAULT_DATA_TABLE,
        default_location_table: str = DEFAULT_DEFAULT_LOCATION_TABLE,
        availability_table: str = DEFAULT_AVAILABILITY_TABLE,
        cache_ttl: int = DEFAULT_CACHE_TTL,
        availability_expiration_period: int = DEFAULT_AVAILABILITY_EXPIRATION_PERIOD,
    ) -> None:
        """Initialize the PropertyService.

        Args:
            supabase_url: Supabase project URL
            supabase_key: Supabase anonymous key
            schema: Database schema name
            data_table: Properties table name
            default_location_table: Default location table name
            availability_table: Availability records table name
            cache_ttl: Cache time-to-live in seconds
            availability_expiration_period: Period in months after which availability becomes TBD
        """
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        if not self.supabase_url or not self.supabase_key:
            raise RuntimeError(
                "Supabase credentials are not configured. "
                "Set SUPABASE_URL and SUPABASE_KEY environment variables or pass them to constructor."
            )

        self.schema = schema
        self.data_table = data_table
        self.default_location_table = default_location_table
        self.availability_table = availability_table
        self.cache_ttl = cache_ttl
        self.availability_expiration_period = availability_expiration_period
        self._client: Optional[Client] = None
        self._cache: Dict[str, tuple[float, Any]] = {}

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = create_client(self.supabase_url, self.supabase_key)
        return self._client

    def _get_cached(self, key: str) -> Any | None:
        """Get value from cache if not expired."""
        cached = self._cache.get(key)
        if not cached:
            return None
        timestamp, value = cached
        if time.time() - timestamp > self.cache_ttl:
            self._cache.pop(key, None)
            return None
        return value

    def _set_cached(self, key: str, value: Any) -> None:
        """Store value in cache with current timestamp."""
        self._cache[key] = (time.time(), value)

    def list_properties(self, *, refresh: bool = False) -> List[Property]:
        cache_key = "properties"
        if not refresh:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

        # Load properties
        response = self.client.table(self.data_table).select("*").execute()
        records = response.data or []

        # Load all availability records
        availability_records = self._load_availability_records()

        # Group availability records by listing_id
        availability_by_listing: Dict[int, List[AvailabilityRecord]] = {}
        for record in availability_records:
            listing_id = record.listing_id
            if listing_id not in availability_by_listing:
                availability_by_listing[listing_id] = []
            availability_by_listing[listing_id].append(record)

        # Build properties with their availability records
        properties = [
            self._build_property(row, availability_by_listing.get(row.get("id"), []))
            for row in records
        ]
        properties.sort(key=lambda prop: prop.title.lower())
        self._set_cached(cache_key, properties)
        return properties

    def _load_availability_records(self) -> List[AvailabilityRecord]:
        """Load all availability records from the database."""
        cache_key = "availability_records"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        response = self.client.table(self.availability_table).select("*").execute()
        records = response.data or []

        availability_records = []
        for row in records:
            try:
                record = AvailabilityRecord(
                    avail_id=row.get("avail_id"),
                    listing_id=row.get("listing_id"),
                    avail_flag=int(row.get("avail_flag", 0)),
                    description=row.get("description"),
                    created_at=row.get("created_at", ""),
                    status_dte=row.get("status_dte", ""),
                )
                availability_records.append(record)
            except (TypeError, ValueError):
                # Skip invalid records
                continue

        self._set_cached(cache_key, availability_records)
        return availability_records

    def get_property_by_slug(self, slug: str) -> Property | None:
        """Get a property by slug.

        Uses per-property caching to avoid iterating through all properties
        on every lookup.

        Args:
            slug: The property slug to search for

        Returns:
            Property object if found, None otherwise
        """
        # Check per-property cache first
        cache_key = f"property_{slug}"
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        # Fall back to searching all properties
        for prop in self.list_properties():
            if prop.slug == slug:
                # Cache individual property for faster future lookups
                self._set_cached(cache_key, prop)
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
            if (
                min_price is not None
                and prop.price is not None
                and prop.price < min_price
            ):
                continue
            if (
                max_price is not None
                and prop.price is not None
                and prop.price > max_price
            ):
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

    def _build_property(
        self, row: Dict[str, Any], availability_records: List[AvailabilityRecord]
    ) -> Property:
        """Build a Property object from a database row and its availability records.

        Status determination logic:
        - If no availability records exist → status_code = 2 (TBD)
        - If availability records exist → use the most recent one (by status_dte)
        - If the most recent record is older than expiration period → status_code = 2 (TBD)
        - avail_flag maps directly to status_code: 0 = Full, 1 = Free rooms
        """
        # Sort availability records by status_dte (most recent first)
        sorted_records = sorted(
            availability_records, key=lambda r: r.status_dte, reverse=True
        )

        # Determine status from availability records
        if sorted_records:
            # Use the most recent record
            most_recent = sorted_records[0]

            # Check if the availability has expired
            if self._is_availability_expired(most_recent.status_dte):
                # Availability is too old, mark as TBD
                status_code = 2
                status_details = None
            else:
                # Use the availability status from the record
                status_code = most_recent.avail_flag
                status_details = most_recent.description
        else:
            # No availability records = TBD status
            status_code = 2
            status_details = None

        status_label = STATUS_LABELS.get(status_code)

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
            status_details=status_details,
            image_url=row.get("image_url"),
            contract_length=self._safe_int(row.get("contract_length")),
            has_a_desk=self._safe_bool(row.get("has_a_desk")),
            date_added=date_added,
            slug=slug,
            availability_records=sorted_records,  # Store all records sorted by date
        )

    def _build_slug(self, row: Dict[str, Any]) -> str:
        base_title = row.get("slug") or row.get("title") or "listing"
        base_slug = slugify(base_title)
        return base_slug

    def _is_availability_expired(self, status_dte: str) -> bool:
        """Check if an availability status has expired.

        Args:
            status_dte: The status date as a string (e.g., "2025-09-17")

        Returns:
            True if the status is older than the expiration period, False otherwise
        """
        try:
            # Parse the status date
            status_date = datetime.strptime(status_dte, "%Y-%m-%d").date()

            # Get current date
            current_date = datetime.now().date()

            # Calculate the difference in days
            days_diff = (current_date - status_date).days

            # Convert expiration period from months to approximate days
            # Using 30.44 days per month as an average (365.25 / 12)
            expiration_days = self.availability_expiration_period * 30.44

            # Return True if expired
            return days_diff > expiration_days
        except (ValueError, TypeError):
            # If we can't parse the date, consider it expired for safety
            return True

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
