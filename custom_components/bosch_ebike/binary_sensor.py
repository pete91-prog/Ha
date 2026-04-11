"""Binary sensor platform for the Bosch eBike Flow integration."""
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
from .coordinator import BoschEBikeCoordinator


@dataclass(frozen=True)
class BoschBinaryDescription(BinarySensorEntityDescription):
    """Extended binary-sensor description with a value extractor."""

    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


BINARY_SENSORS: tuple[BoschBinaryDescription, ...] = (
    BoschBinaryDescription(
        key="battery_charging",
        name="Battery Charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda d: d.get("battery", {}).get("is_charging"),
    ),
    BoschBinaryDescription(
        key="charger_connected",
        name="Charger Connected",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda d: d.get("battery", {}).get("is_charger_connected"),
        # ConnectModule stops reporting when the bike powers off after unplug,
        # so this sensor may stay "on" until the next ride.
        entity_registry_enabled_default=False,
    ),
    BoschBinaryDescription(
        key="lock_enabled",
        name="Lock Enabled",
        device_class=BinarySensorDeviceClass.LOCK,
        value_fn=lambda d: (
            d.get("bike", {}).get("is_locked")
            if d.get("bike", {}).get("is_locked") is not None
            else d.get("bike", {}).get("lock_enabled")
        ),
        entity_registry_enabled_default=False,
    ),
    BoschBinaryDescription(
        key="alarm_enabled",
        name="Alarm Enabled",
        value_fn=lambda d: d.get("bike", {}).get("alarm_enabled"),
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors from a config entry."""
    coordinator: BoschEBikeCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        BoschEBikeBinarySensor(coordinator, desc) for desc in BINARY_SENSORS
    )


class BoschEBikeBinarySensor(
    CoordinatorEntity[BoschEBikeCoordinator], BinarySensorEntity
):
    """A single Bosch eBike binary sensor."""

    entity_description: BoschBinaryDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschEBikeCoordinator,
        description: BoschBinaryDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.bike_id)},
            "name": coordinator.bike_name,
            "manufacturer": "Bosch",
        }

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self.coordinator.data)
        return None

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.data is not None
