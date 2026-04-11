"""Entity base class for Bosch eBike Flow."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import BoschFlowDataCoordinator
from .const import DOMAIN


class BoschFlowEntity(CoordinatorEntity[BoschFlowDataCoordinator]):
    """Base entity wired to Bosch Flow coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: BoschFlowDataCoordinator, unique_id_suffix: str) -> None:
        """Initialize base entity."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{unique_id_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.bike_id)},
            name=self.coordinator.bike_name,
            manufacturer="Bosch",
            model="eBike Flow",
        )
