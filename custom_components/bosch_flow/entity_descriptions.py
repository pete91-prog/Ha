"""Entity descriptions for Bosch Flow integration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntityDescription,
)
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfLength
from homeassistant.helpers.entity import EntityCategory

from . import data


@dataclass(frozen=True)
class BoschFlowSensorEntityDescription(SensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], Any] | None = None
    attr_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


@dataclass(frozen=True)
class BoschFlowBinarySensorEntityDescription(BinarySensorEntityDescription):
    value_fn: Callable[[dict[str, Any]], bool | None] | None = None


SENSOR_TYPES: tuple[BoschFlowSensorEntityDescription, ...] = (
    BoschFlowSensorEntityDescription(
        key="battery_level",
        translation_key="battery_level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=data.get_battery_level,
    ),
    BoschFlowSensorEntityDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=data.get_battery_remaining_energy,
    ),
    BoschFlowSensorEntityDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=data.get_battery_capacity,
    ),
    BoschFlowSensorEntityDescription(
        key="battery_reachable_max_range",
        translation_key="battery_reachable_max_range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-right",
        suggested_display_precision=2,
        value_fn=data.get_battery_reachable_max_range,
    ),
    BoschFlowSensorEntityDescription(
        key="battery_reachable_min_range",
        translation_key="battery_reachable_min_range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-left",
        suggested_display_precision=2,
        value_fn=data.get_battery_reachable_min_range,
    ),
    BoschFlowSensorEntityDescription(
        key="total_distance",
        translation_key="total_distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:counter",
        suggested_display_precision=2,
        value_fn=data.get_total_distance,
    ),
    BoschFlowSensorEntityDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:battery-sync",
        suggested_display_precision=2,
        value_fn=data.get_charge_cycles,
        attr_fn=data.get_charge_cycles_attr,
    ),
    BoschFlowSensorEntityDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        icon="mdi:lightning-bolt",
        value_fn=data.get_lifetime_energy_delivered,
    ),
    BoschFlowSensorEntityDescription(
        key="drive_unit_software_version",
        translation_key="drive_unit_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=data.get_drive_unit_software_version,
    ),
    BoschFlowSensorEntityDescription(
        key="battery_software_version",
        translation_key="battery_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=data.get_battery_software_version,
    ),
    BoschFlowSensorEntityDescription(
        key="connected_module_software_version",
        translation_key="connected_module_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=data.get_connected_module_software_version,
    ),
    BoschFlowSensorEntityDescription(
        key="remote_control_software_version",
        translation_key="remote_control_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=data.get_remote_control_software_version,
    ),
)

BINARY_SENSOR_TYPES: tuple[BoschFlowBinarySensorEntityDescription, ...] = (
    BoschFlowBinarySensorEntityDescription(
        key="battery_charging",
        translation_key="battery_charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=data.get_battery_charging,
    ),
)
