"""Binary sensor platform for Bosch eBike Flow integration."""
import logging
from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, KEY_COORDINATOR, KEY_PROFILE, KEY_SOC
from .coordinator import BoschEBikeDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


def _get_drive_unit(data: dict[str, Any]) -> dict[str, Any]:
    return data.get(KEY_PROFILE, {}).get("driveUnit") or {}


def _get_first_battery(data: dict[str, Any]) -> dict[str, Any]:
    batteries = data.get(KEY_PROFILE, {}).get("batteries", [])
    return batteries[0] if batteries else {}


def _is_charging(data: dict[str, Any]) -> bool | None:
    soc = data.get(KEY_SOC)
    if soc and soc.get("chargingActive") is not None:
        return bool(soc["chargingActive"])
    val = _get_first_battery(data).get("isCharging")
    return bool(val) if val is not None else None


def _is_charger_connected(data: dict[str, Any]) -> bool | None:
    soc = data.get(KEY_SOC)
    if soc and soc.get("chargerConnected") is not None:
        return bool(soc["chargerConnected"])
    val = _get_first_battery(data).get("isChargerConnected")
    return bool(val) if val is not None else None


def _is_locked(data: dict[str, Any]) -> bool | None:
    lock = _get_drive_unit(data).get("lock") or {}
    is_locked = lock.get("isLocked")
    if is_locked is not None:
        return bool(is_locked)
    is_enabled = lock.get("isEnabled")
    return bool(is_enabled) if is_enabled is not None else None


def _is_alarm_enabled(data: dict[str, Any]) -> bool | None:
    module = data.get(KEY_PROFILE, {}).get("connectedModule") or {}
    val = module.get("isAlarmFeatureEnabled")
    return bool(val) if val is not None else None


@dataclass(frozen=True)
class BoschEBikeBinarySensorDescription(BinarySensorEntityDescription):
    """Describes a Bosch eBike binary sensor entity."""

    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


BINARY_SENSOR_DESCRIPTIONS: list[BoschEBikeBinarySensorDescription] = [
    BoschEBikeBinarySensorDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=_is_charging,
    ),
    BoschEBikeBinarySensorDescription(
        key="charger_connected",
        translation_key="charger_connected",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_registry_enabled_default=False,
        value_fn=_is_charger_connected,
    ),
    BoschEBikeBinarySensorDescription(
        key="lock_enabled",
        translation_key="lock_enabled",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_registry_enabled_default=False,
        value_fn=_is_locked,
    ),
    BoschEBikeBinarySensorDescription(
        key="alarm_enabled",
        translation_key="alarm_enabled",
        icon="mdi:alarm-light",
        entity_registry_enabled_default=False,
        value_fn=_is_alarm_enabled,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike binary sensors from a config entry."""
    coordinator: BoschEBikeDataUpdateCoordinator = hass.data[DOMAIN][
        config_entry.entry_id
    ][KEY_COORDINATOR]

    async_add_entities(
        BoschEBikeBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class BoschEBikeBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Representation of a Bosch eBike binary sensor."""

    _attr_has_entity_name = True
    entity_description: BoschEBikeBinarySensorDescription

    def __init__(
        self,
        coordinator: BoschEBikeDataUpdateCoordinator,
        description: BoschEBikeBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.bike_id)},
            "name": coordinator.bike_name,
            "manufacturer": "Bosch",
            "model": "eBike Flow",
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
        return super().available and self.coordinator.data is not None
