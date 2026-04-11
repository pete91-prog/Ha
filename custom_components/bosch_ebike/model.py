"""Pure data helpers for Bosch eBike Flow payloads."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import parse_qs, urlparse


def build_bike_name(bike: dict[str, Any]) -> str:
    """Build a human-readable bike name from Bosch profile data."""
    attrs = _mapping(bike.get("attributes"))
    brand_name = attrs.get("brandName") or "eBike"
    drive_unit = _mapping(attrs.get("driveUnit"))
    drive_unit_name = drive_unit.get("productName")
    frame_number = attrs.get("frameNumber")

    if isinstance(drive_unit_name, str) and drive_unit_name:
        return f"{brand_name} ({drive_unit_name})"

    if isinstance(frame_number, str) and len(frame_number) >= 4:
        return f"{brand_name} (...{frame_number[-4:]})"

    return brand_name


def extract_authorization_code(raw_input: str) -> str | None:
    """Extract the Bosch OAuth code from a pasted code or redirect URL."""
    cleaned = raw_input.strip()
    if not cleaned:
        return None

    if "code=" not in cleaned:
        return cleaned

    parsed = urlparse(cleaned)
    query = parse_qs(parsed.query)
    codes = query.get("code") or []
    if not codes:
        return None

    code = codes[0].strip()
    return code or None


def parse_timestamp(value: str | None) -> datetime | None:
    """Parse Bosch timestamps into timezone-aware datetimes."""
    if not value or not isinstance(value, str):
        return None

    normalized = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def combine_bike_data(
    profile_data: dict[str, Any] | None,
    soc_data: dict[str, Any] | None,
) -> dict[str, Any]:
    """Combine Bosch profile and live state-of-charge payloads."""
    profile_root = _mapping(profile_data)
    profile_item = _mapping(profile_root.get("data"))
    attrs = _mapping(profile_item.get("attributes"))

    batteries = attrs.get("batteries")
    battery = (
        batteries[0]
        if isinstance(batteries, list) and batteries and isinstance(batteries[0], dict)
        else {}
    )

    drive_unit = _mapping(attrs.get("driveUnit"))
    connected_module = _mapping(attrs.get("connectedModule"))
    remote_control = _mapping(attrs.get("remoteControl"))
    live = _mapping(soc_data)
    charge_cycles = _mapping(battery.get("numberOfFullChargeCycles"))

    reachable_ranges = _normalize_reachable_ranges(live.get("reachableRange"))
    if not reachable_ranges:
        reachable_ranges = _ranges_from_drive_unit(drive_unit)

    total_distance_m = _coalesce(live.get("odometer"), drive_unit.get("totalDistanceTraveled"))
    total_distance_km = round(total_distance_m / 1000, 2) if _is_number(total_distance_m) else None

    min_range_km = None
    max_range_km = None
    if reachable_ranges:
        max_range_km = reachable_ranges[0]
        min_range_km = next((value for value in reversed(reachable_ranges) if value != 0), reachable_ranges[-1])

    level_percent = _coalesce(live.get("stateOfCharge"), battery.get("batteryLevel"))
    remaining_wh = _coalesce(
        live.get("remainingEnergyForRider"),
        battery.get("remainingEnergy"),
    )
    is_charging = _coalesce(live.get("chargingActive"), battery.get("isCharging"))
    is_charger_connected = _coalesce(
        live.get("chargerConnected"),
        battery.get("isChargerConnected"),
    )

    return {
        "metadata": {
            "bike_id": profile_item.get("id"),
            "brand_name": attrs.get("brandName"),
            "frame_number": attrs.get("frameNumber"),
            "model_name": drive_unit.get("productName"),
        },
        "battery": {
            "level_percent": level_percent,
            "remaining_wh": remaining_wh,
            "total_capacity_wh": battery.get("totalEnergy"),
            "is_charging": is_charging,
            "is_charger_connected": is_charger_connected,
            "charge_cycles_total": charge_cycles.get("total"),
            "charge_cycles_on_bike": charge_cycles.get("onBike"),
            "charge_cycles_off_bike": charge_cycles.get("offBike"),
            "delivered_lifetime_wh": battery.get("deliveredWhOverLifetime"),
            "max_reachable_range_km": max_range_km,
            "min_reachable_range_km": min_range_km,
            "reachable_ranges_km": reachable_ranges,
            "product_name": battery.get("productName"),
            "software_version": battery.get("softwareVersion"),
            "serial_number": battery.get("serialNumber"),
        },
        "bike": {
            "total_distance_m": total_distance_m,
            "total_distance_km": total_distance_km,
            "is_locked": _mapping(drive_unit.get("lock")).get("isLocked"),
            "lock_enabled": _mapping(drive_unit.get("lock")).get("isEnabled"),
            "alarm_enabled": connected_module.get("isAlarmFeatureEnabled"),
        },
        "components": {
            "drive_unit": {
                "product_name": drive_unit.get("productName"),
                "software_version": drive_unit.get("softwareVersion"),
                "serial_number": drive_unit.get("serialNumber"),
            },
            "battery": {
                "product_name": battery.get("productName"),
                "software_version": battery.get("softwareVersion"),
                "serial_number": battery.get("serialNumber"),
            },
            "connected_module": {
                "product_name": connected_module.get("productName"),
                "software_version": connected_module.get("softwareVersion"),
                "serial_number": connected_module.get("serialNumber"),
            },
            "remote_control": {
                "product_name": remote_control.get("productName"),
                "software_version": remote_control.get("softwareVersion"),
                "serial_number": remote_control.get("serialNumber"),
            },
        },
        "last_update": parse_timestamp(live.get("stateOfChargeLatestUpdate")),
        "live_data_available": bool(live),
    }


def charge_cycle_attributes(data: dict[str, Any]) -> dict[str, int] | None:
    """Return charge cycle attributes for the sensor."""
    battery = _mapping(data.get("battery"))
    attributes: dict[str, int] = {}

    on_bike = battery.get("charge_cycles_on_bike")
    off_bike = battery.get("charge_cycles_off_bike")

    if _is_number(on_bike):
        attributes["on_bike"] = int(on_bike)
    if _is_number(off_bike):
        attributes["off_bike"] = int(off_bike)

    return attributes or None


def _normalize_reachable_ranges(raw_value: Any) -> list[float]:
    """Normalize Bosch range payloads into a descending list of kilometers."""
    if _is_number(raw_value):
        return [float(raw_value)]

    if not isinstance(raw_value, list):
        return []

    values = [float(item) for item in raw_value if _is_number(item)]
    return values


def _ranges_from_drive_unit(drive_unit: dict[str, Any]) -> list[float]:
    """Extract reachable ranges from profile assist modes."""
    raw_modes = drive_unit.get("driveUnitAssistModes")
    if isinstance(raw_modes, dict):
        modes = raw_modes.values()
    elif isinstance(raw_modes, list):
        modes = raw_modes
    else:
        return []

    values: list[float] = []
    for mode in modes:
        if not isinstance(mode, dict):
            continue
        reachable_range = mode.get("reachableRange")
        if _is_number(reachable_range):
            values.append(float(reachable_range))

    values.sort(reverse=True)
    return values


def _mapping(value: Any) -> dict[str, Any]:
    """Return a mapping or an empty dict when Bosch sends null."""
    return value if isinstance(value, dict) else {}


def _coalesce(*values: Any) -> Any:
    """Return the first non-None value."""
    for value in values:
        if value is not None:
            return value
    return None


def _is_number(value: Any) -> bool:
    """Return True when value is an int or float."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)
