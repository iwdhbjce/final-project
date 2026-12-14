"""Utilities for normalizing dates read from SQLite/pandas values."""

import datetime as dt


def parse_iso_date(value):
    """Return a ``date`` for ISO strings and Python date values, else None.

    SQLite/pandas can return a date column as either strings or date-like
    Python objects.  Normalize both forms so the dashboard does not depend on
    the inferred dtype chosen by a particular pandas version.
    """
    if value is None:
        return None
    # pandas.NaT compares unequal to itself; handle it before datetime because
    # it is datetime-like and its .date() result is still NaT.
    try:
        if bool(value != value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    if not isinstance(value, str):
        return None

    value = value.strip()
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value[:10])
    except ValueError:
        return None


def deadline_sort_group(value, today):
    """Group deadlines as upcoming first, unspecified next, expired last."""
    deadline = parse_iso_date(value)
    if deadline is None:
        return 1
    return 0 if deadline >= today else 2


def publication_date_label(published, extracted_at):
    """Describe publication dates without presenting the snapshot fallback as fact."""
    if not isinstance(published, str) or not published.strip():
        return "发布日期未注明"
    published = published.strip()
    if isinstance(extracted_at, str) and published == extracted_at.strip():
        return f"日期 {published}（与快照采集日相同，未单独核实）"
    return f"发布日期 {published}"
