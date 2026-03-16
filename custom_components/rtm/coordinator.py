"""DataUpdateCoordinator for RTM."""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_DIRECTION_REF,
    CONF_LINE_ID,
    CONF_STOP_REF,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class RTMDataCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to fetch RTM schedule data."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from RTM API."""
        try:
            return await self.hass.async_add_executor_job(self._fetch_data)
        except Exception as err:
            raise UpdateFailed(f"Error fetching RTM data: {err}") from err

    def _fetch_data(self) -> dict[str, Any]:
        """Fetch realtime and theoric schedule data (runs in executor)."""
        from . import api

        config = self.entry.data
        line_id = config[CONF_LINE_ID]
        direction_ref = config[CONF_DIRECTION_REF]
        stop_ref = config[CONF_STOP_REF]

        # --- Realtime schedule ---
        realtime_departures = []
        is_realtime = False

        try:
            realtime_departures = api.get_realtime_schedule(
                line_id=line_id,
                direction_ref=direction_ref,
                stop_ref=stop_ref,
            )
            if realtime_departures:
                is_realtime = any(d["is_realtime"] for d in realtime_departures)
        except Exception:
            _LOGGER.debug("Realtime fetch failed, falling back to theoric", exc_info=True)

        # --- Theoric schedule ---
        theoric_departures = []
        try:
            theoric_departures = api.get_theoric_schedule(
                line_id=line_id,
                direction_ref=direction_ref,
                stop_ref=stop_ref,
            )
        except Exception:
            _LOGGER.debug("Theoric fetch failed", exc_info=True)

        # Use realtime if available, otherwise next theoric departures
        now_minutes = time.localtime().tm_hour * 60 + time.localtime().tm_min

        if realtime_departures:
            next_departures = realtime_departures
        else:
            next_departures = [
                d for d in theoric_departures if d["minutes"] >= now_minutes
            ]

        # Full theoric schedule for the day
        all_theoric = [d["time"] for d in theoric_departures]

        return {
            "next_departures": next_departures,
            "is_realtime": is_realtime,
            "theoric_schedule": all_theoric,
            "now_minutes": now_minutes,
        }
