"""Bosch eBike Flow custom integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowApiClient
from .const import CONF_TOKEN, DOMAIN, PLATFORMS
from .coordinator import BoschFlowDataCoordinator

type BoschFlowConfigEntry = ConfigEntry[BoschFlowDataCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: BoschFlowConfigEntry) -> bool:
    """Set up Bosch eBike Flow from a config entry."""
    session = async_get_clientsession(hass)
    token_data = dict(entry.data.get(CONF_TOKEN, {}))
    api_client = BoschFlowApiClient(session=session, token_data=token_data)
    coordinator = BoschFlowDataCoordinator(hass, entry, api_client)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BoschFlowConfigEntry) -> bool:
    """Unload a Bosch eBike Flow config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
