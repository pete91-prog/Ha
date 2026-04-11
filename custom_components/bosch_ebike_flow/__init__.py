"""Bosch eBike Flow integration for Home Assistant."""
from __future__ import annotations

import logging
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeFlowAPI
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_EXPIRES_AT, CONF_REFRESH_TOKEN, DOMAIN
from .coordinator import BoschEBikeFlowCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch eBike Flow from a config entry."""
    access_token: str = entry.data[CONF_ACCESS_TOKEN]
    refresh_token: str | None = entry.data.get(CONF_REFRESH_TOKEN)
    bike_id: str = entry.data[CONF_BIKE_ID]
    bike_name: str = entry.data.get(CONF_BIKE_NAME, "eBike")

    # Reconstruct token expiry from stored timestamp if available
    token_expires_at: datetime | None = None
    if stored_ts := entry.data.get(CONF_EXPIRES_AT):
        try:
            token_expires_at = datetime.fromisoformat(stored_ts)
        except ValueError:
            pass

    session = async_get_clientsession(hass)
    api = BoschEBikeFlowAPI(
        session=session,
        access_token=access_token,
        refresh_token=refresh_token,
        token_expires_at=token_expires_at,
    )

    coordinator = BoschEBikeFlowCoordinator(
        hass=hass,
        api=api,
        bike_id=bike_id,
        bike_name=bike_name,
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator,
        "api": api,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    _LOGGER.info("Bosch eBike Flow set up for bike '%s' (%s)", bike_name, bike_id)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
