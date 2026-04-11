"""Sensor platform for Bosch eBike Flow integration."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import logging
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

from .const import ASSIST_MODES, DOMAIN
from .coordinator import BoschEBikeFlowCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class BoschSensorDescription(SensorEntityDescription):
    """Extends SensorEntityDescription with a value extractor."""

    value_fn: Callable[[dict[str, Any]], Any] | None = None
    extra_state_attributes_fn: Callable[[dict[str, Any]], dict[str, Any] | None] | None = None


# ---------------------------------------------------------------------------
# Sensor definitions
# ---------------------------------------------------------------------------

def _range_for_mode(data: dict, index: int) -> float | None:
    """Return reachable-range value for a riding-mode index (in km)."""
    rng = data.get("battery", {}).get("reachable_range_km")
    if isinstance(rng, list) and len(rng) > index:
        return rng[index]
    return None


SENSORS: tuple[BoschSensorDescription, ...] = (
    # ---- Battery basics ----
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
        suggested_display_precision=0,
        value_fn=lambda d: d.get("battery", {}).get("remaining_wh"),
    ),
    BoschSensorDescription(
        key="battery_capacity",
        name="Battery Capacity",
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda d: d.get("battery", {}).get("total_capacity_wh"),
        entity_registry_enabled_default=False,
    ),
    # ---- Reachable range per riding mode ----
    BoschSensorDescription(
        key="reachable_range_eco",
        name="Reachable Range (Eco)",
        icon="mdi:bike-fast",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _range_for_mode(d, 0),
    ),
    BoschSensorDescription(
        key="reachable_range_tour",
        name="Reachable Range (Tour)",
        icon="mdi:bike-fast",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _range_for_mode(d, 1),
    ),
    BoschSensorDescription(
        key="reachable_range_sport",
        name="Reachable Range (Sport)",
        icon="mdi:bike-fast",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _range_for_mode(d, 2),
    ),
    BoschSensorDescription(
        key="reachable_range_turbo",
        name="Reachable Range (Turbo)",
        icon="mdi:lightning-bolt",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda d: _range_for_mode(d, 3),
    ),
    # ---- Odometer / lifetime ----
    BoschSensorDescription(
        key="total_distance",
        name="Total Distance",
        icon="mdi:counter",
        native_unit_of_measurement=UnitOfLength.KILOMETERS,
        device_class=SensorDeviceClass.DISTANCE,
        state_class=SensorStateClass.TOTAL_INCREASING,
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
        icon="mdi:battery-sync",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda d: d.get("battery", {}).get("charge_cycles_total"),
        extra_state_attributes_fn=lambda d: {
            "partial_cycles": d.get("battery", {}).get("charge_cycles_partial")
        },
    ),
    BoschSensorDescription(
        key="lifetime_energy_delivered",
        name="Lifetime Energy Delivered",
        icon="mdi:lightning-bolt",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda d: (
            round(d["battery"]["delivered_lifetime_wh"] / 1000, 2)
            if d.get("battery", {}).get("delivered_lifetime_wh") is not None
            else None
        ),
    ),
    # ---- Diagnostic: firmware ----
    BoschSensorDescription(
        key="drive_unit_software_version",
        name="Drive Unit Firmware",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        value_fn=lambda d: d.get("components", {}).get("drive_unit", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="battery_software_version",
        name="Battery Firmware",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        value_fn=lambda d: d.get("components", {}).get("battery", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="connected_module_software_version",
        name="ConnectModule Firmware",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=True,
        value_fn=lambda d: d.get("components", {}).get("connected_module", {}).get("software_version"),
    ),
    BoschSensorDescription(
        key="remote_control_software_version",
        name="Remote Control Firmware",
        icon="mdi:chip",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=lambda d: d.get("components", {}).get("remote_control", {}).get("software_version"),
    ),
)


# ---------------------------------------------------------------------------
# Platform setup
# ---------------------------------------------------------------------------

async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BoschEBikeFlowCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        BoschEBikeSensor(coordinator, description, entry) for description in SENSORS
    )


# ---------------------------------------------------------------------------
# Entity class
# ---------------------------------------------------------------------------

class BoschEBikeSensor(CoordinatorEntity[BoschEBikeFlowCoordinator], SensorEntity):
    """A single sensor entity backed by the coordinator."""

    entity_description: BoschSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschEBikeFlowCoordinator,
        description: BoschSensorDescription,
        entry: ConfigEntry,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        self._attr_device_info = _device_info(coordinator)

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None or self.entity_description.value_fn is None:
            return None
        try:
            return self.entity_description.value_fn(self.coordinator.data)
        except (KeyError, TypeError, ZeroDivisionError):
            return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        fn = self.entity_description.extra_state_attributes_fn
        if fn is None or self.coordinator.data is None:
            return None
        try:
            return fn(self.coordinator.data)
        except (KeyError, TypeError):
            return None

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success and self.coordinator.data is not None


# ---------------------------------------------------------------------------
# Shared device info builder
# ---------------------------------------------------------------------------

def _device_info(coordinator: BoschEBikeFlowCoordinator) -> dict:
    info: dict = {
        "identifiers": {(DOMAIN, coordinator.bike_id)},
        "name": coordinator.bike_name,
        "manufacturer": "Bosch",
    }
    if coordinator.data:
        du = coordinator.data.get("components", {}).get("drive_unit", {})
        if du.get("product_name"):
            info["model"] = du["product_name"]
        if du.get("software_version"):
            info["sw_version"] = du["software_version"]
        if du.get("serial_number"):
            info["serial_number"] = du["serial_number"]
    info.setdefault("model", "Bosch eBike (Gen 4+)")
    return info
