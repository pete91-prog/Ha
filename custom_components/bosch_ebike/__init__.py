"""Bosch eBike Flow integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import BoschEBikeAPI
from .const import (
    CONF_SCAN_INTERVAL_MINUTES,
    CONF_TOKEN,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    RUNTIME_COORDINATOR,
    RUNTIME_OPTIONS,
)
from .coordinator import BoschEBikeDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Bosch eBike Flow from a config entry."""
    session = async_get_clientsession(hass)

    async def _async_store_token(token: dict[str, Any]) -> None:
        if entry.data.get(CONF_TOKEN) == token:
            return

        hass.config_entries.async_update_entry(
            entry,
            data={**entry.data, CONF_TOKEN: token},
        )

    api = BoschEBikeAPI(
        session=session,
        token=entry.data.get(CONF_TOKEN),
        token_update_callback=_async_store_token,
    )
    coordinator = BoschEBikeDataUpdateCoordinator(
        hass=hass,
        entry=entry,
        api=api,
        scan_interval_minutes=entry.options.get(
            CONF_SCAN_INTERVAL_MINUTES,
            DEFAULT_SCAN_INTERVAL,
        ),
    )

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        RUNTIME_COORDINATOR: coordinator,
        RUNTIME_OPTIONS: dict(entry.options),
    }

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle config entry updates without reloading on token refresh."""
    runtime_data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if runtime_data is None:
        return

    coordinator: BoschEBikeDataUpdateCoordinator = runtime_data[RUNTIME_COORDINATOR]
    previous_options = runtime_data.get(RUNTIME_OPTIONS, {})
    current_options = dict(entry.options)
    runtime_data[RUNTIME_OPTIONS] = current_options

    options_changed = previous_options != current_options
    token_matches_runtime = entry.data.get(CONF_TOKEN) == coordinator.api.token

    if not options_changed and token_matches_runtime:
        _LOGGER.debug("Ignoring config entry update caused by token persistence")
        return

    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload Bosch eBike Flow."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
