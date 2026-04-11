"""Binary sensor platform for Bosch eBike Flow."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BoschFlowConfigEntry
from .entity import BoschFlowEntity
from .models import CoordinatorData


@dataclass(frozen=True, kw_only=True)
class BoschBinaryDescription(BinarySensorEntityDescription):
    """Description for Bosch binary sensors."""

    value_fn: Callable[[CoordinatorData], bool | None]


DESCRIPTIONS: tuple[BoschBinaryDescription, ...] = (
    BoschBinaryDescription(
        key="charging",
        translation_key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda data: data.charging_active,
    ),
    BoschBinaryDescription(
        key="charger_connected",
        translation_key="charger_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        value_fn=lambda data: data.charger_connected,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BoschFlowConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch binary sensors from a config entry."""
    del hass
    async_add_entities(BoschBinarySensor(entry, description) for description in DESCRIPTIONS)


class BoschBinarySensor(BoschFlowEntity, BinarySensorEntity):
    """Representation of a Bosch binary sensor."""

    entity_description: BoschBinaryDescription

    def __init__(
        self,
        entry: BoschFlowConfigEntry,
        description: BoschBinaryDescription,
    ) -> None:
        """Initialize sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool | None:
        """Return binary state."""
        data = self.coordinator.data
        if data is None:
            return None
        return self.entity_description.value_fn(data)
