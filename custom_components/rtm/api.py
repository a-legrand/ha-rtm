"""API client for RTM (Régie des Transports Métropolitains)."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import requests

from .const import LINE_TYPES

_LOGGER = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

BASE_URL = "https://api.rtm.fr/front"
REQUEST_TIMEOUT = 10


def get_lines(line_type: str = "all") -> dict[str, dict]:
    """Fetch all lines of a given type (bus/metro/tram/all)."""
    types = list(LINE_TYPES) if line_type == "all" else [line_type]
    result = {}
    for t in types:
        url = f"{BASE_URL}/getLines/{t}"
        response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        result[t] = json.loads(response.text)["data"]
    return result


def get_routes(line_id: str) -> list[dict[str, Any]]:
    """Fetch directions/routes for a given line."""
    url = f"{BASE_URL}/getRoutes/{line_id}"
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    return list(json.loads(response.text)["data"].values())


def get_stops(direction_refnetex: str) -> list[dict[str, Any]]:
    """Fetch stops for a given direction."""
    url = f"{BASE_URL}/getStations/{direction_refnetex}"
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    return json.loads(response.text)["data"]


def get_realtime_schedule(
    line_id: str, direction_ref: str, stop_ref: str
) -> list[dict[str, Any]]:
    """Fetch realtime departures for a stop."""
    url = (
        f"{BASE_URL}/getReelTime"
        f"?lineRef={line_id}"
        f"&direction={direction_ref}"
        f"&pointRef={stop_ref}"
    )
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    body = json.loads(response.text)

    if body.get("returnCode") != 200:
        return []

    departures = []
    for d in body.get("data", {}).get("temps_reel", []):
        dep_info = d.get("DepartureTime", {})
        hour_str = dep_info.get("Hour", "")
        monitored = dep_info.get("Monitored", False)
        is_realtime = d.get("ReelHour", False)

        if not hour_str:
            continue

        try:
            t = time.strptime(hour_str, "%H:%M:%S")
        except ValueError:
            try:
                t = time.strptime(hour_str, "%H:%M")
            except ValueError:
                continue

        departures.append(
            {
                "time": f"{t.tm_hour:02d}:{t.tm_min:02d}",
                "minutes": t.tm_hour * 60 + t.tm_min,
                "is_realtime": is_realtime and monitored,
                "destination": d.get("DestinationName", ""),
            }
        )

    departures.sort(key=lambda x: x["minutes"])
    return departures


def get_theoric_schedule(
    line_id: str, direction_ref: str, stop_ref: str, date: str | None = None
) -> list[dict[str, Any]]:
    """Fetch theoretical schedule for a stop on a given date."""
    if date is None:
        date = time.strftime("%Y-%m-%d", time.localtime())

    url = (
        f"{BASE_URL}/getTheoricalTime"
        f"?lineRef={line_id}"
        f"&direction={direction_ref}"
        f"&pointRef={stop_ref}"
        f"&date={date}"
    )
    response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    body = json.loads(response.text)

    if body.get("returnCode") != 200:
        return []

    departures = []
    for d in body.get("data", []):
        dep_time = d.get("DepartureTime", "")
        if not dep_time:
            continue

        # Format: "05:13:31+01:00" — extract HH:MM
        try:
            time_part = dep_time.split("+")[0].split("-")[0]
            t = time.strptime(time_part, "%H:%M:%S")
            departures.append(
                {
                    "time": f"{t.tm_hour:02d}:{t.tm_min:02d}",
                    "minutes": t.tm_hour * 60 + t.tm_min,
                }
            )
        except ValueError:
            continue

    return departures
