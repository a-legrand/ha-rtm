"""Constants for the RTM integration."""

DOMAIN = "rtm"

CONF_LINE_TYPE = "line_type"
CONF_LINE_ID = "line_id"
CONF_LINE_CODE = "line_code"
CONF_LINE_NAME = "line_name"
CONF_DIRECTION_ID = "direction_id"
CONF_DIRECTION_NAME = "direction_name"
CONF_DIRECTION_REF = "direction_ref"
CONF_DIRECTION_REFNETEX = "direction_refnetex"
CONF_STOP_NAME = "stop_name"
CONF_STOP_REF = "stop_ref"
CONF_VEHICLE_TYPE = "vehicle_type"
CONF_LINE_COLOR = "line_color"

DEFAULT_SCAN_INTERVAL = 60

LINE_TYPES = {
    "bus": "Bus",
    "metro": "Métro",
    "tram": "Tramway",
}

VEHICLE_ICONS = {
    "bus": "mdi:bus",
    "metro": "mdi:subway",
    "tram": "mdi:tram",
}
