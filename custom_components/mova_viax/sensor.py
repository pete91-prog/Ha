"""Sensors for MOVA ViAX."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MovaViaxCoordinator


@dataclass(frozen=True, kw_only=True)
class MovaViaxSensorEntityDescription(SensorEntityDescription):
    """MOVA ViAX sensor description."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[MovaViaxSensorEntityDescription, ...] = (
    MovaViaxSensorEntityDescription(
        key="battery",
        translation_key="battery",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery"),
    ),
    MovaViaxSensorEntityDescription(
        key="status",
        translation_key="status",
        value_fn=lambda data: data.get("status_label"),
    ),
    MovaViaxSensorEntityDescription(
        key="device_code",
        translation_key="device_code",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.get("device_code"),
    ),
    MovaViaxSensorEntityDescription(
        key="firmware",
        translation_key="firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.get("firmware"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up MOVA ViAX sensors."""
    coordinator: MovaViaxCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(MovaViaxSensor(coordinator, description) for description in SENSORS)


class MovaViaxSensor(CoordinatorEntity[MovaViaxCoordinator], SensorEntity):
    """A diagnostic or measurement sensor for one mower."""

    entity_description: MovaViaxSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MovaViaxCoordinator,
        description: MovaViaxSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.device_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
