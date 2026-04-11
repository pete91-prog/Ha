"""Base entity for Bosch Flow."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, KEY_PROFILE


class BoschFlowEntity(CoordinatorEntity):
    """Entity bound to a single bike coordinator."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: Any,
        description: EntityDescription,
        *,
        platform_domain: str,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{coordinator.bike_id}_{description.key}"
        slug = coordinator.device_slug
        self.entity_id = f"{platform_domain}.{DOMAIN}_{slug}_{description.key}"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data is not None

    @property
    def device_info(self) -> dict[str, Any]:
        profile = (self.coordinator.data or {}).get(KEY_PROFILE) or {}
        drive = profile.get("driveUnit") or {}
        info: dict[str, Any] = {
            "identifiers": {(DOMAIN, self.coordinator.bike_id)},
            "name": self.coordinator.bike_name,
            "manufacturer": "Bosch eBike Systems",
        }
        if drive.get("productName"):
            info["model"] = drive["productName"]
        if drive.get("softwareVersion"):
            info["sw_version"] = str(drive["softwareVersion"])
        if drive.get("serialNumber"):
            info["serial_number"] = str(drive["serialNumber"])
        if "model" not in info:
            info["model"] = "eBike (Flow)"
        return info
