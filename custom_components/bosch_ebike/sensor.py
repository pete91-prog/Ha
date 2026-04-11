"""Sensor entities for Bosch eBike Flow."""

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
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import BoschEBikeDataUpdateCoordinator
from .entity import BoschEBikeEntity


@dataclass(frozen=True, kw_only=True)
class BoschEBikeSensorDescription(SensorEntityDescription):
    """Describe a Bosch eBike sensor."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[BoschEBikeSensorDescription, ...] = (
    BoschEBikeSensorDescription(
        key="battery_level",
        translation_key="battery_level",
        name="Battery level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("level_percent"),
    ),
    BoschEBikeSensorDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        name="Battery remaining energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("remaining_wh"),
    ),
    BoschEBikeSensorDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        name="Battery capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery", {}).get("total_capacity_wh"),
    ),
    BoschEBikeSensorDescription(
        key="battery_reachable_range",
        translation_key="battery_reachable_range",
        name="Reachable range",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        value_fn=lambda data: _first_range_value(
            data.get("battery", {}).get("reachable_range_km")
        ),
    ),
    BoschEBikeSensorDescription(
        key="total_distance",
        translation_key="total_distance",
        name="Total distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: _meters_to_kilometers(
            data.get("bike", {}).get("total_distance_m")
        ),
    ),
    BoschEBikeSensorDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        name="Charge cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get("battery", {}).get("charge_cycles_total"),
    ),
    BoschEBikeSensorDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        name="Lifetime energy delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: _watt_hours_to_kilowatt_hours(
            data.get("battery", {}).get("delivered_lifetime_wh")
        ),
    ),
    BoschEBikeSensorDescription(
        key="last_live_update",
        translation_key="last_live_update",
        name="Last live update",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: dt_util.parse_datetime(data.get("last_update")),
    ),
    BoschEBikeSensorDescription(
        key="drive_unit_software_version",
        translation_key="drive_unit_software_version",
        name="Drive unit software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {})
        .get("drive_unit", {})
        .get("software_version"),
    ),
    BoschEBikeSensorDescription(
        key="battery_software_version",
        translation_key="battery_software_version",
        name="Battery software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {})
        .get("battery", {})
        .get("software_version"),
    ),
    BoschEBikeSensorDescription(
        key="connected_module_software_version",
        translation_key="connected_module_software_version",
        name="ConnectModule software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda data: data.get("components", {})
        .get("connected_module", {})
        .get("software_version"),
    ),
)


def _first_range_value(value: Any) -> float | int | None:
    """Return the first reachable-range value if Bosch returned a list."""
    if isinstance(value, list) and value:
        return value[0]
    return None


def _meters_to_kilometers(value: Any) -> float | None:
    """Convert meters to kilometers."""
    if value is None:
        return None
    return round(float(value) / 1000, 2)


def _watt_hours_to_kilowatt_hours(value: Any) -> float | None:
    """Convert watt-hours to kilowatt-hours."""
    if value is None:
        return None
    return round(float(value) / 1000, 2)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike sensors."""
    coordinator: BoschEBikeDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    async_add_entities(BoschEBikeSensor(coordinator, description) for description in SENSORS)


class BoschEBikeSensor(BoschEBikeEntity, SensorEntity):
    """Bosch eBike sensor entity."""

    entity_description: BoschEBikeSensorDescription

    def __init__(
        self,
        coordinator: BoschEBikeDataUpdateCoordinator,
        description: BoschEBikeSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the entity's state."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
