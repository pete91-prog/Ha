"""Shared entity helpers for Bosch eBike Flow."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BoschEBikeDataUpdateCoordinator


class BoschEBikeEntity(CoordinatorEntity[BoschEBikeDataUpdateCoordinator]):
    """Base entity for Bosch eBike coordinator entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BoschEBikeDataUpdateCoordinator, key: str) -> None:
        """Initialize the shared entity state."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.bike_id}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Describe the Bosch eBike device."""
        data = self.coordinator.data or {}
        drive_unit = data.get("components", {}).get("drive_unit", {})

        device_info: DeviceInfo = {
            "identifiers": {(DOMAIN, self.coordinator.bike_id)},
            "name": self.coordinator.bike_name,
            "manufacturer": "Bosch",
            "model": drive_unit.get("product_name") or "eBike",
        }

        if drive_unit.get("serial_number"):
            device_info["serial_number"] = drive_unit["serial_number"]

        if drive_unit.get("software_version"):
            device_info["sw_version"] = drive_unit["software_version"]

        return device_info

    @property
    def available(self) -> bool:
        """Return whether coordinator data is available."""
        return self.coordinator.last_update_success and self.coordinator.data is not None
