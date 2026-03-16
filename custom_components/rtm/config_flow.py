"""Config flow for RTM integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.data_entry_flow import FlowResult

from .const import (
    CONF_DIRECTION_ID,
    CONF_DIRECTION_NAME,
    CONF_DIRECTION_REF,
    CONF_DIRECTION_REFNETEX,
    CONF_LINE_CODE,
    CONF_LINE_COLOR,
    CONF_LINE_ID,
    CONF_LINE_NAME,
    CONF_LINE_TYPE,
    CONF_STOP_NAME,
    CONF_STOP_REF,
    CONF_VEHICLE_TYPE,
    DOMAIN,
    LINE_TYPES,
)

_LOGGER = logging.getLogger(__name__)


class RTMConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for RTM."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._line_type: str | None = None
        self._lines_data: dict = {}
        self._selected_line: dict | None = None
        self._routes_data: list = []
        self._selected_route: dict | None = None
        self._stops_data: list = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 1: Choose line type (bus/metro/tram)."""
        if user_input is not None:
            self._line_type = user_input[CONF_LINE_TYPE]
            return await self.async_step_line()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LINE_TYPE): vol.In(LINE_TYPES),
                }
            ),
        )

    async def async_step_line(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 2: Choose line."""
        errors = {}

        if user_input is not None:
            line_key = user_input[CONF_LINE_ID]
            self._selected_line = self._lines_data[line_key]
            return await self.async_step_direction()

        try:
            self._lines_data = await self._fetch_lines()
        except Exception:
            _LOGGER.exception("Error fetching lines")
            errors["base"] = "cannot_connect"
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema(
                    {vol.Required(CONF_LINE_TYPE): vol.In(LINE_TYPES)}
                ),
                errors=errors,
            )

        lines_options = {
            key: f"{data['PublicCode']} - {data['name']}"
            for key, data in self._lines_data.items()
        }

        return self.async_show_form(
            step_id="line",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LINE_ID): vol.In(lines_options),
                }
            ),
        )

    async def async_step_direction(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 3: Choose direction."""
        errors = {}

        if user_input is not None:
            idx = int(user_input[CONF_DIRECTION_ID])
            self._selected_route = self._routes_data[idx]
            return await self.async_step_stop()

        try:
            self._routes_data = await self._fetch_routes()
        except Exception:
            _LOGGER.exception("Error fetching routes")
            errors["base"] = "cannot_connect"
            return self.async_show_form(
                step_id="line",
                data_schema=vol.Schema(
                    {vol.Required(CONF_LINE_ID): vol.In({})}
                ),
                errors=errors,
            )

        direction_options = {
            str(i): route["DirectionStations"]
            for i, route in enumerate(self._routes_data)
        }

        return self.async_show_form(
            step_id="direction",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DIRECTION_ID): vol.In(direction_options),
                }
            ),
        )

    async def async_step_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Step 4: Choose stop."""
        errors = {}

        if user_input is not None:
            idx = int(user_input[CONF_STOP_REF])
            selected_stop = self._stops_data[idx]
            return await self._create_entry(selected_stop)

        try:
            self._stops_data = await self._fetch_stops()
        except Exception:
            _LOGGER.exception("Error fetching stops")
            errors["base"] = "cannot_connect"
            return self.async_show_form(
                step_id="direction",
                data_schema=vol.Schema(
                    {vol.Required(CONF_DIRECTION_ID): vol.In({})}
                ),
                errors=errors,
            )

        stop_options = {
            str(i): stop["Name"] for i, stop in enumerate(self._stops_data)
        }

        return self.async_show_form(
            step_id="stop",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_STOP_REF): vol.In(stop_options),
                }
            ),
        )

    async def _create_entry(self, stop: dict) -> FlowResult:
        """Create the config entry."""
        line = self._selected_line
        route = self._selected_route
        title = f"RTM {line['PublicCode']} - {stop['Name']}"

        unique_id = f"{line['id']}_{route['id']}_{stop['StopRef']}"
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=title,
            data={
                CONF_LINE_TYPE: self._line_type,
                CONF_LINE_ID: line["id"],
                CONF_LINE_CODE: line["PublicCode"],
                CONF_LINE_NAME: line["name"],
                CONF_VEHICLE_TYPE: line.get("VehicleType", self._line_type),
                CONF_LINE_COLOR: line.get("color", ""),
                CONF_DIRECTION_ID: route["id"],
                CONF_DIRECTION_NAME: route["DirectionStations"],
                CONF_DIRECTION_REF: route["DirectionRef"],
                CONF_DIRECTION_REFNETEX: route["refNEtex"],
                CONF_STOP_NAME: stop["Name"],
                CONF_STOP_REF: stop["StopRef"],
            },
        )

    async def _fetch_lines(self) -> dict:
        """Fetch lines from RTM API."""
        from . import api

        data = await self.hass.async_add_executor_job(
            api.get_lines, self._line_type
        )
        return data.get(self._line_type, {})

    async def _fetch_routes(self) -> list:
        """Fetch routes/directions for the selected line."""
        from . import api

        line_id = self._selected_line["id"]
        return await self.hass.async_add_executor_job(api.get_routes, line_id)

    async def _fetch_stops(self) -> list:
        """Fetch stops for the selected route."""
        from . import api

        ref_netex = self._selected_route["refNEtex"]
        return await self.hass.async_add_executor_job(api.get_stops, ref_netex)
