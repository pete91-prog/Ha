"""Sensor platform for Bosch eBike Flow integration."""
import logging
from dataclasses import dataclass
from typing import Any, Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfLength,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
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


def _get_battery_level(data: dict[str, Any]) -> Any:
    soc = data.get(KEY_SOC)
    if soc and soc.get("stateOfCharge") is not None:
        return soc["stateOfCharge"]
    return _get_first_battery(data).get("batteryLevel")


def _get_battery_remaining_energy(data: dict[str, Any]) -> Any:
    soc = data.get(KEY_SOC)
    if soc and soc.get("remainingEnergyForRider") is not None:
        return soc["remainingEnergyForRider"]
    return _get_first_battery(data).get("remainingEnergy")


def _get_battery_capacity(data: dict[str, Any]) -> Any:
    return _get_first_battery(data).get("totalEnergy")


def _get_reachable_max_range(data: dict[str, Any]) -> Any:
    soc = data.get(KEY_SOC)
    if soc:
        ranges = soc.get("reachableRange")
        if isinstance(ranges, list) and ranges:
            return ranges[0]
        if isinstance(ranges, (int, float)):
            return ranges
    else:
        modes = _get_drive_unit(data).get("driveUnitAssistModes", [])
        if modes:
            sorted_ranges = sorted(
                [int(m["reachableRange"]) for m in modes if "reachableRange" in m],
                reverse=True,
            )
            if sorted_ranges:
                return sorted_ranges[0]
    return None


def _get_reachable_min_range(data: dict[str, Any]) -> Any:
    soc = data.get(KEY_SOC)
    if soc:
        ranges = soc.get("reachableRange")
        if isinstance(ranges, list) and ranges:
            for x in reversed(ranges):
                if x != 0:
                    return x
            return 0
        if isinstance(ranges, (int, float)):
            return ranges
    else:
        modes = _get_drive_unit(data).get("driveUnitAssistModes", [])
        if modes:
            sorted_ranges = sorted(
                [int(m["reachableRange"]) for m in modes if "reachableRange" in m],
                reverse=True,
            )
            if sorted_ranges:
                for x in reversed(sorted_ranges):
                    if x != 0:
                        return x
                return 0
    return None


def _get_total_distance(data: dict[str, Any]) -> Any:
    soc = data.get(KEY_SOC)
    val = None
    if soc and soc.get("odometer") is not None:
        val = soc["odometer"]
    else:
        val = _get_drive_unit(data).get("totalDistanceTraveled")
    if val is not None:
        return round(val / 1000, 2)
    return None


def _get_charge_cycles(data: dict[str, Any]) -> Any:
    return _get_first_battery(data).get("numberOfFullChargeCycles", {}).get("total")


def _get_lifetime_energy(data: dict[str, Any]) -> Any:
    val = _get_first_battery(data).get("deliveredWhOverLifetime")
    if val is not None:
        return round(val / 1000, 2)
    return None


def _get_drive_unit_sw(data: dict[str, Any]) -> Any:
    return _get_drive_unit(data).get("softwareVersion")


def _get_battery_sw(data: dict[str, Any]) -> Any:
    return _get_first_battery(data).get("softwareVersion")


def _get_connect_module_sw(data: dict[str, Any]) -> Any:
    module = data.get(KEY_PROFILE, {}).get("connectedModule") or {}
    return module.get("softwareVersion")


@dataclass(frozen=True)
class BoschEBikeSensorDescription(SensorEntityDescription):
    """Describes a Bosch eBike sensor entity."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None


SENSOR_DESCRIPTIONS: list[BoschEBikeSensorDescription] = [
    BoschEBikeSensorDescription(
        key="battery_level",
        translation_key="battery_level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_get_battery_level,
    ),
    BoschEBikeSensorDescription(
        key="battery_remaining_energy",
        translation_key="battery_remaining_energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=_get_battery_remaining_energy,
    ),
    BoschEBikeSensorDescription(
        key="battery_capacity",
        translation_key="battery_capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=_get_battery_capacity,
    ),
    BoschEBikeSensorDescription(
        key="reachable_range_max",
        translation_key="reachable_range_max",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
        suggested_display_precision=1,
        value_fn=_get_reachable_max_range,
    ),
    BoschEBikeSensorDescription(
        key="reachable_range_min",
        translation_key="reachable_range_min",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-distance",
        suggested_display_precision=1,
        value_fn=_get_reachable_min_range,
    ),
    BoschEBikeSensorDescription(
        key="total_distance",
        translation_key="total_distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:counter",
        suggested_display_precision=2,
        value_fn=_get_total_distance,
    ),
    BoschEBikeSensorDescription(
        key="charge_cycles",
        translation_key="charge_cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:battery-sync",
        value_fn=_get_charge_cycles,
    ),
    BoschEBikeSensorDescription(
        key="lifetime_energy_delivered",
        translation_key="lifetime_energy_delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        icon="mdi:lightning-bolt",
        value_fn=_get_lifetime_energy,
    ),
    BoschEBikeSensorDescription(
        key="drive_unit_software",
        translation_key="drive_unit_software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:chip",
        value_fn=_get_drive_unit_sw,
    ),
    BoschEBikeSensorDescription(
        key="battery_software",
        translation_key="battery_software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:chip",
        value_fn=_get_battery_sw,
    ),
    BoschEBikeSensorDescription(
        key="connect_module_software",
        translation_key="connect_module_software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:chip",
        value_fn=_get_connect_module_sw,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch eBike sensors from a config entry."""
    coordinator: BoschEBikeDataUpdateCoordinator = hass.data[DOMAIN][
        config_entry.entry_id
    ][KEY_COORDINATOR]

    async_add_entities(
        BoschEBikeSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class BoschEBikeSensor(CoordinatorEntity, SensorEntity):
    """Representation of a Bosch eBike sensor."""

    _attr_has_entity_name = True
    entity_description: BoschEBikeSensorDescription

    def __init__(
        self,
        coordinator: BoschEBikeDataUpdateCoordinator,
        description: BoschEBikeSensorDescription,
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
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self.coordinator.data)
        return None

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data is not None
