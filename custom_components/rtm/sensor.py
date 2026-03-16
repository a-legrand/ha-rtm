"""Sensor platform for RTM."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_DIRECTION_NAME,
    CONF_LINE_CODE,
    CONF_LINE_COLOR,
    CONF_LINE_TYPE,
    CONF_STOP_NAME,
    CONF_VEHICLE_TYPE,
    DOMAIN,
    LINE_TYPES,
    VEHICLE_ICONS,
)
from .coordinator import RTMDataCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up RTM sensors from a config entry."""
    coordinator = RTMDataCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    async_add_entities([RTMDepartureSensor(coordinator, entry)])


class RTMDepartureSensor(CoordinatorEntity[RTMDataCoordinator], SensorEntity):
    """Sensor showing next departure time for a monitored RTM stop."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: RTMDataCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._entry = entry
        config = entry.data

        self._line_code = config[CONF_LINE_CODE]
        self._stop_name = config[CONF_STOP_NAME]
        self._direction = config[CONF_DIRECTION_NAME]
        # Extract terminus: "Origin -> Destination" or just "Destination"
        parts = self._direction.split("->")
        self._terminus = parts[-1].strip()
        self._line_type = config[CONF_LINE_TYPE]
        self._vehicle_type = config.get(CONF_VEHICLE_TYPE, self._line_type)
        self._line_color = config.get(CONF_LINE_COLOR, "")

        self._attr_unique_id = entry.entry_id
        vehicle_label = LINE_TYPES.get(self._line_type, self._line_type)
        terminus_short = self._terminus[:10].rstrip()
        self._attr_name = f"{vehicle_label} {self._line_code} → {terminus_short} - {self._stop_name}"
        self._attr_icon = VEHICLE_ICONS.get(self._line_type, "mdi:bus")
        self._attr_native_unit_of_measurement = "min"

    @property
    def native_value(self) -> int | None:
        """Return minutes until next departure."""
        if not self.coordinator.data:
            return None

        departures = self.coordinator.data.get("next_departures", [])
        now_minutes = self.coordinator.data.get("now_minutes", 0)

        if not departures:
            return None

        next_dep = departures[0]
        return max(0, next_dep["minutes"] - now_minutes)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        if not self.coordinator.data:
            return {}

        data = self.coordinator.data
        departures = data.get("next_departures", [])
        now_minutes = data.get("now_minutes", 0)

        next_times = [d["time"] for d in departures[:5]]
        next_minutes = [max(0, d["minutes"] - now_minutes) for d in departures[:5]]

        attrs = {
            "line": self._line_code,
            "direction": self._direction,
            "stop_name": self._stop_name,
            "is_realtime": data.get("is_realtime", False),
            "next_departure": next_times[0] if next_times else None,
            "next_destination": departures[0].get("destination", "") if departures else None,
            "next_departures": next_times,
            "next_departures_minutes": next_minutes,
            "theoric_schedule": data.get("theoric_schedule", []),
        }

        if self._line_color:
            attrs["line_color"] = self._line_color

        return attrs
