"""Sensor platform for Bosch eBike Flow."""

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

from .const import DOMAIN
from .entity import BoschFlowEntity
from .model import charge_cycle_attributes


@dataclass(frozen=True, kw_only=True)
class BoschFlowSensorEntityDescription(SensorEntityDescription):
    """Describe a Bosch Flow sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None
    attr_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


SENSORS: tuple[BoschFlowSensorEntityDescription, ...] = (
    BoschFlowSensorEntityDescription(
        key="battery_level",
        translation_key="battery_level",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("level_percent"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("remaining_wh"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("total_capacity_wh"),
    ),
    BoschFlowSensorEntityDescription(
        key="maximum_range",
        translation_key="maximum_range",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
        value_fn=lambda data: data.get("battery", {}).get("max_reachable_range_km"),
    ),
    BoschFlowSensorEntityDescription(
        key="minimum_range",
        translation_key="minimum_range",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
        value_fn=lambda data: data.get("battery", {}).get("min_reachable_range_km"),
    ),
    BoschFlowSensorEntityDescription(
        key="odometer",
        translation_key="odometer",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:counter",
        value_fn=lambda data: data.get("bike", {}).get("total_distance_km"),
    ),
    BoschFlowSensorEntityDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        icon="mdi:battery-sync",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get("battery", {}).get("charge_cycles_total"),
        attr_fn=charge_cycle_attributes,
    ),
    BoschFlowSensorEntityDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:lightning-bolt",
        value_fn=lambda data: (
            round(data.get("battery", {}).get("delivered_lifetime_wh") / 1000, 2)
            if data.get("battery", {}).get("delivered_lifetime_wh") is not None
            else None
        ),
    ),
    BoschFlowSensorEntityDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda data: data.get("last_update"),
    ),
    BoschFlowSensorEntityDescription(
        key="drive_unit_software_version",
        translation_key="drive_unit_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("drive_unit", {}).get("software_version"),
    ),
    BoschFlowSensorEntityDescription(
        key="battery_software_version",
        translation_key="battery_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("battery", {}).get("software_version"),
    ),
    BoschFlowSensorEntityDescription(
        key="connect_module_software_version",
        translation_key="connect_module_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("connected_module", {}).get("software_version"),
    ),
    BoschFlowSensorEntityDescription(
        key="remote_control_software_version",
        translation_key="remote_control_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {}).get("remote_control", {}).get("software_version"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch Flow sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(BoschFlowSensor(coordinator, description) for description in SENSORS)


class BoschFlowSensor(BoschFlowEntity, SensorEntity):
    """Representation of a Bosch Flow sensor."""

    entity_description: BoschFlowSensorEntityDescription

    def __init__(self, coordinator, description: BoschFlowSensorEntityDescription) -> None:
        """Initialize the Bosch Flow sensor."""
        super().__init__(coordinator, description)

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra sensor attributes when defined."""
        if self.coordinator.data is None or self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.coordinator.data)
