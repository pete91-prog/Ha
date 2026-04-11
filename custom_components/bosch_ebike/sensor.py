"""Sensor platform for the Bosch eBike Flow integration."""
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
from .coordinator import BoschEBikeCoordinator


@dataclass(frozen=True)
class BoschSensorDescription(SensorEntityDescription):
    """Extended sensor description with a value extractor."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None


def _range_value(data: dict[str, Any], idx: int) -> float | None:
    """Extract a range value from the reachable_range_km list (eco=0 … turbo=3)."""
    raw = data.get("battery", {}).get("reachable_range_km")
    if isinstance(raw, list) and len(raw) > idx:
        val = raw[idx]
        if val is not None:
            return round(val / 1000, 1) if val > 500 else round(val, 1)
    return None


SENSORS: tuple[BoschSensorDescription, ...] = (
    BoschSensorDescription(
        key="battery_level",
        name="Battery Level",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.get("battery", {}).get("level_percent"),
    ),
    BoschSensorDescription(
        key="battery_remaining_energy",
        name="Battery Remaining Energy",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.get("battery", {}).get("remaining_wh"),
    ),
    BoschSensorDescription(
        key="battery_capacity",
        name="Battery Capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: d.get("battery", {}).get("total_capacity_wh"),
    ),
    BoschSensorDescription(
        key="range_max",
        name="Range (Eco)",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-right",
        suggested_display_precision=1,
        value_fn=lambda d: _range_value(d, 0),
    ),
    BoschSensorDescription(
        key="range_min",
        name="Range (Turbo)",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-collapse-left",
        suggested_display_precision=1,
        value_fn=lambda d: _range_value(d, -1) if isinstance(d.get("battery", {}).get("reachable_range_km"), list) else None,
    ),
    BoschSensorDescription(
        key="total_distance",
        name="Total Distance",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:counter",
        suggested_display_precision=2,
        value_fn=lambda d: (
            round(d["bike"]["total_distance_m"] / 1000, 2)
            if d.get("bike", {}).get("total_distance_m") is not None
            else None
        ),
    ),
    BoschSensorDescription(
        key="charge_cycles",
        name="Charge Cycles",
        state_class=SensorStateClass.TOTAL_INCREASING,
        icon="mdi:battery-sync",
        value_fn=lambda d: d.get("battery", {}).get("charge_cycles_total"),
    ),
    BoschSensorDescription(
        key="lifetime_energy",
        name="Lifetime Energy Delivered",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        icon="mdi:lightning-bolt",
        value_fn=lambda d: (
            round(d["battery"]["delivered_lifetime_wh"] / 1000, 2)
            if d.get("battery", {}).get("delivered_lifetime_wh") is not None
            else None
        ),
    ),
    # Diagnostic sensors
    BoschSensorDescription(
        key="drive_unit_sw",
        name="Drive Unit Software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=lambda d: d.get("components", {}).get("drive_unit", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="battery_sw",
        name="Battery Software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=lambda d: d.get("components", {}).get("battery", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="connect_module_sw",
        name="ConnectModule Software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=lambda d: d.get("components", {}).get("connected_module", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="remote_control_sw",
        name="Remote Control Software",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        icon="mdi:numeric",
        value_fn=lambda d: d.get("components", {}).get("remote_control", {}).get("software_version"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    coordinator: BoschEBikeCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        BoschEBikeSensor(coordinator, desc, entry) for desc in SENSORS
    )


class BoschEBikeSensor(CoordinatorEntity[BoschEBikeCoordinator], SensorEntity):
    """A single Bosch eBike sensor."""

    entity_description: BoschSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschEBikeCoordinator,
        description: BoschSensorDescription,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = self._build_device_info(coordinator)

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(self.coordinator.data)
        return None

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.data is not None

    @staticmethod
    def _build_device_info(coordinator: BoschEBikeCoordinator) -> dict[str, Any]:
        info: dict[str, Any] = {
            "identifiers": {(DOMAIN, coordinator.bike_id)},
            "name": coordinator.bike_name,
            "manufacturer": "Bosch",
            "model": "eBike Smart System",
        }
        if coordinator.data and "components" in coordinator.data:
            du = coordinator.data["components"].get("drive_unit", {})
            if du.get("product_name"):
                info["model"] = du["product_name"]
            if du.get("software_version"):
                info["sw_version"] = du["software_version"]
            if du.get("serial_number"):
                info["serial_number"] = du["serial_number"]
        return info
