"""Binary sensor platform for Bosch eBike Flow."""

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
from .entity import BoschFlowEntity


@dataclass(frozen=True, kw_only=True)
class BoschFlowBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describe a Bosch Flow binary sensor entity."""

    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


BINARY_SENSORS: tuple[BoschFlowBinarySensorEntityDescription, ...] = (
    BoschFlowBinarySensorEntityDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda data: _as_bool(data.get("battery", {}).get("is_charging")),
    ),
    BoschFlowBinarySensorEntityDescription(
        key="charger_connected",
        translation_key="charger_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _as_bool(data.get("battery", {}).get("is_charger_connected")),
    ),
    BoschFlowBinarySensorEntityDescription(
        key="live_data_available",
        translation_key="live_data_available",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: _as_bool(data.get("live_data_available")),
    ),
    BoschFlowBinarySensorEntityDescription(
        key="lock_enabled",
        translation_key="lock_enabled",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _as_bool(
            data.get("bike", {}).get("is_locked")
            if data.get("bike", {}).get("is_locked") is not None
            else data.get("bike", {}).get("lock_enabled")
        ),
    ),
    BoschFlowBinarySensorEntityDescription(
        key="alarm_enabled",
        translation_key="alarm_enabled",
        entity_registry_enabled_default=False,
        value_fn=lambda data: _as_bool(data.get("bike", {}).get("alarm_enabled")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch Flow binary sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(BoschFlowBinarySensor(coordinator, description) for description in BINARY_SENSORS)


class BoschFlowBinarySensor(BoschFlowEntity, BinarySensorEntity):
    """Representation of a Bosch Flow binary sensor."""

    entity_description: BoschFlowBinarySensorEntityDescription

    def __init__(self, coordinator, description: BoschFlowBinarySensorEntityDescription) -> None:
        """Initialize the Bosch Flow binary sensor."""
        super().__init__(coordinator, description)

    @property
    def is_on(self) -> bool | None:
        """Return the binary sensor state."""
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)


def _as_bool(value: Any) -> bool | None:
    """Return value as a bool while preserving unknown state."""
    if value is None:
        return None
    return bool(value)
