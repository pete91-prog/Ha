"""Binary sensors for MOVA ViAX."""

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

from .const import DOMAIN, STATUS_CHARGED, STATUS_CHARGING
from .coordinator import MovaViaxCoordinator


@dataclass(frozen=True, kw_only=True)
class MovaViaxBinarySensorEntityDescription(BinarySensorEntityDescription):
    """MOVA ViAX binary sensor description."""

    value_fn: Callable[[dict[str, Any]], bool | None]


def _is_charging(data: dict[str, Any]) -> bool | None:
    charging = data.get("charging")
    if charging is not None:
        return bool(charging)
    status = data.get("status")
    if status is None:
        return None
    return status in (STATUS_CHARGING, STATUS_CHARGED)


def _has_error(data: dict[str, Any]) -> bool:
    code = data.get("device_code")
    return bool(code)


BINARY_SENSORS: tuple[MovaViaxBinarySensorEntityDescription, ...] = (
    MovaViaxBinarySensorEntityDescription(
        key="charging",
        translation_key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=_is_charging,
    ),
    MovaViaxBinarySensorEntityDescription(
        key="error",
        translation_key="error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=_has_error,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up MOVA ViAX binary sensors."""
    coordinator: MovaViaxCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        MovaViaxBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class MovaViaxBinarySensor(CoordinatorEntity[MovaViaxCoordinator], BinarySensorEntity):
    """A binary sensor for one mower."""

    entity_description: MovaViaxBinarySensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: MovaViaxCoordinator,
        description: MovaViaxBinarySensorEntityDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.device_id}_{description.key}"
        self._attr_device_info = coordinator.device_info

    @property
    def is_on(self) -> bool | None:
        """Return state."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
