"""Shared entity helpers for Bosch eBike Flow."""

from __future__ import annotations

from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import BoschFlowCoordinator


class BoschFlowEntity(CoordinatorEntity[BoschFlowCoordinator]):
    """Base coordinator entity for Bosch Flow platforms."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BoschFlowCoordinator, description) -> None:
        """Initialize the Bosch Flow entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"

    @property
    def available(self) -> bool:
        """Return whether the coordinator has usable data."""
        return super().available and self.coordinator.data is not None

    @property
    def device_info(self) -> dict:
        """Return device registry information for the configured bike."""
        data = self.coordinator.data or {}
        metadata = data.get("metadata", {})
        components = data.get("components", {})
        drive_unit = components.get("drive_unit", {})

        info: dict = {
            "identifiers": {(DOMAIN, self.coordinator.bike_id)},
            "name": self.coordinator.bike_name,
            "manufacturer": MANUFACTURER,
            "model": drive_unit.get("product_name") or metadata.get("model_name") or metadata.get("brand_name") or "eBike",
        }

        if drive_unit.get("software_version"):
            info["sw_version"] = drive_unit["software_version"]

        serial_number = drive_unit.get("serial_number") or metadata.get("frame_number")
        if serial_number:
            info["serial_number"] = serial_number

        return info
