"""The Bosch eBike Flow integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI
from .const import CONF_BIKE_ID, CONF_BIKE_NAME, CONF_REFRESH_TOKEN, DOMAIN
from .coordinator import BoschEBikeDataUpdateCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch eBike from a config entry."""

    async def _async_store_tokens(
        access_token: str | None,
        refresh_token: str | None,
    ) -> None:
        if not access_token or not refresh_token:
            return

        if (
            entry.data.get(CONF_ACCESS_TOKEN) == access_token
            and entry.data.get(CONF_REFRESH_TOKEN) == refresh_token
        ):
            return

        hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                CONF_ACCESS_TOKEN: access_token,
                CONF_REFRESH_TOKEN: refresh_token,
            },
        )

    api = BoschEBikeAPI(
        session=async_get_clientsession(hass),
        access_token=entry.data.get(CONF_ACCESS_TOKEN),
        refresh_token=entry.data.get(CONF_REFRESH_TOKEN),
        token_update_callback=_async_store_tokens,
    )

    coordinator = BoschEBikeDataUpdateCoordinator(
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
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload Bosch eBike when entry data changes."""
    await async_unload_entry(hass, entry)
    await async_setup_entry(hass, entry)
