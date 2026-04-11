"""Helpers for normalizing Bosch eBike data."""

from __future__ import annotations

from typing import Any

from .const import ATTR_PROFILE, ATTR_SOC


def build_bike_name(bike: dict[str, Any]) -> str:
    """Build a human-friendly bike name from Bosch profile data."""
    attributes = bike.get("attributes", {})
    brand_name = attributes.get("brandName", "eBike")
    drive_unit = attributes.get("driveUnit") or {}
    drive_unit_name = drive_unit.get("productName")
    frame_number = attributes.get("frameNumber")

    if drive_unit_name:
        return f"{brand_name} ({drive_unit_name})"
    if frame_number and len(frame_number) >= 4:
        return f"{brand_name} (...{frame_number[-4:]})"
    return brand_name


def get_profile(data: dict[str, Any]) -> dict[str, Any]:
    """Return normalized profile attributes."""
    return data.get(ATTR_PROFILE, {})


def get_soc(data: dict[str, Any]) -> dict[str, Any] | None:
    """Return normalized state-of-charge data."""
    return data.get(ATTR_SOC)


def get_first_battery(data: dict[str, Any]) -> dict[str, Any]:
    """Return the first Bosch battery object."""
    batteries = get_profile(data).get("batteries") or []
    return batteries[0] if batteries else {}


def get_drive_unit(data: dict[str, Any]) -> dict[str, Any]:
    """Return the drive unit data."""
    return get_profile(data).get("driveUnit") or {}


def get_connected_module(data: dict[str, Any]) -> dict[str, Any]:
    """Return connected module data."""
    return get_profile(data).get("connectedModule") or {}


def get_remote_control(data: dict[str, Any]) -> dict[str, Any]:
    """Return remote control data."""
    return get_profile(data).get("remoteControl") or {}


def get_device_model(data: dict[str, Any]) -> str | None:
    """Return a sensible Home Assistant device model."""
    drive_unit = get_drive_unit(data)
    if drive_unit.get("productName"):
        return drive_unit["productName"]
    return get_profile(data).get("brandName")


def get_device_software_version(data: dict[str, Any]) -> str | None:
    """Return drive unit software version."""
    return get_drive_unit(data).get("softwareVersion")


def get_device_serial_number(data: dict[str, Any]) -> str | None:
    """Return the best available serial-like identifier."""
    drive_unit = get_drive_unit(data)
    if drive_unit.get("serialNumber"):
        return drive_unit["serialNumber"]
    return get_profile(data).get("frameNumber")


def get_battery_level(data: dict[str, Any]) -> int | None:
    """Return current battery percentage."""
    soc = get_soc(data)
    if soc and soc.get("stateOfCharge") is not None:
        return soc.get("stateOfCharge")
    return get_first_battery(data).get("batteryLevel")


def get_battery_remaining_energy(data: dict[str, Any]) -> float | None:
    """Return current remaining battery energy in Wh."""
    soc = get_soc(data)
    if soc and soc.get("remainingEnergyForRider") is not None:
        return soc.get("remainingEnergyForRider")
    return get_first_battery(data).get("remainingEnergy")


def get_battery_capacity(data: dict[str, Any]) -> float | None:
    """Return nominal battery capacity in Wh."""
    return get_first_battery(data).get("totalEnergy")


def _get_profile_reachable_ranges(data: dict[str, Any]) -> list[float]:
    """Return range estimates from assist modes in the bike profile."""
    assist_modes = get_drive_unit(data).get("driveUnitAssistModes") or []
    ranges: list[float] = []

    if isinstance(assist_modes, list):
        for item in assist_modes:
            reachable_range = item.get("reachableRange")
            if isinstance(reachable_range, (int, float)):
                ranges.append(reachable_range)

    return sorted(ranges, reverse=True)


def get_battery_reachable_max_range(data: dict[str, Any]) -> float | None:
    """Return the maximum projected reachable range in km."""
    soc = get_soc(data)
    if soc:
        reachable_range = soc.get("reachableRange")
        if isinstance(reachable_range, list) and reachable_range:
            return reachable_range[0]
        if isinstance(reachable_range, (int, float)):
            return reachable_range

    ranges = _get_profile_reachable_ranges(data)
    return ranges[0] if ranges else None


