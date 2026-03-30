"""Time-related utilities."""

from datetime import datetime, timezone


def now_utc() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return current UTC timestamp as ISO 8601."""
    return now_utc().isoformat()
