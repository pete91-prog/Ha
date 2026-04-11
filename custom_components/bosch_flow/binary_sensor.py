"""Binary sensors for Bosch Flow."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BoschFlowCoordinator, KEY_COORDINATOR
from .const import DOMAIN
from .entity import BoschFlowEntity
from .entity_descriptions import BINARY_SENSOR_TYPES, BoschFlowBinarySensorEntityDescription


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BoschFlowCoordinator = hass.data[DOMAIN][entry.entry_id][
        KEY_COORDINATOR
    ]
    async_add_entities(
        BoschFlowBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_TYPES
    )


class BoschFlowBinarySensor(BoschFlowEntity, BinarySensorEntity):
    """Binary sensor backed by coordinator data."""

    entity_description: BoschFlowBinarySensorEntityDescription

    def __init__(
        self,
        coordinator: BoschFlowCoordinator,
        description: BoschFlowBinarySensorEntityDescription,
    ) -> None:
        super().__init__(
            coordinator, description, platform_domain=Platform.BINARY_SENSOR
        )

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
