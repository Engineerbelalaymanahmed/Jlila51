"""Shared time helpers used across the Jlila51 framework."""

from __future__ import annotations

import datetime as dt


def utcnow() -> dt.datetime:
    """Return the current time as a timezone-aware UTC datetime."""
    return dt.datetime.now(dt.UTC)


def parse_cert_timestamp(value: str) -> dt.datetime:
    """
    Parse the date format used by ssl.SSLSocket.getpeercert() for
    notBefore/notAfter, e.g. "Jun  4 12:00:00 2027 GMT". These values
    are always UTC, so the result is returned timezone-aware.
    """
    cleaned = value.replace(" GMT", "").strip()
    return dt.datetime.strptime(cleaned, "%b %d %H:%M:%S %Y").replace(tzinfo=dt.UTC)
