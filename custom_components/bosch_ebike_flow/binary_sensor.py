"""Binary sensor platform for Bosch eBike Flow integration."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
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
from .coordinator import BoschEBikeFlowCoordinator
from .sensor import _device_info

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class BoschBinarySensorDescription(BinarySensorEntityDescription):
    """Extends BinarySensorEntityDescription with a value extractor."""

    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


BINARY_SENSORS: tuple[BoschBinarySensorDescription, ...] = (
    BoschBinarySensorDescription(
        key="battery_charging",
        name="Battery Charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda d: bool(d.get("battery", {}).get("is_charging")),
    ),
    # The ConnectModule stops reporting when the bike is off and unplugged, so
    # this value can be stale. Disabled by default to avoid confusion.
    BoschBinarySensorDescription(
        key="charger_connected",
        name="Charger Connected",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda d: bool(d.get("battery", {}).get("is_charger_connected")),
        entity_registry_enabled_default=False,
    ),
    BoschBinarySensorDescription(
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
    BoschBinarySensorDescription(
        key="alarm_enabled",
        name="Alarm Enabled",
        icon="mdi:bell-ring",
        value_fn=lambda d: d.get("bike", {}).get("alarm_enabled"),
        entity_registry_enabled_default=False,
    ),
    BoschBinarySensorDescription(
        key="live_data_available",
        name="Live Data Available",
        icon="mdi:cloud-check",
        value_fn=lambda d: bool(d.get("meta", {}).get("live_data_available")),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BoschEBikeFlowCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        BoschEBikeBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class BoschEBikeBinarySensor(CoordinatorEntity[BoschEBikeFlowCoordinator], BinarySensorEntity):
    """A single binary sensor entity backed by the coordinator."""

    entity_description: BoschBinarySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschEBikeFlowCoordinator,
        description: BoschBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = _device_info(coordinator)

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        try:
            return self.entity_description.value_fn(self.coordinator.data)
        except (KeyError, TypeError):
            return None

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.data is not None
