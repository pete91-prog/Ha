"""Binary sensor platform for Bosch Flow."""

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
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BoschFlowDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class BoschFlowBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Description for Bosch Flow binary sensors."""

    value_fn: Callable[[dict[str, Any]], bool | None]


BINARY_SENSORS: tuple[BoschFlowBinarySensorEntityDescription, ...] = (
    BoschFlowBinarySensorEntityDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda data: data.get("battery", {}).get("is_charging"),
    ),
    BoschFlowBinarySensorEntityDescription(
        key="charger_connected",
        translation_key="charger_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda data: data.get("battery", {}).get("is_charger_connected"),
        entity_registry_enabled_default=False,
    ),
    BoschFlowBinarySensorEntityDescription(
        key="bike_locked",
        translation_key="bike_locked",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=lambda data: data.get("bike", {}).get("is_locked"),
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch Flow binary sensors from a config entry."""
    coordinator: BoschFlowDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(BoschFlowBinarySensor(coordinator, description) for description in BINARY_SENSORS)


class BoschFlowBinarySensor(
    CoordinatorEntity[BoschFlowDataUpdateCoordinator],
    BinarySensorEntity,
):
    """Representation of a Bosch Flow binary sensor."""

    entity_description: BoschFlowBinarySensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschFlowDataUpdateCoordinator,
        description: BoschFlowBinarySensorEntityDescription,
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        """Return state."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
