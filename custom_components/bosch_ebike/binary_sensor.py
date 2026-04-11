"""Binary sensor entities for Bosch eBike Flow."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import BoschEBikeDataUpdateCoordinator
from .entity import BoschEBikeEntity


@dataclass(frozen=True, kw_only=True)
class BoschEBikeBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a Bosch eBike binary sensor."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS: tuple[BoschEBikeBinarySensorDescription, ...] = (
    BoschEBikeBinarySensorDescription(
        key="battery_charging",
        translation_key="battery_charging",
        name="Battery charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda data: _to_bool(data.get("battery", {}).get("is_charging")),
    ),
    BoschEBikeBinarySensorDescription(
        key="live_data_available",
        translation_key="live_data_available",
        name="Live data available",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _to_bool(data.get("live_data_available")),
    ),
    BoschEBikeBinarySensorDescription(
        key="charger_connected",
        translation_key="charger_connected",
        name="Charger connected",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _to_bool(
            data.get("battery", {}).get("is_charger_connected")
        ),
    ),
    BoschEBikeBinarySensorDescription(
        key="lock_enabled",
        translation_key="lock_enabled",
        name="Lock enabled",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _preferred_lock_state(data.get("bike", {})),
    ),
    BoschEBikeBinarySensorDescription(
        key="alarm_enabled",
        translation_key="alarm_enabled",
        name="Alarm enabled",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _to_bool(data.get("bike", {}).get("alarm_enabled")),
    ),
)


def _to_bool(value: Any) -> bool | None:
    """Normalize Bosch bool-ish values."""
    if value is None:
        return None
    return bool(value)


def _preferred_lock_state(bike_data: dict[str, Any]) -> bool | None:
    """Prefer the current locked state, fall back to lock feature enabled."""
    if bike_data.get("is_locked") is not None:
        return bool(bike_data["is_locked"])
    if bike_data.get("lock_enabled") is not None:
        return bool(bike_data["lock_enabled"])
    return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike binary sensors."""
    coordinator: BoschEBikeDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    async_add_entities(
        BoschEBikeBinarySensor(coordinator, description)
        for description in BINARY_SENSORS
    )


class BoschEBikeBinarySensor(BoschEBikeEntity, BinarySensorEntity):
    """Bosch eBike binary sensor."""

    entity_description: BoschEBikeBinarySensorDescription

    def __init__(
        self,
        coordinator: BoschEBikeDataUpdateCoordinator,
        description: BoschEBikeBinarySensorDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return the current state."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
