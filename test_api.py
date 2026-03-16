#!/usr/bin/env python3
"""Test script for RTM API endpoints.

Walks through the full chain: lines -> routes -> stops -> schedules
using Bus line 9 as example.
"""

import importlib.util
import sys
import time

# Load api.py directly to avoid importing the HA integration __init__.py
spec = importlib.util.spec_from_file_location(
    "rtm.api", "custom_components/rtm/api.py"
)
# api.py imports from .const, so we need to load const first
const_spec = importlib.util.spec_from_file_location(
    "rtm.const", "custom_components/rtm/const.py"
)
const_module = importlib.util.module_from_spec(const_spec)
sys.modules["rtm.const"] = const_module
const_spec.loader.exec_module(const_module)

api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


def main():
    print("Test des endpoints API RTM")
    print(f"Date: {time.strftime('%Y-%m-%d %H:%M')}")
    print()

    # 1. Lignes
    print("=" * 60)
    print("1. get_lines('bus')")
    print("=" * 60)
    lines = api.get_lines("bus")
    bus_lines = lines.get("bus", {})
    print(f"   Nombre de lignes bus: {len(bus_lines)}")

    line_9 = None
    for key, line in bus_lines.items():
        if line.get("PublicCode") == "19":
            line_9 = line
            print(f"   Ligne 19 trouvée: {line['name']}")
            print(f"     id: {line['id']}")
            break

    if not line_9:
        print("   STOP: Ligne 19 non trouvée")
        sys.exit(1)
    print()

    # 2. Directions
    print("=" * 60)
    print("2. get_routes()")
    print("=" * 60)
    routes = api.get_routes(line_9["id"])
    print(f"   Nombre de directions: {len(routes)}")
    for i, route in enumerate(routes):
        print(f"   [{i}] {route.get('DirectionStations')}")
        print(f"       DirectionRef: {route.get('DirectionRef')}")
        print(f"       refNEtex: {route.get('refNEtex')}")

    route = routes[0]
    print()

    # 3. Arrêts
    print("=" * 60)
    print("3. get_stops()")
    print("=" * 60)
    stops = api.get_stops(route["refNEtex"])
    print(f"   Nombre d'arrêts: {len(stops)}")

    target_stop = None
    for i, stop in enumerate(stops):
        name = stop.get("Name", "")
        marker = ""
        if "bowl" in name.lower():
            target_stop = stop
            marker = " <-- CIBLE"
        if i < 5 or marker:
            print(f"   [{i}] {name} (StopRef: {stop.get('StopRef')}){marker}")

    if not target_stop:
        target_stop = stops[0]
        print(f"   (Cible non trouvée, utilisation de: {target_stop.get('Name')})")
    print()

    # 4. Temps réel
    print("=" * 60)
    print("4. get_realtime_schedule()")
    print("=" * 60)
    realtime = api.get_realtime_schedule(
        line_id=line_9["id"],
        direction_ref=route["DirectionRef"],
        stop_ref=target_stop["StopRef"],
    )
    print(f"   Nombre de départs: {len(realtime)}")
    for d in realtime[:10]:
        status = "REALTIME" if d["is_realtime"] else "THEORIQUE"
        print(f"   {d['time']} → {d['destination']} [{status}]")
    print()

    # 5. Horaires théoriques
    print("=" * 60)
    print("5. get_theoric_schedule()")
    print("=" * 60)
    theoric = api.get_theoric_schedule(
        line_id=line_9["id"],
        direction_ref=route["DirectionRef"],
        stop_ref=target_stop["StopRef"],
    )
    print(f"   Nombre d'horaires: {len(theoric)}")
    for d in theoric[:5]:
        print(f"   {d['time']}")
    if len(theoric) > 5:
        print(f"   ... et {len(theoric) - 5} de plus")
    print()

    print("=" * 60)
    print("DONE - Tous les endpoints OK")
    print("=" * 60)


if __name__ == "__main__":
    main()