def get_battery_reachable_min_range(data: dict[str, Any]) -> float | None:
    """Return the minimum projected reachable range in km."""
    soc = get_soc(data)
    if soc:
        reachable_range = soc.get("reachableRange")
        if isinstance(reachable_range, list) and reachable_range:
            for value in reversed(reachable_range):
                if value != 0:
                    return value
            return 0
        if isinstance(reachable_range, (int, float)):
            return reachable_range

    ranges = _get_profile_reachable_ranges(data)
    if not ranges:
        return None

    for value in reversed(ranges):
        if value != 0:
            return value
    return 0


def get_total_distance_km(data: dict[str, Any]) -> float | None:
    """Return total distance in km."""
    soc = get_soc(data)
    if soc and soc.get("odometer") is not None:
        return round(soc["odometer"] / 1000, 2)

    total_distance = get_drive_unit(data).get("totalDistanceTraveled")
    if total_distance is None:
        return None

    return round(total_distance / 1000, 2)


def get_charge_cycles(data: dict[str, Any]) -> int | None:
    """Return total full charge cycles."""
    return (get_first_battery(data).get("numberOfFullChargeCycles") or {}).get("total")


def get_charge_cycle_attributes(data: dict[str, Any]) -> dict[str, int] | None:
    """Return extra cycle attributes when Bosch exposes them."""
    cycle_data = get_first_battery(data).get("numberOfFullChargeCycles") or {}
    attributes = {
        key: value
        for key, value in {
            "on_bike": cycle_data.get("onBike"),
            "off_bike": cycle_data.get("offBike"),
        }.items()
        if value is not None
    }
    return attributes or None


def get_lifetime_energy_delivered_kwh(data: dict[str, Any]) -> float | None:
    """Return total delivered lifetime energy in kWh."""
    delivered_wh = get_first_battery(data).get("deliveredWhOverLifetime")
    if delivered_wh is None:
        return None
    return round(delivered_wh / 1000, 2)


def get_battery_charging(data: dict[str, Any]) -> bool | None:
    """Return whether the battery is charging."""
    soc = get_soc(data)
    if soc and soc.get("chargingActive") is not None:
        return bool(soc.get("chargingActive"))

    value = get_first_battery(data).get("isCharging")
    return None if value is None else bool(value)


def get_charger_connected(data: dict[str, Any]) -> bool | None:
    """Return whether the charger is connected."""
    soc = get_soc(data)
    if soc and soc.get("chargerConnected") is not None:
        return bool(soc.get("chargerConnected"))

    value = get_first_battery(data).get("isChargerConnected")
    return None if value is None else bool(value)


def get_lock_enabled(data: dict[str, Any]) -> bool | None:
    """Return whether bike lock is enabled or currently locked."""
    lock = get_drive_unit(data).get("lock") or {}
    if lock.get("isLocked") is not None:
        return bool(lock.get("isLocked"))
    if lock.get("isEnabled") is not None:
        return bool(lock.get("isEnabled"))
    return None


def get_alarm_enabled(data: dict[str, Any]) -> bool | None:
    """Return whether Bosch alarm support is enabled."""
    value = get_connected_module(data).get("isAlarmFeatureEnabled")
    return None if value is None else bool(value)


def get_drive_unit_software_version(data: dict[str, Any]) -> str | None:
    """Return drive unit software version."""
    return get_drive_unit(data).get("softwareVersion")


def get_battery_software_version(data: dict[str, Any]) -> str | None:
    """Return battery software version."""
    return get_first_battery(data).get("softwareVersion")


def get_connected_module_software_version(data: dict[str, Any]) -> str | None:
    """Return connected module software version."""
    return get_connected_module(data).get("softwareVersion")


def get_remote_control_software_version(data: dict[str, Any]) -> str | None:
    """Return remote control software version."""
    return get_remote_control(data).get("softwareVersion")
