"""The Bosch Flow integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowAPI
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_REFRESH_TOKEN, DOMAIN
from .coordinator import BoschFlowDataUpdateCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch Flow from a config entry."""
    session = async_get_clientsession(hass)
    api = BoschFlowAPI(
        session=session,
        access_token=entry.data[CONF_ACCESS_TOKEN],
        refresh_token=entry.data.get(CONF_REFRESH_TOKEN),
    )

    coordinator = BoschFlowDataUpdateCoordinator(
        hass=hass,
        api=api,
        bike_id=entry.data[CONF_BIKE_ID],
        bike_name=entry.data.get(CONF_BIKE_NAME, "Bosch eBike"),
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "api": api,
        "coordinator": coordinator,
        "bike_id": entry.data[CONF_BIKE_ID],
        "bike_name": entry.data.get(CONF_BIKE_NAME, "Bosch eBike"),
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
