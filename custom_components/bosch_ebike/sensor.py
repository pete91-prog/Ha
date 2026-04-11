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

from .const import DOMAIN, RUNTIME_COORDINATOR
from .entity import BoschEBikeCoordinatorEntity
from .helpers import (
    get_battery_capacity,
    get_battery_level,
    get_battery_reachable_max_range,
    get_battery_reachable_min_range,
    get_battery_remaining_energy,
    get_battery_software_version,
    get_charge_cycle_attributes,
    get_charge_cycles,
    get_connected_module_software_version,
    get_drive_unit_software_version,
    get_lifetime_energy_delivered_kwh,
    get_remote_control_software_version,
    get_total_distance_km,
)


@dataclass(frozen=True, kw_only=True)
class BoschEBikeSensorDescription(SensorEntityDescription):
    """Describe a Bosch sensor."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None
    attr_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


SENSOR_DESCRIPTIONS: tuple[BoschEBikeSensorDescription, ...] = (
    BoschEBikeSensorDescription(
        key="battery_level",
        translation_key="battery_level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=get_battery_level,
    ),
    BoschEBikeSensorDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=get_battery_remaining_energy,
    ),
    BoschEBikeSensorDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=get_battery_capacity,
    ),
    BoschEBikeSensorDescription(
        key="battery_reachable_max_range",
        translation_key="battery_reachable_max_range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-right",
        suggested_display_precision=1,
        value_fn=get_battery_reachable_max_range,
    ),
    BoschEBikeSensorDescription(
        key="battery_reachable_min_range",
        translation_key="battery_reachable_min_range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-left",
        suggested_display_precision=1,
        value_fn=get_battery_reachable_min_range,
    ),
    BoschEBikeSensorDescription(
        key="total_distance",
        translation_key="total_distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:counter",
        suggested_display_precision=2,
        value_fn=get_total_distance_km,
    ),
    BoschEBikeSensorDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:battery-sync",
        value_fn=get_charge_cycles,
        attr_fn=get_charge_cycle_attributes,
    ),
    BoschEBikeSensorDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:lightning-bolt",
        suggested_display_precision=2,
        value_fn=get_lifetime_energy_delivered_kwh,
    ),
    BoschEBikeSensorDescription(
        key="drive_unit_software_version",
        translation_key="drive_unit_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=get_drive_unit_software_version,
    ),
    BoschEBikeSensorDescription(
        key="battery_software_version",
        translation_key="battery_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=get_battery_software_version,
    ),
    BoschEBikeSensorDescription(
        key="connected_module_software_version",
        translation_key="connected_module_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:numeric",
        value_fn=get_connected_module_software_version,
    ),
    BoschEBikeSensorDescription(
        key="remote_control_software_version",
        translation_key="remote_control_software_version",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=get_remote_control_software_version,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id][RUNTIME_COORDINATOR]
    async_add_entities(
        BoschEBikeSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class BoschEBikeSensor(BoschEBikeCoordinatorEntity, SensorEntity):
    """Representation of a Bosch eBike Flow sensor."""

    entity_description: BoschEBikeSensorDescription

    @property
    def native_value(self) -> Any:
        """Return the sensor state."""
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return optional extra attributes."""
        if self.coordinator.data is None or self.entity_description.attr_fn is None:
            return None
        return self.entity_description.attr_fn(self.coordinator.data)
