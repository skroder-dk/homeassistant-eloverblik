"""Helpers for reading Eloverblik's metering data without Home Assistant imports.

Kept separate from __init__.py so the parsing rules can be tested on their own.
"""
from datetime import datetime

# Eloverblik can return a day before all its hours are measured: the missing
# hours come with quality A02 ("not available") or A05 ("incomplete").
INCOMPLETE_QUALITIES = ("A02", "A05")


def incomplete_hours_by_day(json_response) -> dict:
    """Map each day's end time to how many hours it actually measured.

    The key is the same tz-aware datetime that pyeloverblik uses as the key in
    its parsed result, so the two can be looked up together.
    """
    measured = {}
    try:
        time_series = json_response["result"][0]["MyEnergyData_MarketDocument"]["TimeSeries"][0]
        for period in time_series.get("Period") or []:
            points = period.get("Point") or []
            end = datetime.strptime(period["timeInterval"]["end"], "%Y-%m-%dT%H:%M:%S%z")
            first_missing = len(points)
            for position, point in enumerate(points):
                if point.get("out_Quantity.quality") in INCOMPLETE_QUALITIES:
                    first_missing = position
                    break
            measured[end] = first_missing
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return {}
    return measured


def cut_at_last_measured_hour(day, hours):
    """Cut a parsed day down to the hours that were actually measured.

    Keeps the placeholder zeros of unmeasured hours out of the totals and out of
    the hourly sensors. Returns the number of hours left, or None when the day
    was already complete or the data cannot be cut.
    """
    data = getattr(day, "_metering_data", None)
    if hours is None or data is None or hours >= len(data):
        return None
    day._metering_data = data[:hours]
    return hours
