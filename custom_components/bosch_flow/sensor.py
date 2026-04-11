"""Sensor platform for Bosch Flow integration."""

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
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BoschFlowDataUpdateCoordinator


@dataclass(frozen=True, kw_only=True)
class BoschFlowSensorEntityDescription(SensorEntityDescription):
    """Bosch Flow sensor entity description."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[BoschFlowSensorEntityDescription, ...] = (
    BoschFlowSensorEntityDescription(
        key="battery_level",
        translation_key="battery_level",
        name="Battery Level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("level_percent"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        name="Battery Remaining Energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("remaining_wh"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        name="Battery Capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("total_capacity_wh"),
    ),
    BoschFlowSensorEntityDescription(
        key="reachable_range",
        translation_key="reachable_range",
        name="Reachable Range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: _first_range_value(data.get("battery", {}).get("reachable_range_km")),
        entity_registry_enabled_default=False,
    ),
    BoschFlowSensorEntityDescription(
        key="odometer",
        translation_key="odometer",
        name="Odometer",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: _meters_to_km(data.get("bike", {}).get("total_distance_m")),
    ),
    BoschFlowSensorEntityDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        name="Charge Cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get("battery", {}).get("charge_cycles_total"),
    ),
    BoschFlowSensorEntityDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        name="Lifetime Energy Delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: _wh_to_kwh(data.get("battery", {}).get("delivered_lifetime_wh")),
    ),
    BoschFlowSensorEntityDescription(
        key="drive_unit_software_version",
        translation_key="drive_unit_software_version",
        name="Drive Unit Software Version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("drive_unit", {}).get("software_version"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_software_version",
        translation_key="battery_software_version",
        name="Battery Software Version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("battery", {}).get("software_version"),
    ),
    BoschFlowSensorEntityDescription(
        key="connected_module_software_version",
        translation_key="connected_module_software_version",
        name="Connected Module Software Version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {})
        .get("connected_module", {})
        .get("software_version"),
    ),
)


def _first_range_value(value: Any) -> Any:
    """Return first range list value if available."""
    if isinstance(value, list) and value:
        return value[0]
    return None


def _meters_to_km(value: Any) -> Any:
    """Convert meters to km."""
    if value is None:
        return None
    try:
        return round(float(value) / 1000, 2)
    except (TypeError, ValueError):
        return None


def _wh_to_kwh(value: Any) -> Any:
    """Convert Wh to kWh."""
    if value is None:
        return None
    try:
        return round(float(value) / 1000, 2)
    except (TypeError, ValueError):
        return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch Flow sensors from config entry."""
    coordinator: BoschFlowDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities = [BoschFlowSensor(coordinator, description) for description in SENSORS]
    async_add_entities(entities)


class BoschFlowSensor(CoordinatorEntity[BoschFlowDataUpdateCoordinator], SensorEntity):
    """Representation of a Bosch Flow sensor."""

    entity_description: BoschFlowSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschFlowDataUpdateCoordinator,
        description: BoschFlowSensorEntityDescription,
    ) -> None:
        """Initialize sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.bike_id)},
            "name": coordinator.bike_name,
            "manufacturer": "Bosch",
            "model": (coordinator.data or {}).get("bike", {}).get("model") or "Bosch eBike",
        }

    @property
    def native_value(self) -> Any:
        """Return sensor value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
