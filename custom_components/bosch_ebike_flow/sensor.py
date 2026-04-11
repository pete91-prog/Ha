"""Sensor platform for Bosch eBike Flow."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BoschFlowConfigEntry
from .entity import BoschFlowEntity
from .models import CoordinatorData


@dataclass(frozen=True, kw_only=True)
class BoschFlowSensorDescription(SensorEntityDescription):
    """Sensor description with value extractor."""

    value_fn: Callable[[dict[str, Any]], Any]


SENSORS: tuple[BoschFlowSensorDescription, ...] = (
    BoschFlowSensorDescription(
        key="battery_level",
        translation_key="battery_level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda data: data.get("battery_level"),
    ),
    BoschFlowSensorDescription(
        key="remaining_energy_wh",
        translation_key="remaining_energy_wh",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery-medium",
        value_fn=lambda data: data.get("remaining_energy"),
    ),
    BoschFlowSensorDescription(
        key="odometer_km",
        translation_key="odometer_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda data: data.get("odometer"),
    ),
    BoschFlowSensorDescription(
        key="range_eco_km",
        translation_key="range_eco_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:leaf",
        value_fn=lambda data: data.get("reachable_range", {}).get("eco"),
    ),
    BoschFlowSensorDescription(
        key="range_tour_km",
        translation_key="range_tour_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:bike-fast",
        value_fn=lambda data: data.get("reachable_range", {}).get("tour"),
    ),
    BoschFlowSensorDescription(
        key="range_sport_km",
        translation_key="range_sport_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:bike",
        value_fn=lambda data: data.get("reachable_range", {}).get("sport"),
    ),
    BoschFlowSensorDescription(
        key="range_turbo_km",
        translation_key="range_turbo_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:rocket-launch",
        value_fn=lambda data: data.get("reachable_range", {}).get("turbo"),
    ),
    BoschFlowSensorDescription(
        key="last_ride_distance_km",
        translation_key="last_ride_distance_km",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
        value_fn=lambda data: data.get("latest_ride", {}).get("distance_km"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BoschFlowConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike Flow sensors."""
    del hass
    async_add_entities(BoschFlowSensor(entry, description) for description in SENSORS)


class BoschFlowSensor(BoschFlowEntity, SensorEntity):
    """Representation of a Bosch Flow sensor."""

    entity_description: BoschFlowSensorDescription

    def __init__(
        self,
        entry: BoschFlowConfigEntry,
        description: BoschFlowSensorDescription,
    ) -> None:
        """Initialize sensor."""
        super().__init__(entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return sensor value."""
        data: CoordinatorData | None = self.coordinator.data
        if data is None:
            return None
        payload = data.as_entity_dict()
        return self.entity_description.value_fn(payload)
