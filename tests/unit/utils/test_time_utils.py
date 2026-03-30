from datetime import datetime, timezone
from unittest.mock import patch

from app.utils.time_utils import now_utc, utc_now_iso


def test_utc_now_iso_uses_utc_clock() -> None:
    fixed = datetime(2026, 3, 5, 12, 0, 0, tzinfo=timezone.utc)
    with patch("app.utils.time_utils.now_utc", return_value=fixed):
        assert utc_now_iso() == "2026-03-05T12:00:00+00:00"


def test_now_utc_is_timezone_aware() -> None:
    assert now_utc().tzinfo is not None
