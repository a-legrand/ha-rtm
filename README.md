# RTM - Home Assistant Integration

Custom HACS integration to track public transit schedules for the **RTM** network (Régie des Transports Métropolitains - Aix-Marseille metropolitan area).

Supports bus, metro and tram lines.

## Features

- Fully configurable via the UI (no YAML)
- Pick your transport type, line, direction and stop
- Real-time next departures (when available)
- Automatic fallback to theoretical schedules
- Full daily theoretical timetable available as an attribute
- One sensor per monitored stop (you only add what you need)
- 60-second refresh interval

## Installation via HACS

1. In HACS, go to **...** menu then **Custom repositories**
2. Add this repository URL with category **Integration**
3. Install **RTM**
4. Restart Home Assistant

## Setup

**Settings** → **Integrations** → **Add integration** → **RTM**

The wizard guides you through 4 steps:

1. Transport type (Bus, Metro, Tram)
2. Line
3. Direction
4. Stop

Repeat for each stop you want to monitor.

## Sensor

Each configured stop creates a sensor whose state is the **number of minutes until the next departure**.

### Example

| | |
|---|---|
| **Name** | Bus 19 → Madrague d - Bowl du Prado |
| **State** | `3` (min) |
| **Icon** | `mdi:bus` / `mdi:subway` / `mdi:tram` |

### Attributes

| Attribute | Example | Description |
|---|---|---|
| `line` | `"19"` | Line number |
| `direction` | `"Madrague de Montredon"` | Full direction name |
| `stop_name` | `"Bowl du Prado"` | Stop name |
| `is_realtime` | `true` | Whether data is real-time or theoretical |
| `next_departure` | `"14:32"` | Next departure time |
| `next_destination` | `"Madrague de Montredon"` | Next departure destination |
| `next_departures` | `["14:32", "14:47", "15:02"]` | Up to 5 upcoming departures |
| `next_departures_minutes` | `[3, 18, 33]` | Same, in minutes |
| `theoric_schedule` | `["05:13", "05:44", ...]` | Full theoretical timetable for the day |
| `line_color` | `"#E2007A"` | Line color |

## Usage examples

### Dashboard card

```yaml
type: entities
entities:
  - entity: sensor.bus_19_madrague_d_bowl_du_prado
```

### Display theoretical timetable

```yaml
type: markdown
content: >
  **Today's schedule**
  {% for h in state_attr('sensor.bus_19_madrague_d_bowl_du_prado', 'theoric_schedule') %}
  {{ h }}{% if not loop.last %} · {% endif %}
  {% endfor %}
```

### Automation

```yaml
trigger:
  - platform: numeric_state
    entity_id: sensor.bus_19_madrague_d_bowl_du_prado
    below: 5
action:
  - service: notify.mobile_app
    data:
      message: "Bus 19 in {{ states('sensor.bus_19_madrague_d_bowl_du_prado') }} min!"
```

## API

This integration uses the public RTM API (`api.rtm.fr`). No API key required.
