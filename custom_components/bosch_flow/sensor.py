"""Sensors for Bosch Flow."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BoschFlowCoordinator, KEY_COORDINATOR
from .const import DOMAIN
from .entity import BoschFlowEntity
from .entity_descriptions import SENSOR_TYPES, BoschFlowSensorEntityDescription


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BoschFlowCoordinator = hass.data[DOMAIN][entry.entry_id][
        KEY_COORDINATOR
    ]
    async_add_entities(
        BoschFlowSensor(coordinator, description)
        for description in SENSOR_TYPES
    )


class BoschFlowSensor(BoschFlowEntity, SensorEntity):
    """Sensor reading values from coordinator data."""

    entity_description: BoschFlowSensorEntityDescription

    def __init__(
        self, coordinator: BoschFlowCoordinator, description: BoschFlowSensorEntityDescription
    ) -> None:
        super().__init__(
            coordinator, description, platform_domain=Platform.SENSOR
        )

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.coordinator.data is None or self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.coordinator.data)
