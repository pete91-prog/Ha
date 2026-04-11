"""The Bosch eBike Flow integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ACCESS_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschFlowApiClient, BoschFlowTokens
from .const import CONF_REFRESH_TOKEN, CONF_TOKEN_EXPIRES_AT, DOMAIN
from .coordinator import BoschFlowCoordinator

PLATFORMS: tuple[Platform, ...] = (
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch eBike Flow from a config entry."""
    session = async_get_clientsession(hass)

    def _persist_tokens(tokens: BoschFlowTokens) -> None:
        updates: dict[str, str | float | None] = {}

        if entry.data.get(CONF_ACCESS_TOKEN) != tokens.access_token:
            updates[CONF_ACCESS_TOKEN] = tokens.access_token
        if entry.data.get(CONF_REFRESH_TOKEN) != tokens.refresh_token:
            updates[CONF_REFRESH_TOKEN] = tokens.refresh_token
        if entry.data.get(CONF_TOKEN_EXPIRES_AT) != tokens.expires_at:
            updates[CONF_TOKEN_EXPIRES_AT] = tokens.expires_at

        if updates:
            hass.config_entries.async_update_entry(entry, data={**entry.data, **updates})

    api = BoschFlowApiClient(
        session,
        access_token=entry.data[CONF_ACCESS_TOKEN],
        refresh_token=entry.data.get(CONF_REFRESH_TOKEN),
        token_expires_at=entry.data.get(CONF_TOKEN_EXPIRES_AT),
        token_update_callback=_persist_tokens,
    )
    coordinator = BoschFlowCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()

    if not coordinator.last_update_success:
        raise ConfigEntryNotReady("Initial Bosch Flow refresh failed")

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"coordinator": coordinator}

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload Bosch eBike Flow config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN)

    return unload_ok
