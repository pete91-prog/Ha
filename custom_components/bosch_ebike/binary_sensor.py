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
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, RUNTIME_COORDINATOR
from .entity import BoschEBikeCoordinatorEntity
from .helpers import (
    get_alarm_enabled,
    get_battery_charging,
    get_charger_connected,
    get_lock_enabled,
)


@dataclass(frozen=True, kw_only=True)
class BoschEBikeBinarySensorDescription(BinarySensorEntityDescription):
    """Describe a Bosch binary sensor."""

    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


BINARY_SENSOR_DESCRIPTIONS: tuple[BoschEBikeBinarySensorDescription, ...] = (
    BoschEBikeBinarySensorDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=get_battery_charging,
    ),
    BoschEBikeBinarySensorDescription(
        key="charger_connected",
        translation_key="charger_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_registry_enabled_default=False,
        value_fn=get_charger_connected,
    ),
    BoschEBikeBinarySensorDescription(
        key="lock_enabled",
        translation_key="lock_enabled",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_registry_enabled_default=False,
        value_fn=get_lock_enabled,
    ),
    BoschEBikeBinarySensorDescription(
        key="alarm_enabled",
        translation_key="alarm_enabled",
        entity_registry_enabled_default=False,
        value_fn=get_alarm_enabled,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike binary sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id][RUNTIME_COORDINATOR]
    async_add_entities(
        BoschEBikeBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class BoschEBikeBinarySensor(BoschEBikeCoordinatorEntity, BinarySensorEntity):
    """Representation of a Bosch eBike Flow binary sensor."""

    entity_description: BoschEBikeBinarySensorDescription

    @property
    def is_on(self) -> bool | None:
        """Return the binary sensor state."""
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
