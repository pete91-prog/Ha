"""Lawn mower entity for MOVA ViAX."""

from __future__ import annotations

from typing import Any

from homeassistant.components.lawn_mower import (
    LawnMowerActivity,
    LawnMowerEntity,
    LawnMowerEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    STATUS_CHARGED,
    STATUS_CHARGING,
    STATUS_CHARGING_COLD,
    STATUS_CHARGING_HOT,
    STATUS_MAPPING,
    STATUS_MOWING,
    STATUS_PAUSED,
    STATUS_PAUSED_MAINTENANCE,
    STATUS_RETURNING,
    STATUS_STANDBY,
)
from .coordinator import MovaViaxCoordinator

MOWING_STATUSES = {STATUS_MOWING, STATUS_MAPPING}
PAUSED_STATUSES = {STATUS_PAUSED, STATUS_PAUSED_MAINTENANCE}
RETURNING_STATUSES = {STATUS_RETURNING}
DOCKED_STATUSES = {
    STATUS_STANDBY,
    STATUS_CHARGING,
    STATUS_CHARGED,
    STATUS_CHARGING_HOT,
    STATUS_CHARGING_COLD,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the lawn mower entity."""
    coordinator: MovaViaxCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([MovaViaxLawnMower(coordinator)])


class MovaViaxLawnMower(CoordinatorEntity[MovaViaxCoordinator], LawnMowerEntity):
    """Control a MOVA ViAX mower from Home Assistant."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:robot-mower"
    _attr_name = None
    _attr_supported_features = (
        LawnMowerEntityFeature.START_MOWING
        | LawnMowerEntityFeature.PAUSE
        | LawnMowerEntityFeature.DOCK
    )

    def __init__(self, coordinator: MovaViaxCoordinator) -> None:
        """Initialize the lawn mower entity."""
        super().__init__(coordinator)
        self._attr_unique_id = coordinator.device_id
        self._attr_device_info = coordinator.device_info

    @property
    def activity(self) -> LawnMowerActivity:
        """Return the current mower activity."""
        data = self.coordinator.data or {}
        status = data.get("status")
        if data.get("device_code"):
            return LawnMowerActivity.ERROR
        if status in MOWING_STATUSES:
            return LawnMowerActivity.MOWING
        if status in PAUSED_STATUSES:
            return LawnMowerActivity.PAUSED
        if status in RETURNING_STATUSES:
            return LawnMowerActivity.RETURNING
        if status in DOCKED_STATUSES:
            return LawnMowerActivity.DOCKED
        return LawnMowerActivity.DOCKED

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose cloud status details on the entity."""
        data = self.coordinator.data or {}
        return {
            "status_code": data.get("status"),
            "status_label": data.get("status_label"),
            "device_code": data.get("device_code"),
            "model": self.coordinator.device_model,
        }

    async def async_start_mowing(self) -> None:
        """Start mowing."""
        await self.coordinator.api.async_start(self.coordinator.device_id)
        await self.coordinator.async_request_refresh()

    async def async_pause(self) -> None:
        """Pause mowing."""
        await self.coordinator.api.async_pause(self.coordinator.device_id)
        await self.coordinator.async_request_refresh()

    async def async_dock(self) -> None:
        """Return to dock."""
        await self.coordinator.api.async_dock(self.coordinator.device_id)
        await self.coordinator.async_request_refresh()
