"""Shared Bosch eBike Flow entity helpers."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BoschEBikeDataUpdateCoordinator
from .helpers import (
    get_device_model,
    get_device_serial_number,
    get_device_software_version,
)


class BoschEBikeCoordinatorEntity(CoordinatorEntity[BoschEBikeDataUpdateCoordinator]):
    """Base Bosch eBike entity."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BoschEBikeDataUpdateCoordinator,
        description,
    ) -> None:
        """Initialize the Bosch entity."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"

        model = get_device_model(coordinator.data or {})
        sw_version = get_device_software_version(coordinator.data or {})
        serial_number = get_device_serial_number(coordinator.data or {})

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.bike_id)},
            manufacturer="Bosch",
            name=coordinator.bike_name,
            model=model or "eBike",
            sw_version=sw_version,
            serial_number=serial_number,
        )

    @property
    def available(self) -> bool:
        """Return whether coordinator data is available."""
        return super().available and self.coordinator.data is not None
