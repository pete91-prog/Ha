"""Map Bosch Connected Biking API payloads to entity values."""

from __future__ import annotations

from typing import Any

from .const import KEY_PROFILE, KEY_SOC


def _drive_unit(data: dict[str, Any]) -> dict[str, Any]:
    return data.get(KEY_PROFILE, {}).get("driveUnit") or {}


def _first_battery(data: dict[str, Any]) -> dict[str, Any]:
    batteries = data.get(KEY_PROFILE, {}).get("batteries") or []
    return batteries[0] if batteries else {}


def get_battery_reachable_min_range(data: dict[str, Any]) -> float | int | None:
    soc_data = data.get(KEY_SOC)
    if soc_data:
        raw = soc_data.get("reachableRange")
        if isinstance(raw, list) and raw:
            for x in reversed(raw):
                if x != 0:
                    return x
            return 0
        if isinstance(raw, (int, float)):
            return raw
    modes = _drive_unit(data).get("driveUnitAssistModes") or []
    ranges = sorted(
        (int(item["reachableRange"]) for item in modes if "reachableRange" in item),
        reverse=True,
    )
    if ranges:
        for x in reversed(ranges):
            if x != 0:
                return x
        return 0
    return None


def get_battery_reachable_max_range(data: dict[str, Any]) -> float | int | None:
    soc_data = data.get(KEY_SOC)
    if soc_data:
        raw = soc_data.get("reachableRange")
        if isinstance(raw, list) and raw:
            return raw[0]
        if isinstance(raw, (int, float)):
            return raw
    modes = _drive_unit(data).get("driveUnitAssistModes") or []
    ranges = sorted(
        (int(item["reachableRange"]) for item in modes if "reachableRange" in item),
        reverse=True,
    )
    return ranges[0] if ranges else None


def get_battery_charging(data: dict[str, Any]) -> bool | None:
    soc_data = data.get(KEY_SOC)
    if soc_data and soc_data.get("chargingActive") is not None:
        return bool(soc_data.get("chargingActive"))
    val = _first_battery(data).get("isCharging")
    return bool(val) if val is not None else None


def get_battery_level(data: dict[str, Any]) -> float | int | None:
    soc_data = data.get(KEY_SOC)
    if soc_data and soc_data.get("stateOfCharge") is not None:
        return soc_data.get("stateOfCharge")
    return _first_battery(data).get("batteryLevel")


def get_battery_remaining_energy(data: dict[str, Any]) -> float | int | None:
    soc_data = data.get(KEY_SOC)
    if soc_data and soc_data.get("remainingEnergyForRider") is not None:
        return soc_data.get("remainingEnergyForRider")
    return _first_battery(data).get("remainingEnergy")


def get_battery_capacity(data: dict[str, Any]) -> float | int | None:
    return _first_battery(data).get("totalEnergy")


def get_total_distance(data: dict[str, Any]) -> float | None:
    soc_data = data.get(KEY_SOC)
    raw = None
    if soc_data and soc_data.get("odometer") is not None:
        raw = soc_data.get("odometer")
    else:
        raw = _drive_unit(data).get("totalDistanceTraveled")
    if raw is not None:
        return round(float(raw) / 1000, 2)
    return None


def get_charge_cycles(data: dict[str, Any]) -> float | int | None:
    cycles = _first_battery(data).get("numberOfFullChargeCycles") or {}
    return cycles.get("total")


def get_charge_cycles_attr(data: dict[str, Any]) -> dict[str, Any] | None:
    cycles = _first_battery(data).get("numberOfFullChargeCycles") or {}
    attrs: dict[str, Any] = {}
    if cycles.get("onBike") is not None:
        attrs["on_bike"] = cycles.get("onBike")
    if cycles.get("offBike") is not None:
        attrs["off_bike"] = cycles.get("offBike")
    return attrs or None


def get_lifetime_energy_delivered(data: dict[str, Any]) -> float | None:
    wh = _first_battery(data).get("deliveredWhOverLifetime")
    if wh is not None:
        return round(float(wh) / 1000, 2)
    return None


def get_drive_unit_software_version(data: dict[str, Any]) -> str | None:
    return _drive_unit(data).get("softwareVersion")


def get_battery_software_version(data: dict[str, Any]) -> str | None:
    return _first_battery(data).get("softwareVersion")


def get_connected_module_software_version(data: dict[str, Any]) -> str | None:
    mod = data.get(KEY_PROFILE, {}).get("connectedModule") or {}
    return mod.get("softwareVersion")


def get_remote_control_software_version(data: dict[str, Any]) -> str | None:
    rc = data.get(KEY_PROFILE, {}).get("remoteControl") or {}
    return rc.get("softwareVersion")


def build_bike_display_name(bike: dict[str, Any]) -> str:
    """Human-readable label from v1 bike-profile list item."""
    attrs = bike.get("attributes") or {}
    brand = attrs.get("brandName", "eBike")
    drive = attrs.get("driveUnit") or {}
    product = drive.get("productName")
    frame = attrs.get("frameNumber")
    if product:
        return f"{brand} ({product})"
    if frame and len(frame) >= 4:
        return f"{brand} (...{frame[-4:]})"
    return brand


def normalize_profile(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    """Normalize v1 JSON:API shape and v2 flat document to a common dict."""
    if not raw:
        return None
    if "data" in raw and isinstance(raw["data"], dict):
        inner = raw["data"].get("attributes")
        return inner if isinstance(inner, dict) else None
    if "brandName" in raw or "batteries" in raw or "driveUnit" in raw:
        return raw
    return None
