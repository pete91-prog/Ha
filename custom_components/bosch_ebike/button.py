"""Button platform for Bosch eBike Flow."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import BoschFlowEntity


@dataclass(frozen=True, kw_only=True)
class BoschFlowButtonEntityDescription(ButtonEntityDescription):
    """Describe a Bosch Flow button entity."""


BUTTONS: tuple[BoschFlowButtonEntityDescription, ...] = (
    BoschFlowButtonEntityDescription(
        key="refresh_data",
        translation_key="refresh_data",
        icon="mdi:refresh",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Bosch Flow buttons."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(BoschFlowButton(coordinator, description) for description in BUTTONS)


class BoschFlowButton(BoschFlowEntity, ButtonEntity):
    """Representation of a Bosch Flow button."""

    entity_description: BoschFlowButtonEntityDescription

    def __init__(self, coordinator, description: BoschFlowButtonEntityDescription) -> None:
        """Initialize the Bosch Flow button."""
        super().__init__(coordinator, description)

    async def async_press(self) -> None:
        """Refresh Bosch bike data on demand."""
        await self.coordinator.async_request_refresh()
